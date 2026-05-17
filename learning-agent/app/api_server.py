"""
FastAPI HTTP API for the ai-study-buddy frontend (Vite).

Run from project root (learning-agent/):
  python main.py serve

Expects VITE_API_BASE_URL to match serve (default http://127.0.0.1:8010).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

_APP_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _APP_DIR.parent
sys.path.insert(0, str(_APP_DIR))
os.chdir(_PROJECT_ROOT)
load_dotenv(_PROJECT_ROOT / ".env")

logger = logging.getLogger("api_server")

from agent import TutorAgent  # noqa: E402
from db_models import load_config  # noqa: E402
from ingest import ingest_documents  # noqa: E402
from llm import complete_tutor_chat  # noqa: E402
from rag import retrieve_context  # noqa: E402

_tutor: TutorAgent | None = None
_session_histories: dict[str, list] = {}


def _get_tutor() -> TutorAgent:
    global _tutor
    if _tutor is None:
        _tutor = TutorAgent()
    return _tutor


def _sync_session(tutor: TutorAgent, session_id: str) -> None:
    hist = _session_histories.get(session_id)
    tutor.history = [dict(m) for m in hist] if hist else []


def _persist_session(tutor: TutorAgent, session_id: str) -> None:
    _session_histories[session_id] = [dict(m) for m in tutor.history]


def _rag_source_rows(tutor: TutorAgent, question: str) -> list[dict]:
    if tutor.collection.count() == 0:
        return []
    items = retrieve_context(question, tutor.collection, tutor.embed_model, n_results=5)
    return [
        {
            "file": str(i.get("source") or "source"),
            "text": str(i.get("text") or "")[:1200],
            "score": float(i.get("relevance_score", 0.0)),
        }
        for i in items
    ]


def _chat_blocking(message: str, session_id: str) -> tuple[str, str, list[dict]]:
    tutor = _get_tutor()
    _sync_session(tutor, session_id)
    answer, _names = tutor.ask(message)
    rows = _rag_source_rows(tutor, message)
    _persist_session(tutor, session_id)
    return answer, session_id, rows


def _explain_blocking(concept: str, level: str, session_id: str) -> tuple[str, str, list[dict]]:
    tutor = _get_tutor()
    _sync_session(tutor, session_id)
    prompt = (
        f"At {level} difficulty, explain the following concept clearly and helpfully "
        f"(use the student's materials when relevant):\n\n{concept}"
    )
    answer, _names = tutor.ask(prompt)
    rows = _rag_source_rows(tutor, prompt)
    _persist_session(tutor, session_id)
    return answer, session_id, rows


def _quiz_blocking(topic: str, difficulty: str) -> list[dict]:
    cfg = load_config()
    user = (
        f'Generate exactly 3 multiple-choice quiz questions about: "{topic}".\n'
        f"Difficulty label: {difficulty}.\n"
        "Return ONLY valid JSON (no markdown fences) with this shape exactly:\n"
        '{"questions":[{"question":"...","choices":["A","B","C","D"],"answer":"exact text of correct choice",'
        '"explanation":"one sentence why"}]}\n'
    )
    raw = complete_tutor_chat(
        cfg,
        system="You output only compact JSON. No markdown, no commentary before or after the JSON.",
        messages=[{"role": "user", "content": user}],
    )
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)
    try:
        data = json.loads(raw)
        return list(data.get("questions") or [])
    except json.JSONDecodeError:
        logger.warning("Quiz JSON parse failed; returning empty list")
        return []


app = FastAPI(title="Learning Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+|http://192\.168\.\d{1,3}\.\d{1,3}:\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatIn(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None
    difficulty: str | None = None
    stream: bool = True


class ExplainIn(BaseModel):
    concept: str = Field(..., min_length=1)
    level: str = "intermediate"
    session_id: str | None = None


class QuizIn(BaseModel):
    topic: str = Field(..., min_length=1)
    difficulty: str = "intermediate"


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat")
async def chat(body: ChatIn):
    sid = body.session_id or str(uuid.uuid4())

    if not body.stream:
        try:

            def work():
                return _chat_blocking(body.message, sid)

            answer, out_sid, rows = await run_in_threadpool(work)
        except Exception as e:
            logger.exception("chat failed")
            raise HTTPException(status_code=500, detail=str(e)) from e
        return {"reply": answer, "session_id": out_sid, "sources": rows}

    async def event_stream():
        try:

            def work():
                return _chat_blocking(body.message, sid)

            answer, out_sid, rows = await run_in_threadpool(work)
        except Exception as e:
            err = json.dumps({"event": "error", "text": str(e)})
            yield f"data: {err}\n\n"
            yield "data: [DONE]\n\n"
            return

        meta = json.dumps({"event": "meta", "session_id": out_sid, "sources": rows})
        yield f"data: {meta}\n\n"
        step = 72
        for i in range(0, len(answer), step):
            chunk = answer[i : i + step]
            yield f"data: {json.dumps({'event': 'delta', 'text': chunk})}\n\n"
            await asyncio.sleep(0)
        yield f"data: {json.dumps({'event': 'end', 'session_id': out_sid})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/explain")
async def explain(body: ExplainIn):
    sid = body.session_id or str(uuid.uuid4())
    try:

        def work():
            return _explain_blocking(body.concept, body.level, sid)

        answer, out_sid, rows = await run_in_threadpool(work)
    except Exception as e:
        logger.exception("explain failed")
        raise HTTPException(status_code=500, detail=str(e)) from e
    return {"reply": answer, "session_id": out_sid, "sources": rows}


@app.post("/quiz")
async def quiz(body: QuizIn):
    try:

        def work():
            return _quiz_blocking(body.topic, body.difficulty)

        questions = await run_in_threadpool(work)
    except Exception as e:
        logger.exception("quiz failed")
        raise HTTPException(status_code=500, detail=str(e)) from e
    out = []
    for q in questions:
        if not isinstance(q, dict):
            continue
        choices = q.get("choices") or q.get("options") or []
        out.append(
            {
                "question": str(q.get("question") or ""),
                "choices": [str(c) for c in choices],
                "answer": str(q.get("answer") or ""),
                "explanation": str(q.get("explanation") or ""),
            }
        )
    return {"questions": out}


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    cfg = load_config()
    raw_dir = Path(cfg["data"]["raw_path"]).resolve()
    raw_dir.mkdir(parents=True, exist_ok=True)

    name = Path(file.filename or "upload").name
    suffix = Path(name).suffix.lower()
    allowed = set(cfg.get("data", {}).get("supported_formats") or [".pdf", ".txt", ".md"])
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported type {suffix}; allowed: {sorted(allowed)}")

    dest = raw_dir / name
    try:
        data = await file.read()
        dest.write_bytes(data)
    except OSError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

    try:

        def work():
            tutor = _get_tutor()
            return ingest_documents(embed_model=tutor.embed_model)

        added = await run_in_threadpool(work)
    except Exception as e:
        logger.exception("ingest failed")
        raise HTTPException(status_code=500, detail=str(e)) from e

    return {"added": int(added or 0), "source": name, "message": "ok"}
