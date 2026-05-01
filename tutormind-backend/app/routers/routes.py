"""HTTP route handlers."""

from fastapi import APIRouter, HTTPException, status

from app.agents.orchestrator import run_turn
from app.memory.session import get_session_store
from app.schemas.models import ChatRequest, ChatResponse, Intent

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest) -> ChatResponse:
    store = get_session_store()
    if body.session_id:
        session = store.get(body.session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Unknown or expired session_id",
            )
    else:
        session = store.create()

    store.append_message(session.session_id, "user", body.message)
    try:
        reply, intent, sources = run_turn(body.message)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    store.append_message(session.session_id, "assistant", reply)
    return ChatResponse(
        reply=reply,
        session_id=session.session_id,
        intent=intent,
        sources=sources,
    )


@router.post("/chat/rag", response_model=ChatResponse)
def chat_rag(body: ChatRequest) -> ChatResponse:
    """Force RAG path (skips intent router)."""
    from app.agents import rag_agent

    store = get_session_store()
    if body.session_id:
        session = store.get(body.session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Unknown or expired session_id",
            )
    else:
        session = store.create()

    store.append_message(session.session_id, "user", body.message)
    reply, sources = rag_agent.answer_with_context(body.message)
    store.append_message(session.session_id, "assistant", reply)
    return ChatResponse(
        reply=reply,
        session_id=session.session_id,
        intent=Intent.rag,
        sources=sources,
    )
