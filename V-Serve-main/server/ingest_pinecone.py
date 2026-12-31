"""Ingest knowledge base documents into Pinecone for Emma's RAG retrieval.

Reads .jsonl, .json, and .csv files from server/knowledge_base/, embeds each
document using sentence-transformers (all-MiniLM-L6-v2, 384 dims), and upserts
them into the Pinecone index configured in server/.env.

Uses Pinecone's documents API (required for indexes with a document schema).

Usage:
    python server/ingest_pinecone.py
"""

import os
import json
import csv
import glob
import logging
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

KNOWLEDGE_BASE_DIR = os.path.join(os.path.dirname(__file__), "knowledge_base")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "vserve-knowledge-base")
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
EMBEDDING_DIM = 384
BATCH_SIZE = 100


def load_documents_from_dir(directory):
    """Load all documents from .jsonl, .json, and .csv files in the directory."""
    documents = []

    # JSONL files — one JSON object per line
    for path in sorted(glob.glob(os.path.join(directory, "*.jsonl"))):
        with open(path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    documents.append({
                        "text": obj.get("text", ""),
                        "category": obj.get("category", "General"),
                        "source": obj.get("source", os.path.basename(path)),
                        "file": os.path.basename(path),
                        "line": line_no,
                    })
                except json.JSONDecodeError as e:
                    logger.warning(f"Skipping malformed line {line_no} in {path}: {e}")

    # JSON files — array of objects
    for path in sorted(glob.glob(os.path.join(directory, "*.json"))):
        with open(path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
                if isinstance(data, list):
                    for i, obj in enumerate(data):
                        documents.append({
                            "text": obj.get("text", ""),
                            "category": obj.get("category", "General"),
                            "source": obj.get("source", os.path.basename(path)),
                            "file": os.path.basename(path),
                            "line": i,
                        })
                elif isinstance(data, dict):
                    documents.append({
                        "text": data.get("text", ""),
                        "category": data.get("category", "General"),
                        "source": data.get("source", os.path.basename(path)),
                        "file": os.path.basename(path),
                        "line": 0,
                    })
            except json.JSONDecodeError as e:
                logger.warning(f"Skipping malformed JSON file {path}: {e}")

    # CSV files — columns: text, category, source
    for path in sorted(glob.glob(os.path.join(directory, "*.csv"))):
        with open(path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                documents.append({
                    "text": row.get("text", ""),
                    "category": row.get("category", "General"),
                    "source": row.get("source", os.path.basename(path)),
                    "file": os.path.basename(path),
                    "line": i,
                })

    return documents


def ensure_index(pc):
    """Create the Pinecone index if it doesn't already exist."""
    existing = pc.list_indexes().names()
    if INDEX_NAME not in existing:
        logger.info(f"Creating Pinecone index '{INDEX_NAME}' ({EMBEDDING_DIM} dims, euclidean)...")
        pc.create_index(
            name=INDEX_NAME,
            dimension=EMBEDDING_DIM,
            metric="euclidean",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
        logger.info(f"Index '{INDEX_NAME}' created.")
    else:
        logger.info(f"Index '{INDEX_NAME}' already exists.")


def upsert_vectors(index, vectors_batch):
    """Upsert a batch of vectors via Pinecone's standard vectors API."""
    index.upsert(vectors=vectors_batch)


def main():
    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key:
        logger.error("PINECONE_API_KEY not set in .env — aborting.")
        return

    # Load documents
    documents = load_documents_from_dir(KNOWLEDGE_BASE_DIR)
    if not documents:
        logger.warning(f"No documents found in {KNOWLEDGE_BASE_DIR} — nothing to ingest.")
        return
    logger.info(f"Loaded {len(documents)} documents from knowledge base.")

    # Initialize embedding model
    logger.info(f"Loading embedding model '{EMBEDDING_MODEL_NAME}'...")
    model = SentenceTransformer(EMBEDDING_MODEL_NAME)

    # Initialize Pinecone
    pc = Pinecone(api_key=api_key)
    ensure_index(pc)

    # Initialize Pinecone index object for vectors API
    index = pc.Index(INDEX_NAME)

    # Embed and upsert vectors in batches via vectors API
    vec_batch = []
    upserted = 0
    for i, doc in enumerate(documents):
        text = doc["text"]
        if not text:
            logger.warning(f"Skipping empty text at {doc['file']}:{doc['line']}")
            continue
        embedding = model.encode(text).tolist()
        vector_id = f"{doc['file']}:{doc['line']}"
        vec_batch.append({
            "id": vector_id,
            "values": embedding,
            "metadata": {
                "text": text,
                "category": doc["category"],
                "source": doc["source"],
                "file": doc["file"],
            },
        })

        # Upsert in batches
        if len(vec_batch) >= BATCH_SIZE:
            try:
                upsert_vectors(index, vec_batch)
                upserted += len(vec_batch)
                logger.info(f"Upserted {len(vec_batch)} vectors (total: {upserted}/{len(documents)})")
            except Exception as e:
                logger.error(f"Failed to upsert batch at doc {i + 1}: {e}")
                raise
            vec_batch = []

    # Upsert remaining
    if vec_batch:
        try:
            upsert_vectors(index, vec_batch)
            upserted += len(vec_batch)
        except Exception as e:
            logger.error(f"Failed to upsert final batch: {e}")
            raise
        logger.info(f"Upserted final {len(vec_batch)} vectors.")

    logger.info(f"Total upserted: {upserted} vectors into index '{INDEX_NAME}'.")


if __name__ == "__main__":
    main()
