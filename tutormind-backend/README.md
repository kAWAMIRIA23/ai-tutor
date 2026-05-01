# TutorMind Backend

FastAPI service: intent routing → **RAG** (ChromaDB + sentence-transformers + Ollama), **general** chat (Ollama), or **MCP** stub.

## Layout

```
tutormind-backend/
├── app/
│   ├── main.py                  # FastAPI app + lifespan
│   ├── config.py                # Settings (env-driven)
│   ├── agents/
│   │   ├── orchestrator.py      # Multi-agent router
│   │   ├── intent_classifier.py # Query intent detection
│   │   ├── ollama_agent.py      # Ollama LLM client
│   │   ├── rag_agent.py         # ChromaDB RAG pipeline
│   │   └── mcp_agent.py         # MCP tools (stub)
│   ├── memory/
│   │   └── session.py           # Session store (in-memory + TTL)
│   ├── schemas/
│   │   └── models.py            # Pydantic models
│   └── routers/
│       └── routes.py            # Route handlers
├── data/chroma/                 # Chroma persistence (gitignored contents)
├── requirements.txt
├── .env.example
└── README.md
```

## Quick start

1. Create a venv and install deps:

   ```bash
   cd tutormind-backend
   pip install -r requirements.txt
   ```

2. Copy `.env.example` → `.env`. Ensure [Ollama](https://ollama.com/) is running and the model is pulled (`ollama pull llama3`).

3. **Populate Chroma:** this backend does not include an ingest CLI. Point `CHROMA_PATH` / `CHROMA_COLLECTION` at an existing store, or add a small ingest script that writes to the same path/collection as `learning-agent` if you want shared data.

4. Run:

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## API

- `GET /api/health` — liveness
- `POST /api/chat` — body: `{ "message": "...", "session_id": null }` — returns `reply`, `session_id`, `intent`, `sources`
- `POST /api/chat/rag` — force RAG path

## Notes

- **Intent classifier** is keyword-based; swap for an LLM or fine-tuned model in `intent_classifier.py`.
- **mcp_agent** is a placeholder; set `MCP_ENABLED=true` only after you implement a real MCP client.
