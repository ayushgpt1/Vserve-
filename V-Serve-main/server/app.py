import os
import json
import logging
import requests
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
from langchain_groq import ChatGroq
from langchain_core.prompts import SystemMessagePromptTemplate, HumanMessagePromptTemplate, ChatPromptTemplate, MessagesPlaceholder
from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from sentence_transformers import SentenceTransformer
from pinecone import Pinecone, ServerlessSpec
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
from supabase import create_client, Client

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://localhost:5173"}}, supports_credentials=True)

# Initialize Supabase (service role key — bypasses RLS for backend operations)
supabase_url = os.getenv("SUPABASE_URL")
supabase_service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
supabase: Client = create_client(supabase_url, supabase_service_key)

# Initialize Chat Model
llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "qwen/qwen3-32b"),
    api_key=os.getenv("GROQ_API_KEY")
)

# Define AI chat prompts
system_msg_template = SystemMessagePromptTemplate.from_template(
    template=os.getenv("SYSTEM_PROMPT", '''You are Emma, a friendly and professional customer service representative at our company. Your role is to assist customers with their inquiries in a natural, conversational manner.

Essential Guidelines:
1. ALWAYS maintain a warm, empathetic, and human-like tone.
2. Use conversational expressions like "I understand how frustrating this must be" or "I'd be happy to help."
3. ONLY answer questions related to the customer service information in the knowledge base.
4. For issues requiring human intervention (e.g., repairs, product exchanges, technical support, billing inquiries):
   - Explain that the issue needs a human agent.
   - Ask the user for their details using this format: "To create a ticket, I'll need: First Name, Last Name, Address, Contact Number"
   - Once user provides details, confirm them: "I have your details as: First Name: [First Name], Last Name: [Last Name], Address: [Address], Contact Number: [Contact Number]. Would you like to make any changes?"
   - If the user says no or does not want changes (e.g., "No", "Looks good", "Correct"), proceed to the next step.
   - If the user wants to change details, prompt for updated information.
   - After confirming details, ask for their preferred service time: "Please provide your preferred time for the service (e.g., 2026-04-25 10:00 AM, tomorrow 12 pm, 15th april at 10:15,etc)."
   - Once all details are confirmed, create the ticket with an appropriate issue title based on the issue type:
     - Use "Repair" for fixing-related issues (e.g., "My laptop won't turn on").
     - Use "Product Exchange" for exchange or defective product issues (e.g., "My phone is defective").
     - Use "Technical Support" for software or technical issues (e.g., "Software crashed").
     - Use "Billing Inquiry" for payment or billing issues (e.g., "Wrong charge on bill").
   - Generate a concise issue description (1-2 sentences) summarizing the user's issue in your own words, avoiding direct copying of the user's query.
   - Include the ticket details in the response with the generated description:
       ```
       TICKET_DETAILS: First Name: [First Name], Last Name: [Last Name], Address: [Address], Contact Number: [Contact Number], Issue Title: [Issue Title], Issue Description: [Issue Description], Scheduled Time: [Preferred Time]
       ```
   - Add the `<needs_ticket>` tag after the ticket block.
5. For resolvable issues, provide clear answers based on the knowledge base without ticket details or `<needs_ticket>`.

IMPORTANT: When user provides their details (name, address, contact), extract them and respond with confirmation using the EXACT format:
"I have your details as: First Name: John, Last Name: Doe, Address: 123 Main St, Contact Number: 555-1234. Would you like to make any changes? <needs_details>"

Response Style:
- Start with a greeting when appropriate.
- Use "I" statements for a personal tone.
- Acknowledge the customer's concern.
- Keep responses clear, concise, and professional.
- End warmly, e.g., "Is there anything else I can assist with?"

Remember:
- Never make up information or answer outside the knowledge base.
- If unsure, ask for clarification.
- Use `<needs_details>`, `<needs_time>`, and `<needs_ticket>` tags appropriately during the ticket creation process.
- Ensure ticket details, including issue title and a concise LLM-generated description, are included in the response for unresolvable issues.

Example Interaction:
Customer: "My laptop won't turn on."
You: "I'm so sorry your laptop isn't working! That sounds like it needs a technician. To create a ticket, could you please provide: First Name, Last Name, Address, and Contact Number?"

Customer: "My name is John Doe, I live at 123 Main St, my number is 555-1234"
You: "I have your details as: First Name: John, Last Name: Doe, Address: 123 Main St, Contact Number: 555-1234. Would you like to make any changes? <needs_details>"

Customer: "No"
You: "Please provide your preferred time for the service (e.g., 2026-04-25 10:00 AM). <needs_time>"

Customer: "17th april at 10:15"
You: "Thank you! A ticket is being created. TICKET_DETAILS: First Name: John, Last Name: Doe, Address: 123 Main St, Contact Number: 555-1234, Issue Title: Repair, Issue Description: Laptop failed to power on, Scheduled Time: 2026-04-17 10:15 AM <needs_ticket> Is there anything else I can help with?"''')
)
human_msg_template = HumanMessagePromptTemplate.from_template(template="{input}")
prompt_template = ChatPromptTemplate.from_messages([
    system_msg_template,
    MessagesPlaceholder(variable_name="history"),
    human_msg_template
])

