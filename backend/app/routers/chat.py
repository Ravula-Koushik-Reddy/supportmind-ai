"""Memory-aware chat and ticket resolution endpoints."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from app.db import db_dependency, utc_now_iso
from app.models import ChatRequest, ChatResponse, ResolveTicketRequest, ResolveTicketResponse
from app.services.agent_service import run_chat_turn
from app.services.hindsight_service import (
    HindsightService,
    HindsightUnavailableError,
    log_memory_activity,
)
from app.services.pii_redactor import redact_sensitive_text

router = APIRouter(tags=["chat"])


@router.post("/api/tickets/{ticket_id}/chat", response_model=ChatResponse)
async def chat_on_ticket(
    ticket_id: int,
    payload: ChatRequest,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> ChatResponse:
    if not payload.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be blank.",
        )

    try:
        result = await run_chat_turn(
            conn,
            ticket_id=ticket_id,
            user_message=payload.message,
            memory_mode=payload.memory_mode,
            outcome_hint=payload.outcome_hint,
            retain_turn=payload.retain_turn,
        )
        return ChatResponse(**result)

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except HindsightUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Memory service unavailable: {exc}",
        ) from exc




@router.post("/api/tickets/{ticket_id}/resolve", response_model=ResolveTicketResponse)
async def resolve_ticket(
    ticket_id: int,
    payload: ResolveTicketRequest,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> ResolveTicketResponse:

    # Validate that ticket status matches the recorded outcome.
    valid_statuses = {
        "worked": "resolved",
        "failed": "open",
        "escalated": "escalated",
    }

    expected_status = valid_statuses[payload.outcome]

    if payload.status != expected_status:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Outcome '{payload.outcome}' requires status '{expected_status}'.",
        )

    ticket_row = conn.execute(
        "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
    ).fetchone()

    if not ticket_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found.",
        )

    cust_row = conn.execute(
        "SELECT * FROM customers WHERE id = ?",
        (ticket_row["customer_id"],),
    ).fetchone()

    bank_id = cust_row["hindsight_bank_id"]

    now = utc_now_iso()

    conn.execute(
        "UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?",
        (payload.status, now, ticket_id),
    )

    clean_summary, was_redacted, _ = redact_sensitive_text(
        payload.summary.strip()
    )

    note = (
        f"[Ticket #{ticket_id} | Interaction #{ticket_row['interaction_number']} | "
        f"Outcome: {payload.outcome.upper()}]\n{clean_summary}"
    )

    hs = HindsightService()

    try:
        res = await hs.retain(
            bank_id=bank_id,
            content=note,
            context=f"ticket #{ticket_id} resolution ({payload.outcome})",
            tags=[
                "support",
                "resolution",
                f"outcome:{payload.outcome}",
                f"ticket:{ticket_id}",
            ],
            metadata={
                "ticket_id": str(ticket_id),
                "outcome": payload.outcome,
                "status": payload.status,
            },
        )

        event = log_memory_activity(
            conn,
            customer_id=cust_row["id"],
            ticket_id=ticket_id,
            bank_id=bank_id,
            operation="retain",
            status="ok" if res["success"] else "error",
            latency_ms=res["latency_ms"],
            item_count=res["items_count"],
            payload_preview=note,
        )

        return ResolveTicketResponse(
            ticket_id=ticket_id,
            status=payload.status,
            retained=res["success"],
            redacted=was_redacted,
            activity_event=event,
        )

    except HindsightUnavailableError as exc:
        log_memory_activity(
            conn,
            customer_id=cust_row["id"],
            ticket_id=ticket_id,
            bank_id=bank_id,
            operation="retain",
            status="error",
            item_count=0,
            payload_preview=clean_summary,
            error_message=str(exc),
        )

        conn.commit()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Ticket updated locally, but Hindsight retain failed: {exc}",
        ) from exc

    finally:
        await hs.close()
