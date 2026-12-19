"""Customer memory inspection, semantic search, reflect, and deletion endpoints."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.config import settings
from app.db import db_dependency
from app.models import (
    MemoryDeleteResponse,
    MemoryListResponse,
    MemoryReflectRequest,
    MemoryReflectResponse,
    MemorySearchRequest,
    MemorySearchResponse,
)
from app.services.hindsight_service import (
    HindsightService,
    HindsightUnavailableError,
    log_memory_activity,
)

router = APIRouter(prefix="/api/customers/{customer_id}/memories", tags=["memories"])


def _get_customer_or_404(conn: sqlite3.Connection, customer_id: str) -> dict:
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{customer_id}' not found.",
        )
    return dict(row)


@router.get("", response_model=MemoryListResponse)
async def list_customer_memories(
    customer_id: str,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    conn: sqlite3.Connection = Depends(db_dependency),
) -> MemoryListResponse:
    customer = _get_customer_or_404(conn, customer_id)
    bank_id = customer["hindsight_bank_id"]
    hs = HindsightService()
    try:
        res = await hs.list_memories(bank_id=bank_id, limit=limit, offset=offset)
        log_memory_activity(
            conn,
            customer_id=customer_id,
            bank_id=bank_id,
            operation="list",
            status="ok",
            latency_ms=res["latency_ms"],
            item_count=len(res["items"]),
            payload_preview=f"limit={limit}, offset={offset}",
        )
        return MemoryListResponse(
            bank_id=bank_id,
            total=res["total"],
            items=res["items"],
            latency_ms=res["latency_ms"],
        )
    except HindsightUnavailableError as exc:
        log_memory_activity(
            conn,
            customer_id=customer_id,
            bank_id=bank_id,
            operation="list",
            status="error",
            item_count=0,
            error_message=str(exc),
        )
        conn.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Memory service unavailable: {exc}",
        ) from exc
    finally:
        await hs.close()


@router.post("/search", response_model=MemorySearchResponse)
async def search_customer_memories(
    customer_id: str,
    payload: MemorySearchRequest,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> MemorySearchResponse:
    customer = _get_customer_or_404(conn, customer_id)
    bank_id = customer["hindsight_bank_id"]
    hs = HindsightService()
    try:
        res = await hs.recall(
            bank_id=bank_id,
            query=payload.query.strip(),
            budget=payload.budget or settings.hindsight_recall_budget,
            max_tokens=payload.max_tokens,
        )
        log_memory_activity(
            conn,
            customer_id=customer_id,
            bank_id=bank_id,
            operation="recall",
            status="ok",
            latency_ms=res["latency_ms"],
            item_count=len(res["results"]),
            payload_preview=payload.query.strip(),
        )
        return MemorySearchResponse(
            bank_id=bank_id,
            query=payload.query.strip(),
            results=res["results"],
            latency_ms=res["latency_ms"],
        )
    except HindsightUnavailableError as exc:
        log_memory_activity(
            conn,
            customer_id=customer_id,
            bank_id=bank_id,
            operation="recall",
            status="error",
            item_count=0,
            payload_preview=payload.query.strip(),
            error_message=str(exc),
        )
        conn.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Memory service unavailable: {exc}",
        ) from exc
    finally:
        await hs.close()


@router.post("/reflect", response_model=MemoryReflectResponse)
async def reflect_customer_memories(
    customer_id: str,
    payload: MemoryReflectRequest,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> MemoryReflectResponse:
    customer = _get_customer_or_404(conn, customer_id)
    bank_id = customer["hindsight_bank_id"]
    hs = HindsightService()
    try:
        res = await hs.reflect(
            bank_id=bank_id,
            query=payload.query.strip(),
            budget="low",
            max_tokens=600,
        )
        log_memory_activity(
            conn,
            customer_id=customer_id,
            bank_id=bank_id,
            operation="reflect",
            status="ok",
            latency_ms=res["latency_ms"],
            item_count=1 if res["text"] else 0,
            payload_preview=payload.query.strip(),
        )
        return MemoryReflectResponse(
            bank_id=bank_id,
            query=payload.query.strip(),
            text=res["text"],
            abstained=res["abstained"],
            latency_ms=res["latency_ms"],
        )
    except HindsightUnavailableError as exc:
        log_memory_activity(
            conn,
            customer_id=customer_id,
            bank_id=bank_id,
            operation="reflect",
            status="error",
            item_count=0,
            payload_preview=payload.query.strip(),
            error_message=str(exc),
        )
        conn.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Memory service unavailable: {exc}",
        ) from exc
    finally:
        await hs.close()


@router.delete("", response_model=MemoryDeleteResponse)
async def delete_customer_memories(
    customer_id: str,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> MemoryDeleteResponse:
    customer = _get_customer_or_404(conn, customer_id)
    bank_id = customer["hindsight_bank_id"]
    hs = HindsightService()
    try:
        res = await hs.delete_bank(bank_id=bank_id)
        log_memory_activity(
            conn,
            customer_id=customer_id,
            bank_id=bank_id,
            operation="delete",
            status="ok",
            latency_ms=res["latency_ms"],
            item_count=0,
            payload_preview=f"Deleted Hindsight bank '{bank_id}'",
        )
        return MemoryDeleteResponse(
            bank_id=bank_id,
            deleted=res["deleted"],
            latency_ms=res["latency_ms"],
        )
    except HindsightUnavailableError as exc:
        log_memory_activity(
            conn,
            customer_id=customer_id,
            bank_id=bank_id,
            operation="delete",
            status="error",
            item_count=0,
            error_message=str(exc),
        )
        conn.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Memory service unavailable: {exc}",
        ) from exc
    finally:
        await hs.close()
