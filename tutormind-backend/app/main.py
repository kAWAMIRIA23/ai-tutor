"""FastAPI application and lifespan hooks."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.routers.routes import router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Warm critical settings paths (Chroma dir, etc.)
    settings = get_settings()
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
    )
    application.include_router(router, prefix="/api")
    return application


app = create_app()
