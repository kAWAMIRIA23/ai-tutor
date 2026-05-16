<<<<<<< HEAD
# 🎓 AI Tutor Agent

A local AI tutor that learns from **your own study materials** and answers questions using them.
Powered by Claude (Anthropic) + ChromaDB + sentence-transformers.

---

## How It Works

```
Your PDFs/notes  →  ingest.py  →  ChromaDB (local)
                                        ↓
You ask a question  →  agent.py retrieves relevant chunks  →  Claude answers
```

This is called **RAG (Retrieval-Augmented Generation)** — the AI uses *your materials*
as context, not just its general training knowledge.

---

## Project Structure

```
learning-agent/
├── app/
│   ├── agent.py        ← Main tutor brain (RAG + Claude)
│   ├── db_models.py    ← ChromaDB setup and helpers
│   └── ingest.py       ← Document loader and embedder
├── configs/
│   └── config.yaml     ← All settings (model, chunk size, paths, etc.)
├── data/
│   ├── raw/            ← ⬅ DROP YOUR STUDY FILES HERE (.pdf, .txt, .md)
│   ├── processed/      ← Auto-generated intermediate files
│   └── models/         ← (Optional) local model files
├── db/                 ← ChromaDB vector store (auto-created)
├── logs/               ← Log files (auto-created)
├── main.py             ← Entry point — run this!
├── .env                ← Your API key (create from .env.example)
├── .env.example        ← Template for .env
└── requirements.txt    ← Python dependencies
```

---

## Quick Start

### 1. Set up your virtual environment
```bash
cd learn
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Mac/Linux
```

### 2. Install dependencies
```bash
cd learning-agent
pip install -r requirements.txt
```

### 3. Add your API key
```bash
copy .env.example .env        # Windows
# cp .env.example .env        # Mac/Linux
```
Then open `.env` and replace `your_anthropic_api_key_here` with your actual key
from [console.anthropic.com](https://console.anthropic.com).

### 4. Add your study materials
Drop any `.pdf`, `.txt`, or `.md` files into `data/raw/`.

### 5. Ingest your materials
```bash
python main.py ingest
```
This runs once (or whenever you add new files). It:
- Reads your documents
- Splits them into chunks
- Creates vector embeddings (downloaded locally on first run ~90MB)
- Saves everything to the local ChromaDB database

### 6. Start the tutor!
```bash
python main.py
```

---

## In-Chat Commands

| Command     | Description                          |
|-------------|--------------------------------------|
| `/ingest`   | Load new files from `data/raw/`      |
| `/reset`    | Clear conversation history           |
| `/stats`    | Show database chunk count            |
| `/sources`  | List all loaded study materials      |
| `/help`     | Show help                            |
| `/quit`     | Exit                                 |

---

## CLI Commands

```bash
python main.py            # Start interactive chat
python main.py ingest     # Just run ingestion
python main.py stats      # Show DB statistics
python main.py reset      # ⚠️ Wipe the entire database
```

---

## Configuration

All settings are in `configs/config.yaml`:

| Setting | Default | Description |
|---|---|---|
| `model.name` | `claude-sonnet-4-20250514` | Claude model to use |
| `embeddings.model` | `all-MiniLM-L6-v2` | Local embedding model |
| `embeddings.chunk_size` | `500` | Words per chunk |
| `embeddings.chunk_overlap` | `50` | Overlapping words between chunks |
| `tutor.system_prompt` | *(see config)* | Tutor personality and instructions |

---

## Supported File Types

| Format | Extension |
|--------|-----------|
| PDF    | `.pdf`    |
| Text   | `.txt`    |
| Markdown | `.md`  |

---

## Tips

- **Larger chunk size** → More context per retrieval, but less precise matching
- **Smaller chunk size** → More precise matching, but may lose context
- **Add more files** anytime — ingest skips already-processed files automatically
- **Check `logs/tutor.log`** if something goes wrong
- The tutor **remembers your conversation** within a session (last 10 turns)

---

## Requirements

- Python 3.10+
- Anthropic API key
- Internet connection (first run only, to download the embedding model)
=======
---
title: AI Tutor
emoji: 👀
colorFrom: green
colorTo: blue
sdk: docker
pinned: false
---

Check out the configuration reference at https://huggingface.co/docs/hub/spaces-config-reference
>>>>>>> origin/main
