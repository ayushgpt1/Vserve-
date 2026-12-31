# V-Serve Knowledge Base

Drop your IT support dataset files here. Supported formats: `.json`, `.jsonl`, `.csv`.

## How to use

1. Download your chosen datasets (see recommendations below)
2. Place the files in this folder (`server/knowledge_base/`)
3. Run the ingestion script:

```powershell
cd C:\Users\HP\Documents\GitHub\Vserve-VNPS-\V-Serve-main/server
python ingest_pinecone.py
```

## Recommended datasets

| Dataset | Format | Size | License | Best for |
|---------|--------|------|---------|----------|
| Mack IT Support Dataset | JSONL | 6.34 MB | MIT | Multi-turn troubleshooting dialogues |
| Technical Support Conversations | JSON | Small | - | Wi-Fi, printer, laptop, software issues |
| Customer IT Support – Multilingual Tickets | CSV | 28,587 records | CC BY 4.0 | Multi-language support tickets |
| IT Support Tickets Classification | - | 2,229 tickets | CC BY 4.0 | Ticket categorization |
| IT Helpdesk Synthetic Tickets | - | 500 tickets | MIT | Network & printer issue testing |

## What gets stored

Each record is converted to text (Q: question + A: answer + category), embedded with `all-MiniLM-L6-v2` (384 dims), and upserted to Pinecone index `test3`.

Emma's `find_match()` function will retrieve the top-2 most relevant documents from this index when a customer asks a question.

## Notes

- Make sure `PINECONE_API_KEY` is set in `server/.env`
- The index is created automatically if it doesn't exist
- Re-run the script whenever you add new datasets
- Large datasets may take a few minutes to embed and upsert