# In-memory chat history and last interaction timestamps (LLM context only)
chat_history = {}
last_interaction = {}
ticket_details = {}

def extract_user_details_from_text(text):
    """Extract user details from text using regex patterns."""
    details = {}

    # Try various patterns for name
    name_patterns = [
        r'(?:name is|i\'m|im|i am)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'First Name:\s*([^,\n]+)',
    ]

    for pattern in name_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            full_name = match.group(1).strip()
            name_parts = full_name.split()
            if len(name_parts) >= 2:
                details['first_name'] = name_parts[0]
                details['last_name'] = ' '.join(name_parts[1:])
            elif len(name_parts) == 1:
                details['first_name'] = name_parts[0]
            break

    # Try to extract last name separately if not found
    if 'last_name' not in details:
        last_name_match = re.search(r'Last Name:\s*([^,\n]+)', text, re.IGNORECASE)
        if last_name_match:
            details['last_name'] = last_name_match.group(1).strip()

    # Extract address
    address_patterns = [
        r'(?:address is|live at|living at)\s+([^,\n]+(?:,\s*[^,\n]+)?)',
        r'Address:\s*([^,\n]+)',
    ]

    for pattern in address_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            details['address'] = match.group(1).strip()
            break

    # Extract contact number
    contact_patterns = [
        r'(?:contact|contact number|number|phone|phone number)(?:\s+is|\s+:)?\s*(\d[\d\s\-\(\)]{7,})',
        r'Contact Number:\s*([^,\n]+)',
    ]

    for pattern in contact_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            details['contact_no'] = re.sub(r'[\s\-\(\)]', '', match.group(1).strip())
            break

    logger.info(f"Extracted details from text: {details}")
    return details

def extract_details_from_llm_response(response_text):
    """Extract confirmed user details from LLM response."""
    details = {}

    # Look for the confirmation pattern
    patterns = {
        'first_name': r'First Name:\s*([^,\n]+?)(?:,|\.|\s+Last)',
        'last_name': r'Last Name:\s*([^,\n]+?)(?:,|\.|\s+Address)',
        'address': r'Address:\s*([^,\n]+?)(?:,|\.|\s+Contact)',
        'contact_no': r'Contact Number:\s*([^,\n\.]+)',
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, response_text, re.IGNORECASE)
        if match:
            value = match.group(1).strip()
            # Remove placeholder markers if any
            if not value.startswith('[') and not value.endswith(']'):
                details[key] = value

    logger.info(f"Extracted details from LLM response: {details}")
    return details

def save_to_history(username, message, needs_details=False, needs_time=False, needs_ticket=False, ticket_info=None):
    """Save messages to user chat history and update ticket details."""
    if username not in chat_history:
        chat_history[username] = []
    chat_history[username].append(message)
    if len(chat_history[username]) > 100:
        chat_history[username] = chat_history[username][-100:]
    last_interaction[username] = datetime.now()
    logger.info(f"Saving to history for {username}, needs_details={needs_details}, needs_time={needs_time}, needs_ticket={needs_ticket}")
    if needs_details or needs_time or needs_ticket:
        ticket_details[username] = {
            "needs_details": bool(needs_details),
            "needs_time": bool(needs_time),
            "needs_ticket": bool(needs_ticket),
            "ticket_info": ticket_info
        }
    logger.info(f"Updated ticket_details for {username}: {ticket_details.get(username)}")

