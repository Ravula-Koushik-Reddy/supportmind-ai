"""FastAPI application entry point for SupportMind AI."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import get_db_connection, init_db
from app.models import HealthResponse
from app.routers import chat, customers, memories, tickets


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="SupportMind AI API",
    description="Persistent-memory customer support backend powered by Hindsight and Groq.",
    version="0.5.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(customers.router)
app.include_router(tickets.router)
app.include_router(chat.router)
app.include_router(memories.router)


@app.get("/api/health", response_model=HealthResponse, tags=["health"])
def health_check() -> HealthResponse:
    db_ok = False
    try:
        with get_db_connection() as conn:
            conn.execute("SELECT 1").fetchone()
        db_ok = True
    except Exception:
        db_ok = False

    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database_ok=db_ok,
        hindsight_configured=settings.hindsight_configured,
        hindsight_base_url=settings.hindsight_base_url,
        groq_configured=settings.groq_configured,
        primary_model=settings.groq_primary_model,
        fallback_model=settings.groq_fallback_model,
        shared_playbook_enabled=settings.enable_shared_playbook,
    )
