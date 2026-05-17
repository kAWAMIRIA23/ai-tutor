# AI Tutor Agent

A local AI tutor that learns from **your own study materials** and answers questions using them.
Powered by a configurable LLM (Ollama or Anthropic) + ChromaDB + sentence-transformers.

Run all CLI commands from **this directory** (`learning-agent/`).

## How it works

```
Your PDFs/notes  ->  ingest.py  ->  ChromaDB (local)
                                        |
Your question  ->  agent.py (retrieval)  ->  LLM answers
```

## Project structure

- [app/agent.py](app/agent.py) - RAG tutor (Chroma + LLM)
- [app/ingest.py](app/ingest.py) - Load `data/raw/`, chunk, embed, store
- [app/db_models.py](app/db_models.py) - ChromaDB helpers and config loading
- [configs/config.yaml](configs/config.yaml) - Model, paths, chunking, `tutor.system_prompt`
- [main.py](main.py) - Entry point

### Canonical layout (target)

`[planned]` items are on the roadmap below; `db/` and `logs/` are also created at runtime from config.

```
learning-agent/
+-- main.py
+-- README.md
+-- requirements.txt
+-- .env                    # local only (gitignored)
+-- .env.example            # template - copy to .env
+-- configs/
|   +-- config.yaml
+-- app/
|   +-- __init__.py
|   +-- agent.py
|   +-- db_models.py
|   +-- ingest.py
|   +-- mcp_server.py       # MCP stdio server (Cursor)
+-- data/
|   +-- raw/                # ingest input; processed/ is created on first ingest (config)
+-- db/                     # Chroma (see config database.path)
+-- logs/                   # tutor.log
```

**Data flow:** `data/raw/` is ingest input (files hashed, unchanged files skipped). `db/` holds the vector index (`python main.py reset` wipes it). Paths come from `configs/config.yaml`.

## Quick start

1. Create a venv, then `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY`
3. Add `.pdf`, `.txt`, or `.md` files under `data/raw/`
4. `python main.py ingest`
5. `python main.py`

## Web UI (ai-study-buddy)

The frontend lives at the repo root: `../ai-study-buddy/` (sibling of this folder).

1. Terminal A (this directory): `python main.py serve` — FastAPI on **http://127.0.0.1:8010** (override with env `PORT`).
2. Terminal B (repo root): `cd ai-study-buddy` then `npm install` and `npm run dev` — Vite on http://localhost:8080
3. Copy `ai-study-buddy/.env.example` to `ai-study-buddy/.env` if needed; `VITE_API_BASE_URL` must match the API (default `http://127.0.0.1:8010`)

The UI calls `/health`, `/chat` (SSE or JSON), `/explain`, `/quiz`, and `/ingest` on that API.

## CLI

```bash
python main.py            # Interactive chat
python main.py ingest     # Ingest new files
python main.py stats      # DB statistics
python main.py reset      # Wipe vector DB (confirm with "yes")
python main.py mcp        # MCP stdio server for Cursor / other MCP clients
python main.py serve      # FastAPI for the React frontend (ai-study-buddy)
```

Manual equivalent: `python app/mcp_server.py` from this directory (same behavior after `os.chdir` to project root).

**In chat:** `/ingest`, `/reset`, `/stats`, `/sources`, `/help`, `/quit`

## Personal study rhythm

1. **Curate sources**  - Keep active material in `data/raw/`; one course or unit at a time often works best.
2. **Configure**  - Tune `embeddings.chunk_size`, `chunk_overlap`, and `tutor.system_prompt` in `configs/config.yaml`.
3. **Ingest**  - After adding or changing files, run `python main.py ingest` or `/ingest` in chat.
4. **Study**  - Ask layered questions; use `/reset` when changing topic so conversation history does not dilute retrieval.
5. **Verify**  - Use the **Based on:** line to confirm which files grounded the answer.
6. **Iterate**  - Add short notes to `data/raw/` and re-ingest if retrieval quality is poor.

---

## Project plan (RAG + MCP)

**Overview:** This repo is a **RAG tutor** (ingest -> ChromaDB -> LLM). The plan adds an **MCP server** (stdio) so tools like Cursor can call `tutor_ask`, ingest, and stats. Optional later: the tutor as an **MCP client** (tool use against other servers). A separate financial-analysis idea lives in another project, not here.

### Roadmap

**Done**