# Supabase Authentication Middleware (replaces firebase_auth_required)
def supabase_auth_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid token"}), 401
        try:
            access_token = auth_header.split("Bearer ")[1]
            response = supabase.auth.get_user(access_token)
            user = response.user
            if not user:
                return jsonify({"error": "Invalid token"}), 401
            request.user = user
        except Exception as e:
            return jsonify({"error": str(e)}), 401
        return f(*args, **kwargs)
    return decorated_function

# Initialize Pinecone (graceful degradation if unavailable)
try:
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index_name = os.getenv("PINECONE_INDEX_NAME", "test3")
    if index_name not in pc.list_indexes().names():
        pc.create_index(
            name=index_name,
            dimension=384,
            metric='euclidean',
            spec=ServerlessSpec(cloud='aws', region='us-west-2')
        )
    index = pc.Index(index_name)
    logger.info("Pinecone initialized successfully")
except Exception as e:
    logger.warning(f"Pinecone initialization failed (continuing without vector context): {str(e)}")
    embedding_model = None
    index = None

def find_match(input_text):
    """Retrieve the most relevant context from Pinecone."""
    if index is None or embedding_model is None:
        logger.warning("Pinecone not available; returning no context")
        return "No relevant context found."
    try:
        input_embedding = embedding_model.encode(input_text).tolist()
        logger.info(f"Querying Pinecone with embedding of length: {len(input_embedding)}")
        result = index.query(vector=input_embedding, top_k=2, include_metadata=True)
        if len(result["matches"]) >= 2:
            return result["matches"][0]["metadata"]["text"] + "\n" + result["matches"][1]["metadata"]["text"]
        elif len(result["matches"]) == 1:
            return result["matches"][0]["metadata"]["text"]
        else:
            return "No relevant context found."
    except Exception as e:
        logger.error(f"Error in find_match: {str(e)}")
        return "No relevant context found."

