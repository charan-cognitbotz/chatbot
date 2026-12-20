# DocuMind AI

A local multi-PDF RAG chatbot using FastAPI, React/Vite, MongoDB, Qdrant, Sentence Transformers, Tesseract OCR, and Groq.

## Quick start

Install Python 3.14, Node.js 20+, MongoDB Atlas, and Tesseract OCR. Copy `.env.example` to `.env`, set `GROQ_API_KEY`, then run:

```powershell
cd backend
py -3.14 -m venv .venv-fastembed
.\.venv-fastembed\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. API docs: http://localhost:8000/docs.

The backend uses init → chunk → complete uploads, page-by-page extraction, OCR fallback, batched embeddings, Qdrant retrieval, MongoDB metadata/history, and background processing. It does not load a complete large PDF into RAM or send PDFs to Groq.

## College assistant accounts

The application opens with a login/register page. Accounts, password hashes, opaque login sessions, documents, messages, and chat sessions are stored/scoped in MongoDB by `user_id`. Qdrant retrieval is filtered by the authenticated user, so one student's documents and chats are not returned to another student. The LLM system prompt positions DocuMind as a college study assistant and requires grounded answers with PDF/page citations.

## Start local ChromaDB

Docker is not required. The backend uses ChromaDB's embedded persistent mode and stores its local index under `storage/chroma`.

If Tesseract is not on `PATH`, set `TESSERACT_CMD` in `.env` to the full executable path, for example `C:\Program Files\Tesseract-OCR\tesseract.exe`.

## Verification

Run `pytest` from `backend`. Integration tests require the configured MongoDB, Qdrant, and Groq services.
