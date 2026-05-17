# AI Tutor Agent

A local AI tutor that learns from **your own study materials** and answers questions using them.
Powered by a configurable LLM (Ollama or Anthropic) + ChromaDB + sentence-transformers.

## Project structure

```
learn/
├── learning-agent/       # Python backend (CLI + FastAPI API)
│   ├── main.py           # Entry point — run all commands from here
│   ├── app/
│   │   ├── api_server.py # FastAPI for the web UI
│   │   ├── agent.py      # RAG tutor
│   │   ├── ingest.py     # Document loader
│   │   └── db_models.py  # ChromaDB helpers
│   ├── configs/config.yaml
│   ├── data/raw/         # Drop study files here
│   ├── db/tutor_db/      # Chroma vector store (auto-created)
│   └── logs/
└── ai-study-buddy/       # React frontend (Vite)
```

See [learning-agent/README.md](learning-agent/README.md) for CLI details, MCP setup, and configuration.

## Quick start

### Backend (CLI)

```bash
cd learning-agent
pip install -r requirements.txt
copy .env.example .env    # Windows — set ANTHROPIC_API_KEY if using Anthropic
python main.py ingest   # after adding files to data/raw/
python main.py            # interactive chat
```

### Web UI

```bash
# Terminal A — API (from learning-agent/)
cd learning-agent
python main.py serve      # http://127.0.0.1:8010

# Terminal B — frontend (from repo root)
cd ai-study-buddy
npm install
npm run dev               # http://localhost:8080
```

Copy `ai-study-buddy/.env.example` to `ai-study-buddy/.env` if needed. `VITE_API_BASE_URL` must match the API (default `http://127.0.0.1:8010`).

## Configuration

All runtime settings live in **learning-agent/configs/config.yaml** (model provider, chunk size, paths, tutor prompt).

## Requirements

- Python 3.10+
- Node.js 18+ (for the web UI)
- Ollama and/or Anthropic API key (depending on `model.provider` in config)