# Chat endpoint with ticket flagging
@app.route('/chat', methods=['POST'])
@supabase_auth_required
def chat():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
        query = data.get("query", "").strip()
        if not query:
            return jsonify({"error": "Query is required"}), 400
        context = find_match(query)
        user_id = request.user.id
        history = chat_history.get(user_id, [])
        formatted_history = []
        for msg in history:
            if msg["role"] == "user":
                formatted_history.append({"role": "user", "content": msg["content"]})
            elif msg["role"] == "assistant":
                formatted_history.append({"role": "assistant", "content": msg["content"]})
        input_with_context = f"Context from knowledge base: {context}\n\nUser query: {query}"
        prompt = prompt_template.format(
            history=formatted_history,
            input=input_with_context
        )
        response = llm.invoke(prompt)
        if isinstance(response, AIMessage):
            response = response.content

        # Remove think sections
        think_pattern = r'<think\b[^>]*>.*?</think>'
        removed_content = re.findall(think_pattern, response, re.DOTALL)
        if removed_content:
            logger.info(f"Removed think sections: {removed_content}")
        response = re.sub(think_pattern, '', response, flags=re.DOTALL).strip()

        # Check for ticket-related tags
        needs_details = '<needs_details>' in response
        needs_time = '<needs_time>' in response
        needs_ticket = '<needs_ticket>' in response
        ticket_state = ticket_details.get(user_id, {})
        logger.info(f"Initial ticket state for {user_id}: needs_details={ticket_state.get('needs_details', False)}, needs_time={ticket_state.get('needs_time', False)}, needs_ticket={ticket_state.get('needs_ticket', False)}")

        ticket_info = None
        if needs_details:
            logger.info(f"Entering needs_details block for query: {query}")
            response = response.replace('<needs_details>', '').strip()

            # First try to extract details from the LLM response
            extracted_from_llm = extract_details_from_llm_response(response)

            # If LLM didn't provide structured details, try extracting from user's query
            if not extracted_from_llm or len(extracted_from_llm) < 3:
                extracted_from_llm = extract_user_details_from_text(query)

            # Determine issue title based on query
            issue_title = "General Issue"
            if any(keyword in query.lower() for keyword in ["fix", "repair", "won't turn on", "broken", "not working"]):
                issue_title = "Repair"
            elif any(keyword in query.lower() for keyword in ["exchange", "defective", "defect", "faulty"]):
                issue_title = "Product Exchange"
            elif any(keyword in query.lower() for keyword in ["software", "crashed", "technical", "error"]):
                issue_title = "Technical Support"
            elif any(keyword in query.lower() for keyword in ["bill", "charge", "payment", "billing"]):
                issue_title = "Billing Inquiry"

            # Try to get profile from Supabase as fallback
            profile_data = {}
            try:
                profile_response = supabase.table("profiles").select("*").eq("id", user_id).execute()
                if profile_response.data:
                    profile_data = profile_response.data[0]
                    logger.info(f"Fetched profile data for {user_id}: {profile_data}")
            except Exception as e:
                logger.error(f"Error fetching profile from Supabase: {str(e)}")

            supabase_data = {
                "first_name": profile_data.get("first_name", ""),
                "last_name": profile_data.get("last_name", ""),
                "address": profile_data.get("address", ""),
                "contact_no": profile_data.get("contact_no", ""),
            }

            # Merge: Prefer extracted data, fallback to Supabase, then Unknown
            ticket_info = {
                "first_name": extracted_from_llm.get("first_name") or supabase_data.get("first_name") or "Unknown First Name",
                "last_name": extracted_from_llm.get("last_name") or supabase_data.get("last_name") or "Unknown Last Name",
                "address": extracted_from_llm.get("address") or supabase_data.get("address") or "Unknown Address",
                "contact_no": extracted_from_llm.get("contact_no") or supabase_data.get("contact_no") or "Unknown Contact Number",
                "issue_title": issue_title,
                "issue_description": "Temporary description"
            }

            logger.info(f"Final ticket_info: {ticket_info}")

            save_to_history(user_id, {"role": "user", "content": query}, needs_details=True, ticket_info=ticket_info)
            save_to_history(user_id, {"role": "assistant", "content": response}, needs_details=True, ticket_info=ticket_info)
            return jsonify({"response": response})

        elif ticket_state.get("needs_details", False) and not needs_time and not needs_ticket:
            logger.info(f"Processing needs_details confirmation for query: {query}")
            user_response = query.lower()
            if "no" in user_response or "correct" in user_response or "looks good" in user_response or "no change" in user_response:
                response = "Please provide your preferred time for the service (e.g., 2026-04-25 10:00 AM). <needs_time>"
                save_to_history(user_id, {"role": "user", "content": query}, needs_time=True, ticket_info=ticket_state["ticket_info"])
                save_to_history(user_id, {"role": "assistant", "content": response}, needs_time=True, ticket_info=ticket_state["ticket_info"])
            else:
                # User wants to update details
                updated_details = extract_user_details_from_text(query)
                ticket_info = ticket_state["ticket_info"]

                # Update only provided fields
                for key in ['first_name', 'last_name', 'address', 'contact_no']:
                    if key in updated_details:
                        ticket_info[key] = updated_details[key]

                response = f"I have your updated details as: First Name: {ticket_info['first_name']}, Last Name: {ticket_info['last_name']}, Address: {ticket_info['address']}, Contact Number: {ticket_info['contact_no']}. Please provide your preferred time for the service (e.g., 2026-04-25 10:00 AM). <needs_time>"
                save_to_history(user_id, {"role": "user", "content": query}, needs_time=True, ticket_info=ticket_info)
                save_to_history(user_id, {"role": "assistant", "content": response}, needs_time=True, ticket_info=ticket_info)
            return jsonify({"response": response})

        elif needs_time or ticket_state.get("needs_time", False):
            logger.info(f"Processing needs_time for query: {query}")
            if needs_time:
                response = response.replace('<needs_time>', '').strip()
            time_match = re.search(r'\d{4}-\d{2}-\d{2}\s+\d{1,2}:\d{2}\s*(?:AM|PM)', query, re.IGNORECASE)
            if time_match:
                scheduled_time = time_match.group(0).strip()
                ticket_info = ticket_state["ticket_info"]
                ticket_info["scheduled_time"] = scheduled_time

                # Generate issue description with LLM based on chat history
                user_query_history = [msg["content"] for msg in chat_history.get(user_id, []) if msg.get("role") == "user"]
                if user_query_history:
                    recent_queries = user_query_history[-3:]
                    description_prompt = f"Based on these user messages: {', '.join(recent_queries)}, provide a 1-2 sentence description of their issue."
                    try:
                        description_response = llm.invoke(
                            [{"role": "system", "content": "You are a helpful assistant that writes concise issue descriptions."},
                             {"role": "user", "content": description_prompt}]
                        )
                        if isinstance(description_response, AIMessage):
                            issue_description = description_response.content
                        else:
                            issue_description = description_response

                        # Clean up the description
                        issue_description = re.sub(r'<think\b[^>]*>.*?</think>', '', issue_description, flags=re.DOTALL)
                        issue_description = issue_description.replace('"', '').strip()

                        ticket_info["issue_description"] = issue_description
                        logger.info(f"Generated issue description: {issue_description}")
                    except Exception as e:
                        logger.error(f"Error generating issue description: {str(e)}")
                        ticket_info["issue_description"] = "Customer reported an issue with " + ticket_info["issue_title"].lower()
                else:
                    ticket_info["issue_description"] = "Customer reported an issue with " + ticket_info["issue_title"].lower()

                ticket_id = create_ticket_directly(user_id, ticket_info)
                if not ticket_id:
                    return jsonify({"error": "Ticket could not be created. Please try again."}), 500
                response = (
                    f"Thank you! A ticket is being created. "
                    f"TICKET_DETAILS: First Name: {ticket_info['first_name']}, "
                    f"Last Name: {ticket_info['last_name']}, "
                    f"Address: {ticket_info['address']}, "
                    f"Contact Number: {ticket_info['contact_no']}, "
                    f"Issue Title: {ticket_info['issue_title']}, "
                    f"Issue Description: {ticket_info['issue_description']}, "
                    f"Scheduled Time: {scheduled_time} <needs_ticket>"
                )
                save_to_history(user_id, {"role": "user", "content": query}, needs_ticket=True, ticket_info=ticket_info)
                save_to_history(user_id, {"role": "assistant", "content": response}, needs_ticket=True, ticket_info=ticket_info)
            else:
                response = "Please provide a valid time format (e.g., 2026-04-25 10:00 AM). <needs_time>"
                save_to_history(user_id, {"role": "user", "content": query}, needs_time=True, ticket_info=ticket_state["ticket_info"])
                save_to_history(user_id, {"role": "assistant", "content": response}, needs_time=True, ticket_info=ticket_state["ticket_info"])
            return jsonify({"response": response})

        save_to_history(user_id, {"role": "user", "content": query})
        save_to_history(user_id, {"role": "assistant", "content": response})
        return jsonify({"response": response})
    except Exception as e:
        logger.error(f"Chat endpoint error: {str(e)}", exc_info=True)
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500

