# RAG Document Chat

Upload PDFs and ask natural-language questions. The backend retrieves the
most relevant chunks of your documents using vector similarity search,
then feeds them to Google Gemini to generate a grounded answer with
citations back to the source text.

**Stack:** FastAPI · LangChain · Google Gemini (free tier) · PostgreSQL + pgvector

## How it works

```
Upload PDF -> extract text -> split into chunks -> embed each chunk (Gemini)
           -> store vectors in Postgres (pgvector)

Ask question -> embed the question -> similarity search in Postgres
             -> pull top-k relevant chunks -> stuff into prompt
             -> Gemini generates answer -> return answer + source chunks
```

## Project structure

```
rag-document-chat/
├── app/
│   ├── main.py                 # FastAPI app entrypoint
│   ├── config.py                # env vars / settings
│   ├── database.py              # SQLAlchemy engine + session
│   ├── models.py                 # Document metadata table
│   ├── schemas.py                # Pydantic request/response models
│   ├── services/
│   │   ├── document_processor.py # PDF loading + chunking
│   │   ├── embeddings.py          # Gemini embeddings wrapper
│   │   ├── vector_store.py        # pgvector connection
│   │   └── rag_chain.py           # retrieval + prompt + LLM chain (core logic)
│   └── routers/
│       ├── documents.py           # POST /documents/upload, GET /documents/
│       └── chat.py                # POST /chat/ask
├── uploads/                       # uploaded PDFs land here
├── requirements.txt
├── .env.example
└── .env                           # your actual secrets (not committed)
```

## Setup

### 1. Get a free Gemini API key
Go to https://aistudio.google.com/apikey → sign in → "Create API Key" → copy it.

### 2. Create the virtual environment
```bash
cd rag-document-chat
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set up PostgreSQL + pgvector
Create the database:
```bash
psql -U postgres -c "CREATE DATABASE ragdb;"
```
Enable the pgvector extension inside it:
```bash
psql -U postgres -d ragdb -c "CREATE EXTENSION IF NOT EXISTS vector;"
```
> If `CREATE EXTENSION vector` fails with "extension not found", pgvector isn't
> installed on your Postgres server yet — install it first (e.g.
> `sudo apt install postgresql-16-pgvector` on Ubuntu, or via
> [pgvector's install docs](https://github.com/pgvector/pgvector#installation)).

### 4. Configure your `.env`
Open `.env` and replace the placeholder:
```
GOOGLE_API_KEY=your_actual_key_here
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/ragdb
```

### 5. Run the server
```bash
uvicorn app.main:app --reload
```
Server starts at `http://127.0.0.1:8000`. The `documents` table is created
automatically on startup; the pgvector tables are created automatically the
first time you upload a document.

## Using it

Open **http://127.0.0.1:8000/docs** — FastAPI's interactive Swagger UI.

1. **Upload a PDF** — `POST /documents/upload`, attach a PDF file.
2. **Ask a question** — `POST /chat/ask` with body:
   ```json
   { "question": "What is this document about?" }
   ```
   You'll get back an answer plus the source chunks that were used.

Or via curl:
```bash
curl -X POST "http://127.0.0.1:8000/documents/upload" \
  -F "file=@/path/to/your/file.pdf"

curl -X POST "http://127.0.0.1:8000/chat/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Summarize the key points"}'
```

## Talking points for interviews

- **Chunking strategy**: 1000 chars with 200 overlap — explain the tradeoff
  (too small loses context, too large dilutes retrieval relevance).
- **Why pgvector over a dedicated vector DB**: keeps document metadata and
  vectors in one database, one source of truth, no extra infra to run.
- **Grounding / hallucination control**: the prompt explicitly tells the
  model to say "I don't know" when the answer isn't in the retrieved
  context — this is a key RAG design decision worth explaining.
- **Citations**: returning source chunks lets a user verify the answer,
  which is what separates a "toy chatbot" from a trustworthy tool.

## Possible extensions (good "what would you improve" answers)
- Support .docx/.txt uploads, not just PDF
- Streaming responses (SSE/WebSocket) instead of waiting for the full answer
- Re-ranking retrieved chunks with a cross-encoder before sending to the LLM
- Per-user document isolation + auth
- Swap `chain_type="stuff"` for `map_reduce` to handle very large documents