- [x] `configs/config.yaml` in place for ingest and `TutorAgent`
- [x] Project-root `main.py` as the CLI entry point (including `python main.py mcp`)
- [x] Personal study rhythm and basic docs
- [x] **canonical-repo-layout**  - `.gitignore`, `app/__init__.py`, `data/raw/`, `.env.example`
- [x] **rag-verify**  - Docs aligned with code; optional tuning remains in `configs/config.yaml`
- [x] **mcp-deps-entrypoint**  - `mcp` in `requirements.txt`; [app/mcp_server.py](app/mcp_server.py)
- [x] **mcp-tools**  - `tutor_ask`, `tutor_ingest`, `tutor_stats`, `tutor_reset_history`
- [x] **mcp-cursor-docs**  - [Cursor MCP](#cursor-mcp) above

**Optional / later**

- [ ] **mcp-client-phase2**  - Anthropic tool use + MCP client inside `TutorAgent` after the server MVP

### Cursor MCP

The server uses **stdio** only (local). Use the same Python interpreter that has `pip install -r requirements.txt` (venv recommended).

1. **Env:** the server loads `.env` from the project root. Use `ANTHROPIC_API_KEY` only if `configs/config.yaml` has `model.provider: anthropic`. For Ollama, ensure the Ollama app is running and optional `OLLAMA_HOST` matches `model.base_url`.

2. **Cursor:** open MCP settings and add a server, or edit your MCP config JSON. Example (replace paths and, if needed, `python` with your venv executable):

```json
{
  "mcpServers": {
    "learning-agent-tutor": {
      "command": "python",
      "args": ["main.py", "mcp"],
      "cwd": "C:\\Users\\YOU\\Desktop\\AI Eng\\learn\\learning-agent",
      "env": {}
    }
  }
}
```

If Cursor does not inherit your shell env, set `"env"` for keys your stack needs (never commit secrets).

3. **Tools exposed**

- `tutor_info`  - Server version, tool list, and non-secret paths/settings from `configs/config.yaml`
- `tutor_ask`  - JSON `answer`, `sources` (or `error`)
- `tutor_ingest`  - JSON `ok`, `new_chunks` (or `error`)
- `tutor_stats`  - JSON chunk counts, collection, `unique_sources`, optional `conversation_turns`
- `tutor_sources`  - JSON `{ "sources": [...] }` filenames in Chroma
- `tutor_reset_history`  - Clear in-memory chat only (does not wipe Chroma)

Under MCP, tutor/ingest logs go to `logs/tutor.log` only (stdio stays clean for the MCP stream).

**Security:** Do not expose this process on a network. Do not commit `.env`.

### Pipeline (today)

```mermaid
flowchart LR
  subgraph ingestFlow [Ingestion]
    Raw[data/raw]
    Ingest[ingest.py]
    Embed[embeddings]
    Chroma[(ChromaDB)]
    Raw --> Ingest --> Embed --> Chroma
  end
  subgraph chatFlow [Chat]
    Q[question]
    Agent[agent.py TutorAgent]
    Llm[LLM API]
    Q --> Agent
    Chroma --> Agent
    Agent --> Llm
  end
```

- [app/ingest.py](app/ingest.py)  - Loads supported files under `data/raw/`, chunks, embeds (sentence-transformers from config), upserts Chroma with metadata (`source`, `file_hash`, chunk index); skips unchanged files by hash.
- [app/db_models.py](app/db_models.py)  - Loads `configs/config.yaml`, persistent Chroma client and collection.
- [app/agent.py](app/agent.py)  - Retrieves context, builds RAG prompt, calls the LLM, trims recent history (~10 turns).

### RAG maintenance (no MCP required)

- Tune chunk size / overlap and `tutor.system_prompt` in [configs/config.yaml](configs/config.yaml).
- Keep `ANTHROPIC_API_KEY` in `.env` only.

### MCP (stdio server)

Implemented in [app/mcp_server.py](app/mcp_server.py): FastMCP (`transport=stdio`) with tools backed by `TutorAgent`, `ingest_documents`, and `db_models`. One shared `TutorAgent` per server process (lazy init on first `tutor_ask` or any call that needs it). Server `instructions` summarize tool usage for MCP clients.

**Phase 2 (optional):** tutor calls **external** MCP servers via Anthropic tool use - not implemented yet.

**SDK:** [`mcp` Python package](https://github.com/modelcontextprotocol/python-sdk).

**Security:** Prefer stdio only on your machine; do not expose Chroma or API keys on a network. Never commit `.env`.

### Future ideas (not scheduled)

Structured multi-week study plans, spaced repetition, and progress tracking would sit on top of the same RAG stack (e.g. extra metadata or a small SQLite layer).

---

## Configuration

See [configs/config.yaml](configs/config.yaml) for model name, chunk settings, and the tutor system prompt.

## Requirements

- Python 3.10+
- Anthropic API key
- Internet on first run (embedding model download)

If this folder lives inside a parent repo that also has docs, you may find additional notes in `../README.md`.
