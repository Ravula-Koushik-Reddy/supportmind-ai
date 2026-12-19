"""Support ticket and message transcript endpoints."""

import json
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.db import db_dependency, utc_now_iso
from app.models import MessageCreate, MessageOut, TicketCreate, TicketOut, TicketUpdate

router = APIRouter(tags=["tickets"])


def _safe_json_list(raw: str | None) -> list[dict[str, Any]]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []


def _row_to_message(row: sqlite3.Row) -> MessageOut:
    return MessageOut(
        id=row["id"],
        ticket_id=row["ticket_id"],
        role=row["role"],
        content=row["content"],
        memory_mode=row["memory_mode"],
        model_used=row["model_used"],
        recalled=_safe_json_list(row["recalled_json"]),
        retained_flag=bool(row["retained_flag"]),
        redacted_flag=bool(row["redacted_flag"]),
        tool_calls=_safe_json_list(row["tool_calls_json"]),
        created_at=row["created_at"],
    )


@router.get("/api/customers/{customer_id}/tickets", response_model=list[TicketOut])
def list_customer_tickets(
    customer_id: str,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> list[TicketOut]:
    exists = conn.execute(
        "SELECT 1 FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()
    if not exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{customer_id}' not found.",
        )

    rows = conn.execute(
        """
        SELECT * FROM tickets
        WHERE customer_id = ?
        ORDER BY interaction_number DESC, id DESC
        """,
        (customer_id,),
    ).fetchall()
    return [TicketOut(**dict(row)) for row in rows]


@router.post(
    "/api/customers/{customer_id}/tickets",
    response_model=TicketOut,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    customer_id: str,
    payload: TicketCreate,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> TicketOut:
    exists = conn.execute(
        "SELECT 1 FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()
    if not exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{customer_id}' not found.",
        )

    max_row = conn.execute(
        "SELECT COALESCE(MAX(interaction_number), 0) AS max_num FROM tickets WHERE customer_id = ?",
        (customer_id,),
    ).fetchone()
    next_interaction = int(max_row["max_num"]) + 1
    now = utc_now_iso()

    cur = conn.execute(
        """
        INSERT INTO tickets (customer_id, interaction_number, subject, category, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, 'open', ?, ?)
        """,
        (
            customer_id,
            next_interaction,
            payload.subject.strip(),
            payload.category.strip().lower(),
            now,
            now,
        ),
    )
    row = conn.execute("SELECT * FROM tickets WHERE id = ?", (cur.lastrowid,)).fetchone()
    return TicketOut(**dict(row))


@router.get("/api/tickets/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: int,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> TicketOut:
    row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found.",
        )
    return TicketOut(**dict(row))


@router.patch("/api/tickets/{ticket_id}", response_model=TicketOut)
def update_ticket_status(
    ticket_id: int,
    payload: TicketUpdate,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> TicketOut:
    row = conn.execute("SELECT id FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found.",
        )

    now = utc_now_iso()
    conn.execute(
        "UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?",
        (payload.status, now, ticket_id),
    )
    updated = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return TicketOut(**dict(updated))


@router.get("/api/tickets/{ticket_id}/messages", response_model=list[MessageOut])
def list_ticket_messages(
    ticket_id: int,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> list[MessageOut]:
    exists = conn.execute("SELECT 1 FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if not exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found.",
        )

    rows = conn.execute(
        """
        SELECT * FROM messages
        WHERE ticket_id = ?
        ORDER BY id ASC
        """,
        (ticket_id,),
    ).fetchall()
    return [_row_to_message(row) for row in rows]


@router.post(
    "/api/tickets/{ticket_id}/messages",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
)
def add_ticket_message(
    ticket_id: int,
    payload: MessageCreate,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> MessageOut:
    exists = conn.execute("SELECT 1 FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if not exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found.",
        )

    content = payload.content.strip()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message content cannot be blank.",
        )

    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO messages (ticket_id, role, content, memory_mode, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (ticket_id, payload.role, content, payload.memory_mode, now),
    )
    conn.execute("UPDATE tickets SET updated_at = ? WHERE id = ?", (now, ticket_id))
    row = conn.execute("SELECT * FROM messages WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _row_to_message(row)
