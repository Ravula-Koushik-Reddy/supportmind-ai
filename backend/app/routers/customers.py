"""Customer CRUD and per-customer memory activity log endpoints."""

import re
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db import db_dependency, utc_now_iso
from app.models import (
    CustomerCreate,
    CustomerDetailOut,
    CustomerOut,
    MemoryActivityOut,
    TicketOut,
)

router = APIRouter(prefix="/api/customers", tags=["customers"])


def _slugify_customer_id(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return f"cust_{cleaned[:24] or 'user'}"


def _next_unique_customer_id(conn: sqlite3.Connection, base_id: str) -> str:
    candidate = base_id
    counter = 2
    while conn.execute(
        "SELECT 1 FROM customers WHERE id = ?", (candidate,)
    ).fetchone():
        candidate = f"{base_id}_{counter}"
        counter += 1
    return candidate


@router.get("", response_model=list[CustomerOut])
def list_customers(conn: sqlite3.Connection = Depends(db_dependency)) -> list[CustomerOut]:
    rows = conn.execute(
        """
        SELECT
            c.*,
            COUNT(t.id) AS ticket_count,
            COALESCE(MAX(t.interaction_number), 0) AS interaction_count
        FROM customers c
        LEFT JOIN tickets t ON t.customer_id = c.id
        GROUP BY c.id
        ORDER BY interaction_count DESC, c.created_at ASC
        """
    ).fetchall()
    return [CustomerOut(**dict(row)) for row in rows]


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> CustomerOut:
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid email address.",
        )

    existing = conn.execute(
        "SELECT id FROM customers WHERE lower(email) = ?", (email,)
    ).fetchone()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Customer with email '{email}' already exists.",
        )

    customer_id = _next_unique_customer_id(conn, _slugify_customer_id(payload.name))
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO customers (id, name, company, email, plan_tier, hindsight_bank_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            customer_id,
            payload.name.strip(),
            payload.company.strip(),
            email,
            payload.plan_tier,
            customer_id,
            now,
        ),
    )
    return CustomerOut(
        id=customer_id,
        name=payload.name.strip(),
        company=payload.company.strip(),
        email=email,
        plan_tier=payload.plan_tier,
        hindsight_bank_id=customer_id,
        created_at=now,
        ticket_count=0,
        interaction_count=0,
    )


@router.get("/{customer_id}", response_model=CustomerDetailOut)
def get_customer(
    customer_id: str,
    conn: sqlite3.Connection = Depends(db_dependency),
) -> CustomerDetailOut:
    row = conn.execute(
        """
        SELECT
            c.*,
            COUNT(t.id) AS ticket_count,
            COALESCE(MAX(t.interaction_number), 0) AS interaction_count
        FROM customers c
        LEFT JOIN tickets t ON t.customer_id = c.id
        WHERE c.id = ?
        GROUP BY c.id
        """,
        (customer_id,),
    ).fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{customer_id}' not found.",
        )

    ticket_rows = conn.execute(
        """
        SELECT * FROM tickets
        WHERE customer_id = ?
        ORDER BY interaction_number DESC, id DESC
        """,
        (customer_id,),
    ).fetchall()

    return CustomerDetailOut(
        **dict(row),
        tickets=[TicketOut(**dict(t)) for t in ticket_rows],
    )


@router.get("/{customer_id}/memory-activity", response_model=list[MemoryActivityOut])
def get_customer_memory_activity(
    customer_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    conn: sqlite3.Connection = Depends(db_dependency),
) -> list[MemoryActivityOut]:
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
        SELECT * FROM memory_activity_logs
        WHERE customer_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (customer_id, limit),
    ).fetchall()
    return [MemoryActivityOut(**dict(row)) for row in rows]
