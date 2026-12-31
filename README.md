# V-Serve — AI Customer Service Chatbot

V-Serve is a full-stack customer service chatbot ("Emma") that helps users get IT support answers from a knowledge base, create service tickets, and receive email notifications — all powered by Supabase, Groq LLM, Pinecone vector search, and Brevo email.

## 🚀 Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.11 + Flask + Flask-CORS |
| **Frontend** | React 19 + Vite + Tailwind CSS + React Router DOM 7 |
| **Database** | Supabase (PostgreSQL) with Row Level Security |
| **Auth** | Supabase Auth (Google OAuth + email/password) |
| **LLM** | Groq (`qwen/qwen3-32b` via LangChain) |
| **Vector Search** | Pinecone (`all-MiniLM-L6-v2` embeddings, 384 dims) |
| **Email** | Brevo SMTP API (premium HTML templates) |
| **Speech** | `react-speech-recognition` (voice input) |
| **Scheduler** | APScheduler (expired ticket cleanup every 60s) |

## 📁 Project Structure

```
V-Serve-main/
├── server/
│   ├── app.py                     # Flask backend (chat, tickets, email, auth middleware)
│   ├── email_templates.py         # Premium HTML email templates (approval/rejection/creation/resolution)
│   ├── ingest_pinecone.py         # Pinecone knowledge-base ingestion script
│   ├── requirements.txt           # Python dependencies
│   ├── .env                       # Environment variables (not committed)
│   ├── backend.log                # Backend runtime log
│   └── knowledge_base/
│       ├── README.md              # Dataset recommendations & ingestion guide
│       ├── repair_faqs.jsonl
│       ├── exchange_faqs.jsonl
│       ├── technical_faqs.jsonl
│       ├── billing_faqs.jsonl
│       └── general.jsonl          # 29 documents total
├── app/vserve/
│   ├── src/
│   │   ├── App.jsx                # React router + route guards
│   │   ├── supabaseClient.js      # Supabase client (auto-refresh, persist session)
│   │   ├── pages/
│   │   │   ├── login.jsx          # Sign in / sign up (Google OAuth + email/password)
│   │   │   ├── chat.jsx           # Chat interface with voice input & ticket creation
│   │   │   └── admin.jsx          # Admin dashboard (ticket management + email)
│   │   └── components/
│   │       ├── EmailModal.jsx     # Brevo email template sender
│   │       ├── EmailModal.css
│   │       └── IssueCard.jsx
│   ├── vite.config.js
│   ├── package.json
│   └── README.md                  # Vite template README
├── supabase_schema.sql            # Supabase schema + RLS policies
├── PROJECT_SUMMARY.md             # Full project summary & migration notes
├── .gitignore
└── README.md                      # This file
```

## 🎯 Features

- **AI Chat ("Emma")**: Conversational customer service powered by Groq LLM with Pinecone knowledge-base retrieval
- **Voice Input**: Speech-to-text via `react-speech-recognition`
- **Ticket Creation**: State machine flow — collects user details, confirms, schedules service time, creates a ticket
- **Admin Dashboard**: View all tickets, approve/reject/resolve, send email notifications via Brevo
- **Role-Based Access**: `admin` vs `user` roles with Supabase RLS policies
- **Auth**: Google OAuth + email/password with auto-created profiles
- **Email Notifications**: Premium HTML templates for ticket approval, rejection, creation, and resolution
- **Ticket Expiry**: APScheduler deletes expired tickets (72h deadline) every 60 seconds
- **Real-time**: Supabase real-time subscriptions for chat and admin updates

## 🛠️ Setup

### Prerequisites

- Python 3.11+
- Node.js 18+ + npm
- Supabase account + project
- Pinecone account + index
- Brevo account + SMTP API key
- Groq API key

### 1. Clone the Repository

```bash
git clone https://github.com/ayushgpt1/Vserve-VNPS-.git
cd Vserve-VNPS-/V-Serve-main
```

### 2. Backend Setup

```bash
cd server

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# Install dependencies
pip install -r requirements.txt
```

Create a `server/.env` file:

```env
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key
BREVO_API_KEY=your_brevo_api_key
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=vserve-knowledge-base
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=qwen/qwen3-32b
ALLOWED_ORIGINS=http://localhost:5173
DEBUG=True
```

Run the backend:

```bash
python app.py
# → http://localhost:5000
```

### 3. Frontend Setup

```bash
cd app/vserve
npm install
npm run dev
# → http://localhost:5173
```

### 4. Database (Supabase)

Run `supabase_schema.sql` in your Supabase project's SQL Editor to create tables and RLS policies:

- `profiles` — user profiles with roles
- `chats` — chat sessions
- `messages` — chat messages
- `tickets` — service tickets with status tracking

### 5. Pinecone Knowledge Base

Add your FAQ documents to `server/knowledge_base/` (`.jsonl`, `.json`, or `.csv`), then run:

```bash
cd server
python ingest_pinecone.py
```

This embeds documents with `all-MiniLM-L6-v2` and upserts them to Pinecone.

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/chat` | Send a message to Emma (chat + ticket flow) |
| `GET` | `/history` | Get chat history for a user |
| `GET` | `/get_tickets` | Get tickets (user's own or all if admin) |
| `POST` | `/api/update-ticket-status` | Update ticket status (admin) |
| `POST` | `/api/send-email` | Send custom email via Brevo |
| `POST` | `/api/send-rejection-email` | Send ticket rejection email |
| `POST` | `/api/send-creation-email` | Send ticket creation email |
| `POST` | `/api/send-resolution-email` | Send ticket resolution email |
| `GET` | `/api/user-email/<user_id>` | Get a user's email (admin, bypasses RLS) |

## 🗄️ Database Schema

**Tables:** `profiles`, `chats`, `messages`, `tickets`

All tables have Row Level Security (RLS) enabled:
- Users can only access their own profiles, chats, messages, and tickets
- Admins (`role = 'admin'` in profiles) can view/update/delete all tickets and profiles

Key ticket fields: `issue_title`, `issue_description`, `scheduled_time`, `status` (Open/In Progress/Closed/Rejected/Overdue), `email_sent`, `deadline` (72h from creation)

## 🎨 Email Templates

Four premium HTML templates in `server/email_templates.py`:
- **Approval** — ticket approved notification
- **Rejection** — ticket rejected notification
- **Creation** — ticket created confirmation
- **Resolution** — ticket resolved notification

All use a navy/white design, inline CSS for Gmail compatibility, responsive tables, and status badges.

## 🧠 How Emma Works

1. User sends a message in the chat
2. The LLM (Groq `qwen/qwen3-32b`) analyzes the intent against the Pinecone knowledge base
3. If the issue needs human intervention (`needs_ticket` tag), Emma collects user details → confirms → schedules time → creates a ticket
4. Admins see the ticket in the dashboard and can approve/reject/resolve with email notifications
5. Expired tickets (72h) are automatically cleaned up by APScheduler

## 🔐 Authentication

- **Google OAuth**: Configure in Supabase Auth settings
- **Email/Password**: Standard Supabase Auth
- On signup, a profile is auto-created with `role = 'user'`
- Admins must have their role manually set to `'admin'` in the `profiles` table

## 📝 License

MIT

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

**Built with** ❤️ for customer service automation
