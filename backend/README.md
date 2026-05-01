# Local AI Tutor Backend

100% local stack: **FastAPI** + **Ollama** (chat + embeddings) + **FAISS** RAG + MCP-style **tool registry** (no cloud APIs).

## Models (Ollama)

```bash
ollama pull llama3
ollama pull nomic-embed-text
# optional: mistral, phi3
```

## Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
copy .env.example .env
```

## Run

```bash
cd backend
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health + Ollama reachability |
| POST | `/chat` | Tutor chat; `stream: true` for SSE |
| POST | `/ingest` | Multipart file → chunk → embed → FAISS |
| POST | `/quiz` | JSON quiz on a topic |
| POST | `/explain` | Structured explanation + RAG |

### Example: ingest

```bash
curl -X POST "http://127.0.0.1:8000/ingest" -F "file=@notes.txt"
```

### Example: chat (non-stream)

```bash
curl -X POST "http://127.0.0.1:8000/chat" -H "Content-Type: application/json" ^
  -d "{\"message\": \"What is recursion?\", \"stream\": false}"
```

### Example: chat (SSE stream)

```bash
curl -N -X POST "http://127.0.0.1:8000/chat" -H "Content-Type: application/json" ^
  -d "{\"message\": \"Explain loops\", \"stream\": true}"
```

## Layout

- `llm/ollama_client.py` — HTTPX async chat, stream, embeddings
- `rag/` — ingestion, embeddings, FAISS store, retriever
- `mcp/tools.py` — strict JSON tools + registry
- `agent/` — memory + tutor orchestration
- `api/main.py` — FastAPI routes
