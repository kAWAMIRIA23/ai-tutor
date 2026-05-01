"""FastAPI application: chat (stream), ingest, quiz, explain."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from agent.memory import MemoryManager
from agent.tutor_agent import TutorAgent
from llm.ollama_client import OllamaClient
from mcp.tools import GenerateQuizInput
from rag.embeddings import embed_chunks
from rag.ingestion import ingest_bytes
from rag.vector_store import FaissVectorStore
from utils.config import get_settings


class ChatBody(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None
    stream: bool = Field(default=True)
    difficulty: str | None = Field(
        default=None,
        description="beginner | intermediate | advanced",
    )


class QuizBody(BaseModel):
    topic: str = Field(..., min_length=1)
    difficulty: str = Field(default="intermediate")


class ExplainBody(BaseModel):
    concept: str = Field(..., min_length=1)
    level: str = Field(default="beginner")
    session_id: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.faiss_dir.mkdir(parents=True, exist_ok=True)
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)

    app.state.ollama = OllamaClient(settings)
    app.state.store = FaissVectorStore(settings)
    app.state.store.load()
    app.state.memory = MemoryManager(settings)
    app.state.tutor = TutorAgent(app.state.ollama, app.state.store, app.state.memory)
    yield


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_tutor() -> TutorAgent:
    return app.state.tutor


def get_store() -> FaissVectorStore:
    return app.state.store


def get_ollama() -> OllamaClient:
    return app.state.ollama


def get_memory() -> MemoryManager:
    return app.state.memory


TutorDep = Annotated[TutorAgent, Depends(get_tutor)]
StoreDep = Annotated[FaissVectorStore, Depends(get_store)]
OllamaDep = Annotated[OllamaClient, Depends(get_ollama)]
MemoryDep = Annotated[MemoryManager, Depends(get_memory)]


@app.get("/")
async def root():
    """Avoid a bare 404 when opening the server URL in a browser."""
    return {
        "service": get_settings().app_name,
        "docs": "/docs",
        "health": "/health",
        "endpoints": ["POST /chat", "POST /ingest", "POST /quiz", "POST /explain"],
    }


@app.get("/health")
async def health(ollama: OllamaDep):
    ok = await ollama.ping()
    return {"status": "ok" if ok else "degraded", "ollama": ok}


@app.post("/chat")
async def chat(body: ChatBody, tutor: TutorDep):
    if not body.stream:
        reply, sid, meta = await tutor.chat(
            body.message,
            session_id=body.session_id,
            difficulty=body.difficulty,
        )
        return JSONResponse({"reply": reply, "session_id": sid, **meta})

    async def gen():
        async for event in tutor.stream_chat(
            body.message,
            session_id=body.session_id,
            difficulty=body.difficulty,
        ):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.post("/ingest")
async def ingest(
    store: StoreDep,
    ollama: OllamaDep,
    file: UploadFile = File(...),
    topic: Annotated[str | None, Form()] = None,
    difficulty: Annotated[str | None, Form()] = None,
):
    data = await file.read()
    try:
        chunks = ingest_bytes(file.filename or "upload.txt", data, topic=topic, difficulty=difficulty)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if not chunks:
        return {"added": 0, "message": "No text extracted"}
    vectors = await embed_chunks(ollama, chunks)
    payloads = [
        {
            "text": c.text,
            "file": c.source,
            "source": c.source,
            "chunk_index": c.chunk_index,
            "topic": c.topic,
            "difficulty": c.difficulty,
        }
        for c in chunks
    ]
    store.load()
    store.add(vectors, payloads)
    store.save()
    return {"added": len(chunks), "source": chunks[0].source}


@app.post("/quiz")
async def quiz(body: QuizBody, tutor: TutorDep, memory: MemoryDep):
    quiz_in = GenerateQuizInput(topic=body.topic, difficulty=body.difficulty)
    out = await tutor.tools.call(
        "generate_quiz",
        quiz_in.model_dump(),
    )
    d = out.model_dump()
    memory.record_quiz(body.topic, d.get("difficulty", body.difficulty), len(d.get("questions") or []))
    return d


@app.post("/explain")
async def explain(body: ExplainBody, tutor: TutorDep):
    reply, sid, meta = await tutor.explain_mode(
        body.concept,
        level=body.level,
        session_id=body.session_id,
    )
    return {"reply": reply, "session_id": sid, **meta}


@app.get("/tools")
async def list_tools(tutor: TutorDep):
    return tutor.tools.list_tools()