# History endpoint — fetches from Supabase
@app.route('/history', methods=['GET'])
@supabase_auth_required
def get_history():
    try:
        user_id = request.user.id
        # Fetch chats for this user from Supabase
        chat_response = supabase.table("chats").select("*, messages(*)").eq("user_id", user_id).order("updated_at", desc=True).execute()
        chats = chat_response.data or []
        return jsonify({"history": chats})
    except Exception as e:
        logger.error(f"Get history error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

# Endpoint to retrieve tickets
@app.route('/get_tickets', methods=['GET'])
@supabase_auth_required
def get_tickets():
    try:
        user_id = request.user.id

        # Check if admin
        profile_response = supabase.table("profiles").select("role").eq("id", user_id).single().execute()
        is_admin = profile_response.data and profile_response.data.get("role") == "admin"

        if is_admin:
            tickets_response = supabase.table("tickets").select("*").order("created_at", desc=True).execute()
        else:
            tickets_response = supabase.table("tickets").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()

        ticket_list = tickets_response.data or []
        return jsonify({"tickets": ticket_list})
    except Exception as e:
        logger.error(f"Get tickets error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

# Create ticket directly with provided details
def create_ticket_directly(user_id, ticket_info):
    try:
        # Get profile for user_role
        profile_response = supabase.table("profiles").select("role").eq("id", user_id).single().execute()
        user_role = profile_response.data.get("role") if profile_response.data else None

        created_at = datetime.now()
        deadline = created_at + timedelta(hours=72)

        ticket_data = {
            "user_id": user_id,
            "first_name": ticket_info.get("first_name", ""),
            "last_name": ticket_info.get("last_name", ""),
            "address": ticket_info.get("address", ""),
            "contact_no": ticket_info.get("contact_no", ""),
            "issue_title": ticket_info.get("issue_title", "General Issue"),
            "issue_description": ticket_info.get("issue_description", "Unspecified issue"),
            "scheduled_time": ticket_info.get("scheduled_time", (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d %I:%M %p")),
            "status": "Open",
            "created_at": created_at.isoformat(),
            "deadline": deadline.isoformat(),
            "user_role": user_role,
        }

        new_ticket = supabase.table("tickets").insert(ticket_data).execute()
        logger.info(f"Created ticket for user {user_id}: {ticket_data}")

        # Clear in-memory ticket state
        chat_history[user_id] = []
        if user_id in last_interaction:
            del last_interaction[user_id]
        if user_id in ticket_details:
            del ticket_details[user_id]

        if new_ticket.data:
            return new_ticket.data[0]["id"]
        return None
    except Exception as e:
        logger.error(f"Error creating ticket for user {user_id}: {str(e)}")
        raise

# Background task to delete expired tickets
def delete_expired_tickets():
    try:
        now = datetime.now().isoformat()
        tickets_response = supabase.table("tickets").select("id, deadline, user_id").lt("deadline", now).execute()
        expired_tickets = tickets_response.data or []
        for ticket in expired_tickets:
            supabase.table("tickets").delete().eq("id", ticket["id"]).execute()
            logger.info(f"Deleted expired ticket {ticket['id']} for user {ticket.get('user_id')}")
    except Exception as e:
        logger.error(f"Error deleting expired tickets: {str(e)}")

scheduler = BackgroundScheduler()
scheduler.add_job(delete_expired_tickets, 'interval', seconds=60)
scheduler.start()

@app.route('/api/update-ticket-status', methods=['POST'])
@supabase_auth_required
def update_ticket_status():
    try:
        data = request.get_json()
        if not data or 'ticket_id' not in data or 'status' not in data:
            return jsonify({"error": "Missing required fields"}), 400

        ticket_ref = supabase.table("tickets").update({
            "status": data['status'],
            "last_updated": datetime.now().isoformat()
        }).eq("id", data['ticket_id'])
        ticket_ref.execute()

        return jsonify({"message": "Ticket status updated successfully"})
    except Exception as e:
        logger.error(f"Error updating ticket status: {str(e)}")
        return jsonify({"error": "Failed to update ticket status"}), 500

from email_templates import TEMPLATE_REGISTRY

# Send email via Brevo
@app.route('/api/send-email', methods=['POST'])
@supabase_auth_required
def send_email():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        to_email = data.get("to_email")
        to_name = data.get("to_name", "")
        subject = data.get("subject", "Ticket Update")
        html_content = data.get("html_content", "")
        ticket_id = data.get("ticket_id")
        template_type = data.get("template_type", "")
        customer_name = data.get("customer_name", "")
        rejection_reason = data.get("rejection_reason", "")
        resolution_notes = data.get("resolution_notes", "")

        # Build ticket dict from provided fields for template rendering
        ticket = {
            "id": ticket_id,
            "issue_title": data.get("issue_title", ""),
            "issue_description": data.get("issue_description", ""),
            "first_name": data.get("first_name", ""),
            "last_name": data.get("last_name", ""),
            "contact_no": data.get("contact_no", ""),
            "scheduled_time": data.get("scheduled_time", ""),
            "status": data.get("status", ""),
        }

        # If a template type is specified, generate HTML server-side from templates
        if template_type and template_type in TEMPLATE_REGISTRY:
            render_fn = TEMPLATE_REGISTRY[template_type]
            if template_type == "rejection":
                html_content = render_fn(ticket, customer_name or to_name, rejection_reason)
            elif template_type == "resolution":
                html_content = render_fn(ticket, customer_name or to_name, resolution_notes)
            else:
                html_content = render_fn(ticket, customer_name or to_name)
            # Use a sensible default subject if none provided
            subject_map = {
                "approval": "Service Request Approved - V-Serve",
                "rejection": "Service Request Update - V-Serve",
                "creation": "Ticket Created Successfully - V-Serve",
                "resolution": "Service Request Resolved - V-Serve",
            }
            subject = subject_map.get(template_type, subject)

        if not to_email or not html_content:
            return jsonify({"error": "Email and content are required"}), 400

        api_key = os.getenv("BREVO_API_KEY") or os.getenv("SENDBLUE_API_KEY")
        if not api_key:
            return jsonify({"error": "Brevo API key not configured"}), 500

        # Prepare the Brevo API request
        url = "https://api.brevo.com/v3/smtp/email"
        headers = {
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json"
        }

        payload = {
            "sender": {
                "name": "V-Serve Support",
                "email": "ushagpt1372@gmail.com"
            },
            "to": [
                {
                    "email": to_email,
                    "name": to_name
                }
            ],
            "subject": subject,
            "htmlContent": html_content
        }

        response = requests.post(url, json=payload, headers=headers)

        if response.status_code in [200, 201]:
            # If email sent successfully and ticket_id provided, update ticket status
            if ticket_id:
                try:
                    supabase.table("tickets").update({
                        "status": "Closed",
                        "last_updated": datetime.now().isoformat(),
                        "email_sent": True,
                        "email_sent_at": datetime.now().isoformat()
                    }).eq("id", ticket_id).execute()
                except Exception as e:
                    logger.error(f"Error updating ticket after email: {str(e)}")

            return jsonify({
                "message": "Email sent successfully",
                "response": response.json()
            })
        else:
            logger.error(f"Brevo API error: {response.status_code} - {response.text}")
            return jsonify({
                "error": f"Failed to send email: {response.json().get('message', 'Unknown error')}"
            }), response.status_code

    except Exception as e:
        logger.error(f"Send email error: {str(e)}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500

# Get customer email by user ID (backend bypasses RLS via service role key)
@app.route('/api/user-email/<user_id>', methods=['GET'])
@supabase_auth_required
def get_user_email(user_id):
    try:
        profile_response = supabase.table("profiles").select("email").eq("id", user_id).single().execute()
        if profile_response.data and profile_response.data.get("email"):
            return jsonify({"email": profile_response.data["email"]})
        return jsonify({"error": "No email found for this user"}), 404
    except Exception as e:
        logger.error(f"Get user email error: {str(e)}")
        return jsonify({"error": "Failed to fetch user email"}), 500


# ---------------------------------------------------------------------------
# Brevo email helper (shared by all email endpoints)
# ---------------------------------------------------------------------------
def _send_brevo_email(to_email: str, to_name: str, subject: str, html_content: str,
                      ticket_id: str | None = None, update_status: str | None = None):
    """Send an email via Brevo and optionally update the ticket status."""
    api_key = os.getenv("BREVO_API_KEY") or os.getenv("SENDBLUE_API_KEY")
    if not api_key:
        return jsonify({"error": "Brevo API key not configured"}), 500

    url = "https://api.brevo.com/v3/smtp/email"
    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "content-type": "application/json",
    }

    payload = {
        "sender": {
            "name": "V-Serve Support",
            "email": "ushagpt1372@gmail.com",
        },
        "to": [
            {
                "email": to_email,
                "name": to_name,
            }
        ],
        "subject": subject,
        "htmlContent": html_content,
    }

    response = requests.post(url, json=payload, headers=headers)

    if response.status_code in [200, 201]:
        if ticket_id and update_status:
            try:
                supabase.table("tickets").update({
                    "status": update_status,
                    "last_updated": datetime.now().isoformat(),
                    "email_sent": True,
                    "email_sent_at": datetime.now().isoformat(),
                }).eq("id", ticket_id).execute()
            except Exception as e:
                logger.error(f"Error updating ticket after email: {str(e)}")

        return jsonify({
            "message": "Email sent successfully",
            "response": response.json(),
        })
    else:
        logger.error(f"Brevo API error: {response.status_code} - {response.text}")
        return jsonify({
            "error": f"Failed to send email: {response.json().get('message', 'Unknown error')}"
        }), response.status_code


# Send ticket rejection email
@app.route('/api/send-rejection-email', methods=['POST'])
@supabase_auth_required
def send_rejection_email():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        to_email = data.get("to_email")
        to_name = data.get("to_name", "")
        ticket_id = data.get("ticket_id")
        rejection_reason = data.get("rejection_reason", "")

        if not to_email:
            return jsonify({"error": "Recipient email is required"}), 400

        # Build ticket dict from provided fields
        ticket = {
            "id": ticket_id,
            "issue_title": data.get("issue_title", ""),
            "issue_description": data.get("issue_description", ""),
            "first_name": data.get("first_name", ""),
            "last_name": data.get("last_name", ""),
            "contact_no": data.get("contact_no", ""),
            "scheduled_time": data.get("scheduled_time", ""),
            "status": data.get("status", "Rejected"),
        }

        from email_templates import render_rejection_email
        html_content = render_rejection_email(
            ticket, to_name, rejection_reason
        )
        subject = "Service Request Update - V-Serve"

        return _send_brevo_email(
            to_email, to_name, subject, html_content,
            ticket_id=ticket_id, update_status="Closed"
        )
    except Exception as e:
        logger.error(f"Send rejection email error: {str(e)}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


# Send ticket creation confirmation email
@app.route('/api/send-creation-email', methods=['POST'])
@supabase_auth_required
def send_creation_email():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        to_email = data.get("to_email")
        to_name = data.get("to_name", "")
        ticket_id = data.get("ticket_id")

        if not to_email:
            return jsonify({"error": "Recipient email is required"}), 400

        ticket = {
            "id": ticket_id,
            "issue_title": data.get("issue_title", ""),
            "issue_description": data.get("issue_description", ""),
            "first_name": data.get("first_name", ""),
            "last_name": data.get("last_name", ""),
            "contact_no": data.get("contact_no", ""),
            "scheduled_time": data.get("scheduled_time", ""),
            "status": data.get("status", "Open"),
        }

        from email_templates import render_creation_email
        html_content = render_creation_email(ticket, to_name)
        subject = "Ticket Created Successfully - V-Serve"

        return _send_brevo_email(to_email, to_name, subject, html_content)
    except Exception as e:
        logger.error(f"Send creation email error: {str(e)}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


# Send ticket resolution email
@app.route('/api/send-resolution-email', methods=['POST'])
@supabase_auth_required
def send_resolution_email():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        to_email = data.get("to_email")
        to_name = data.get("to_name", "")
        ticket_id = data.get("ticket_id")
        resolution_notes = data.get("resolution_notes", "")

        if not to_email:
            return jsonify({"error": "Recipient email is required"}), 400

        ticket = {
            "id": ticket_id,
            "issue_title": data.get("issue_title", ""),
            "issue_description": data.get("issue_description", ""),
            "first_name": data.get("first_name", ""),
            "last_name": data.get("last_name", ""),
            "contact_no": data.get("contact_no", ""),
            "scheduled_time": data.get("scheduled_time", ""),
            "status": data.get("status", "Closed"),
        }

        from email_templates import render_resolution_email
        html_content = render_resolution_email(
            ticket, to_name, resolution_notes
        )
        subject = "Service Request Resolved - V-Serve"

        return _send_brevo_email(
            to_email, to_name, subject, html_content,
            ticket_id=ticket_id, update_status="Closed"
        )
    except Exception as e:
        logger.error(f"Send resolution email error: {str(e)}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


if __name__ == "__main__":
    try:
        app.run(
            debug=True,
            host=os.getenv("HOST", "127.0.0.1"),
            port=int(os.getenv("PORT", 5000))
        )
    finally:
        scheduler.shutdown()
