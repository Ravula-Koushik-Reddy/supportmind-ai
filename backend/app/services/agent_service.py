
"""Memory-aware support agent loop: recall -> LLM (+tools) -> retain.

Uses ONLY the validated customer's isolated Hindsight bank for cross-session
memory. Never loads messages from other SQLite tickets into the prompt, so
all cross-ticket recall genuinely comes from Hindsight.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from app.config import settings
from app.db import utc_now_iso
from app.services.hindsight_service import (
    HindsightService,
    HindsightUnavailableError,
    log_memory_activity,
)
from app.services.llm_service import GroqLLMService
from app.services.pii_redactor import is_low_signal_message, redact_sensitive_text

_FAILED_FIX_KEYWORDS = (
    "failed",
    "did not resolve",
    "didn't resolve",
    "did not work",
    "didn't work",
    "no effect",
)


def _detect_failed_fix_memories(
    recalled: list[dict[str, Any]],
) -> list[str]:
    flagged: list[str] = []
    for item in recalled:
        text = (item.get("text") or "").lower()
        if any(kw in text for kw in _FAILED_FIX_KEYWORDS):
            flagged.append(item["text"])
    return flagged


def _build_system_prompt(
    *,
    customer: dict[str, Any],
    ticket: dict[str, Any],
    memory_mode: str,
    recalled: list[dict[str, Any]],
) -> str:
    base = (
        "You are SupportMind AI, a practical SaaS technical support engineer. "
        "Be accurate, concise, and empathetic. Use available diagnostic tools "
        "when an invoice ID, batch ID, or payment gateway region is mentioned."
    )

    if memory_mode != "on":
        return (
            f"{base}\n\n"
            "MODE: STATELESS (Memory OFF). You have NO prior history for this customer. "
            "Respond only based on the current conversation."
        )

    lines = [
        base,
        "",
        f"CUSTOMER: {customer['name']} ({customer['company']}, Plan: {customer['plan_tier']}, Email: {customer['email']})",
        f"CURRENT TICKET: #{ticket['id']} | Interaction #{ticket['interaction_number']} | Category: {ticket['category']}",
        "",
        "RULES FOR USING RECALLED MEMORY:",
        "1. Use recalled history naturally so the customer never has to repeat themselves.",
        "2. If two recalled facts conflict (e.g., an older stack vs. a newer stack), trust the most recent timestamp and briefly note the update.",
        "3. Do NOT recommend a troubleshooting step that previously FAILED for this customer without explicitly acknowledging why.",
        "4. Match any remembered communication preferences (format, length, contact channel, hours).",
        "5. If no relevant memories exist yet, give a clean general answer and do NOT invent history.",
    ]

    if recalled:
        lines.append("")
        lines.append("RECALLED MEMORIES FROM HINDSIGHT (private customer bank):")
        for idx, mem in enumerate(recalled, start=1):
            ts = mem.get("mentioned_at") or mem.get("occurred_start") or "unknown date"
            mtype = mem.get("type") or "fact"
            lines.append(f"{idx}. [{mtype} | {ts}] {mem['text']}")
    else:
        lines.append("")
        lines.append("RECALLED MEMORIES FROM HINDSIGHT: None found yet for this customer.")

    return "\n".join(lines)


def _format_retain_note(
    *,
    ticket: dict[str, Any],
    redacted_customer_msg: str,
    outcome_hint: str | None = None,
) -> str:
    parts = [
        f"[Ticket #{ticket['id']} | Interaction #{ticket['interaction_number']} | Category: {ticket['category']}]",
        f"Customer update: {redacted_customer_msg}",
    ]

    if outcome_hint:
        parts.append(f"Outcome: {outcome_hint.strip()}")

    return "\n".join(parts)


async def run_chat_turn(
    conn: sqlite3.Connection,
    *,
    ticket_id: int,
    user_message: str,
    memory_mode: str = "on",
    outcome_hint: str | None = None,
    retain_turn: bool = True,
    hindsight_service: HindsightService | None = None,
    llm_service: GroqLLMService | None = None,
) -> dict[str, Any]:
    """Execute one full chat turn and persist messages + memory activity logs."""

    ticket_row = conn.execute(
        "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
    ).fetchone()

    if not ticket_row:
        raise LookupError(f"Ticket {ticket_id} not found.")

    ticket = dict(ticket_row)

    cust_row = conn.execute(
        "SELECT * FROM customers WHERE id = ?", (ticket["customer_id"],)
    ).fetchone()

    if not cust_row:
        raise LookupError(f"Customer '{ticket['customer_id']}' not found.")

    customer = dict(cust_row)
    bank_id = customer["hindsight_bank_id"]

    # Scrub sensitive data before saving/retaining.
    redacted_user_msg, was_redacted, redacted_categories = redact_sensitive_text(
        user_message
    )

    redacted_outcome_hint: str | None = None
    if outcome_hint:
        redacted_outcome_hint, _, _ = redact_sensitive_text(outcome_hint)

    now = utc_now_iso()

    # Load prior messages ONLY from this ticket.
    # Cross-ticket memory comes exclusively from Hindsight.
    prior_rows = conn.execute(
        """
        SELECT role, content
        FROM messages
        WHERE ticket_id = ?
        ORDER BY id ASC
        LIMIT 20
        """,
        (ticket_id,),
    ).fetchall()

    # Persist the customer's message.
    stored_customer_text = (
        redacted_user_msg if was_redacted else user_message.strip()
    )

    cust_msg_cur = conn.execute(
        """
        INSERT INTO messages (
            ticket_id, role, content, memory_mode, redacted_flag, created_at
        )
        VALUES (?, 'customer', ?, ?, ?, ?)
        """,
        (
            ticket_id,
            stored_customer_text,
            memory_mode,
            1 if was_redacted else 0,
            now,
        ),
    )

    customer_message_id = int(cust_msg_cur.lastrowid)

    activity_events: list[dict[str, Any]] = []
    recalled: list[dict[str, Any]] = []

    hs = hindsight_service or HindsightService()
    owns_hs = hindsight_service is None
    llm = llm_service or GroqLLMService()

    try:
        # Step 1: INITIALIZE BANK, THEN RECALL.
        # This prevents a 404 when a customer uses memory for the first time.
        if memory_mode == "on":
            try:
                await hs.create_bank(bank_id=bank_id)

                recall_res = await hs.recall(
                    bank_id=bank_id,
                    query=redacted_user_msg,
                    budget=settings.hindsight_recall_budget,
                    max_tokens=1024,
                )

                recalled = recall_res["results"]

                activity_events.append(
                    log_memory_activity(
                        conn,
                        customer_id=customer["id"],
                        ticket_id=ticket_id,
                        bank_id=bank_id,
                        operation="recall",
                        status="ok",
                        latency_ms=recall_res["latency_ms"],
                        item_count=len(recalled),
                        payload_preview=redacted_user_msg,
                    )
                )

            except HindsightUnavailableError as exc:
                activity_events.append(
                    log_memory_activity(
                        conn,
                        customer_id=customer["id"],
                        ticket_id=ticket_id,
                        bank_id=bank_id,
                        operation="recall",
                        status="error",
                        item_count=0,
                        payload_preview=redacted_user_msg,
                        error_message=str(exc),
                    )
                )

                conn.commit()
                raise

        # Step 2: Build prompt and call Groq LLM.
        system_prompt = _build_system_prompt(
            customer=customer,
            ticket=ticket,
            memory_mode=memory_mode,
            recalled=recalled,
        )

        llm_messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt}
        ]

        for row in prior_rows:
            role = "user" if row["role"] == "customer" else "assistant"
            llm_messages.append(
                {"role": role, "content": row["content"]}
            )

        llm_messages.append(
            {"role": "user", "content": stored_customer_text}
        )

        llm_result = await llm.generate_reply(
            llm_messages,
            use_tools=True,
        )

        # Step 3: RETAIN concise note.
        retained_flag = False
        retain_status = "skipped"

        if memory_mode == "on" and retain_turn:
            if is_low_signal_message(redacted_user_msg) and not outcome_hint:
                activity_events.append(
                    log_memory_activity(
                        conn,
                        customer_id=customer["id"],
                        ticket_id=ticket_id,
                        bank_id=bank_id,
                        operation="retain",
                        status="skipped",
                        item_count=0,
                        payload_preview="Low-signal turn skipped to save memory credits.",
                    )
                )

            else:
                note = _format_retain_note(
                    ticket=ticket,
                    redacted_customer_msg=redacted_user_msg,
                    outcome_hint=redacted_outcome_hint,
                )

                try:
                    retain_res = await hs.retain(
                        bank_id=bank_id,
                        content=note,
                        context=f"support ticket #{ticket_id} ({ticket['category']})",
                        tags=[
                            "support",
                            f"category:{ticket['category']}",
                            f"ticket:{ticket_id}",
                        ],
                        metadata={
                            "ticket_id": str(ticket_id),
                            "interaction_number": str(
                                ticket["interaction_number"]
                            ),
                            "category": str(ticket["category"]),
                        },
                    )

                    retained_flag = retain_res["success"]
                    retain_status = "ok" if retained_flag else "error"

                    activity_events.append(
                        log_memory_activity(
                            conn,
                            customer_id=customer["id"],
                            ticket_id=ticket_id,
                            bank_id=bank_id,
                            operation="retain",
                            status=retain_status,
                            latency_ms=retain_res["latency_ms"],
                            item_count=retain_res["items_count"],
                            payload_preview=note,
                        )
                    )

                except HindsightUnavailableError as exc:
                    retain_status = "error"

                    activity_events.append(
                        log_memory_activity(
                            conn,
                            customer_id=customer["id"],
                            ticket_id=ticket_id,
                            bank_id=bank_id,
                            operation="retain",
                            status="error",
                            item_count=0,
                            payload_preview=redacted_user_msg,
                            error_message=str(exc),
                        )
                    )

        # Persist agent reply and full memory trace.
        reply_time = utc_now_iso()

        agent_cur = conn.execute(
            """
            INSERT INTO messages (
                ticket_id, role, content, memory_mode, model_used,
                recalled_json, retained_flag, redacted_flag,
                tool_calls_json, created_at
            )
            VALUES (?, 'agent', ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_id,
                llm_result.content,
                memory_mode,
                llm_result.model_used,
                json.dumps(recalled),
                1 if retained_flag else 0,
                1 if was_redacted else 0,
                json.dumps(llm_result.tool_calls),
                reply_time,
            ),
        )

        conn.execute(
            "UPDATE tickets SET updated_at = ? WHERE id = ?",
            (reply_time, ticket_id),
        )

        failed_fix_warnings = (
            _detect_failed_fix_memories(recalled)
            if memory_mode == "on"
            else []
        )

        return {
            "customer_message": {
                "id": customer_message_id,
                "ticket_id": ticket_id,
                "role": "customer",
                "content": stored_customer_text,
                "memory_mode": memory_mode,
                "model_used": None,
                "recalled": [],
                "retained_flag": retained_flag,
                "redacted_flag": was_redacted,
                "tool_calls": [],
                "created_at": now,
            },
            "agent_message": {
                "id": int(agent_cur.lastrowid),
                "ticket_id": ticket_id,
                "role": "agent",
                "content": llm_result.content,
                "memory_mode": memory_mode,
                "model_used": llm_result.model_used,
                "recalled": recalled,
                "retained_flag": retained_flag,
                "redacted_flag": was_redacted,
                "tool_calls": llm_result.tool_calls,
                "created_at": reply_time,
            },
            "retain_status": retain_status,
            "redacted_categories": redacted_categories,
            "failed_fix_memories": failed_fix_warnings,
            "fallback_used": llm_result.fallback_used,
            "llm_error": llm_result.error,
            "activity_events": activity_events,
        }

    finally:
        if owns_hs:
            await hs.close()
