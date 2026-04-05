<<<<<<< HEAD
# Employee Leave Management System (with AI Chatbot)

A fully responsive, production-ready full-stack application for managing employee leaves, checking leave balances, and answering company policy questions through a Retrieval-Augmented Generation (RAG) AI Chatbot.

## 🚀 Features

- **Employee Portal**: Apply for leaves, check historical requests, and view current leave allocations.
- **Admin Management System**: Admin users can securely approve or reject incoming leave requests directly through an administrative dashboard.
- **AI Policy Chatbot**: Employees can ask questions directly to an AI Chatbot that is aware of the internal company policy documents.
- **Cloud Database Support**: Dynamically connect and persist data to Cloud SQL databases (TiDB/MySQL/PostgreSQL) instead of just local SQLite.
- **Vector Search Engine**: Connects to the Pinecone Vector Database to allow lightning-fast text retrieval for the RAG chatbot.
- **Premium UI**: Uses a responsive dark-themed glassmorphism layout with buttery smooth animations.

---

## 🛠 Technology Stack

- **Backend:** Python FastAPI
- **Database:** SQLAlchemy ORM (configured for TiDB / MySQL / PostgreSQL)
- **Authentication:** JWT (JSON Web Tokens) with BCrypt Password Hashing
- **Frontend:** Jinja2 Templates, HTML5, Vanilla Flex/Grid CSS, JavaScript
- **Vector Database:** Pinecone (with FAISS fallback built-in)
- **AI & RAG:** LangChain, OpenAI Embeddings (`text-embedding-3-small`), OpenAI Chat Models (`gpt-3.5-turbo`)

---

## 📂 Project Structure

```text
employee_ai_system/
├── app/
│   ├── main.py          # FastAPI application & HTTP Routes definition
│   ├── database.py      # SQLAlchemy DB configuration
│   ├── models.py        # SQL Table Schemas (Users, Leaves, Documents)
│   ├── schemas.py       # Pydantic validation schemas
│   ├── auth.py          # JWT Generation, BCrypt hashing, Admin Route Guards
│   ├── leave.py         # Leave CRUD operations
│   ├── rag_pipeline.py  # Pinecone/LangChain RAG document chunking
│   └── chatbot.py       # API router for document uploading/chatting
├── documents/           # Seed folder for sample_policy text/pdf files
├── static/
│   └── style.css        # Premium Dark theme CSS stylesheet
├── templates/           # Jinja2 HTML Frontends
└── requirements.txt     # Python Dependencies
```

---

## 💻 Getting Started

### 1. Requirements
Ensure you are running **Python 3.9+** and have the following API keys ready:
* OpenAI API Key
* Pinecone API Key (Optional — will default to FAISS)
* Cloud Database URL (Optional — will default to SQLite)

### 2. Environment Setup
Create a virtual environment and install dependencies:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Start the Server
Start the FastAPI hypercorn/uvicorn server.
```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Then visit **http://localhost:8000** in your browser.

By default, an Admin account will automatically be created in your database if one does not exist:
* **Email:** `admin@company.com`
* **Password:** `admin123`

---

## ⚠️ Known Issues / Troubleshooting

* **OpenAI Quota Limits (`429 Error`):** If you attempt to upload a new document to the chatbot or attempt to chat and receive a *500 Internal Server Error*, you most likely have exhausted your OpenAI API credits (`insufficient_quota`). You will need to add credits manually to your API Platform account.
* **Pinecone Subdependency Issues:** Certain versions of `langchain-pinecone` require outdated versions of `numpy` that do not work cleanly on Windows machines running standard configurations. This system has a built-in FAISS fallback layer to safely absorb that error.
=======
# employee_ai_system
this is RAG app;ication
>>>>>>> 1f91531decc17b54476c3197a7b0b78e4ff76b10
