"""Create the small, repeatable SupportMind AI demonstration dataset.

The database receives 30 realistic support interactions.  Hindsight receives
only 11 compact milestone notes, rather than every chat turn, to keep Cloud
usage low.  A completed note is recorded locally and has a deterministic
document ID, so running this script again does not create extra tickets,
messages, or memory writes.

Run from ``backend``:
    .\\.venv\\Scripts\\python.exe scripts\\seed_demo.py

Use ``--verify-only`` to check the local dataset without calling Hindsight.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Protocol

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db as db_module
from app.config import settings
from app.services.hindsight_service import (
    HindsightService,
    HindsightUnavailableError,
    log_memory_activity,
)


class SeedHindsight(Protocol):
    async def retain(self, **kwargs: Any) -> dict[str, Any]: ...

    async def recall(self, **kwargs: Any) -> dict[str, Any]: ...

    async def close(self) -> None: ...


@dataclass(frozen=True)
class Interaction:
    number: int
    occurred_at: str
    subject: str
    category: str
    customer_message: str
    agent_message: str
    status: str = "resolved"
    recall_query: str | None = None
    milestone_id: str | None = None
    milestone_note: str | None = None


@dataclass(frozen=True)
class DemoCustomer:
    customer_id: str
    name: str
    company: str
    email: str
    plan_tier: str
    interactions: tuple[Interaction, ...]


@dataclass
class SeedReport:
    created_customers: int = 0
    created_tickets: int = 0
    created_messages: int = 0
    hindsight_retains: int = 0
    hindsight_recalls: int = 0
    skipped_retains: int = 0
    customer_interactions: dict[str, int] = field(default_factory=dict)


def _interaction(
    number: int,
    day: int,
    subject: str,
    category: str,
    customer_message: str,
    agent_message: str,
    *,
    status: str = "resolved",
    recall_query: str | None = None,
    milestone_id: str | None = None,
    milestone_note: str | None = None,
) -> Interaction:
    start = datetime(2026, 11, 1, 10, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    return Interaction(
        number=number,
        occurred_at=(start + timedelta(days=day - 1)).isoformat(),
        subject=subject,
        category=category,
        customer_message=customer_message,
        agent_message=agent_message,
        status=status,
        recall_query=recall_query,
        milestone_id=milestone_id,
        milestone_note=milestone_note,
    )


DEMO_CUSTOMERS: tuple[DemoCustomer, ...] = (
    DemoCustomer(
        customer_id="cust_meera",
        name="Meera Kulkarni",
        company="FinEdge Payments",
        email="meera@finedge.in",
        plan_tier="Enterprise",
        interactions=(
            _interaction(1, 1, "Checkout timeout on INV-2026-4410", "billing", "Checkout failed on INV-2026-4410 for Rs 48,500 with ERR_3DS_TIMEOUT.", "I am sorry this blocked the payment. Please share the browser, operating system, network path, and whether the error happens for another connection."),
            _interaction(2, 2, "Safari checkout environment", "billing", "It is Safari 18.2 on macOS 15.1, behind our Zscaler corporate VPN.", "Thanks, that narrows it down. Please try one checkout from a non-VPN connection and send the exact result.", milestone_id="meera_environment", milestone_note="Meera uses Safari 18.2 on macOS 15.1 behind a Zscaler corporate VPN for FinEdge checkout incidents."),
            _interaction(3, 4, "Cookies did not fix 3DS timeout", "billing", "Clearing cookies did not resolve ERR_3DS_TIMEOUT on INV-2026-4410.", "Understood. I will not treat cookie clearing as a resolution. The next useful comparison is the same checkout without the corporate VPN.", milestone_id="meera_failed_cookie_fix", milestone_note="For Meera's ERR_3DS_TIMEOUT checkout issue, clearing cookies was attempted and FAILED. Do not repeat it as the first fix."),
            _interaction(4, 6, "Mobile hotspot succeeds", "billing", "The same payment completed when I used a mobile hotspot instead of the office network.", "That strongly points to the VPN or network path. Please ask the network team to allow the 3DS challenge endpoint; keep the hotspot as the working workaround.", milestone_id="meera_hotspot_worked", milestone_note="For Meera's checkout timeout, switching from the Zscaler corporate VPN to a mobile hotspot WORKED. Investigate the VPN network path."),
            _interaction(5, 10, "Webhook HTTP 502", "webhooks", "POST /v1/webhooks/razorpay returned HTTP 502 for req_9f2a8c1d after the payment retry.", "1. Keep the retry idempotent.\n2. Check the webhook receiver and reverse-proxy logs for req_9f2a8c1d.\n3. Because checkout succeeds off the VPN, keep the network comparison in the incident notes.", recall_query="What is Meera's checkout environment and which troubleshooting step failed or worked?", milestone_id="meera_webhook_502", milestone_note="Meera also saw HTTP 502 on POST /v1/webhooks/razorpay for req_9f2a8c1d after a payment retry. Check webhook receiver and proxy logs."),
            _interaction(6, 12, "Recurring billing retry", "billing", "A recurring billing retry is pending again, but this time no 3DS popup appeared.", "I would compare the gateway attempt timestamp with the webhook queue and confirm the retry has one idempotency key before re-running it."),
            _interaction(7, 14, "JWT clock skew", "authentication", "Our staging worker reports JWT_EXPIRED_CLOCK_SKEW with a +47s offset.", "Please sync the worker clock with NTP, then issue a fresh token. A 47-second drift is enough to make an otherwise valid token appear expired."),
            _interaction(8, 16, "Clock skew resolved", "authentication", "NTP sync fixed JWT_EXPIRED_CLOCK_SKEW. Please keep replies short and numbered.", "1. Great, the clock skew is resolved.\n2. I will keep future troubleshooting steps concise and numbered."),
            _interaction(9, 18, "Old Flask service note", "platform", "One older checkout worker still runs Flask, although the rest of the team is on Python 3.11.", "Please record which worker receives the webhook so we can distinguish the legacy Flask route from the current service."),
            _interaction(10, 20, "FastAPI migration complete", "platform", "The checkout webhook receiver has moved from Flask to FastAPI 0.115 on Python 3.11.", "Thanks, I will treat FastAPI 0.115 as the current receiver and the older Flask note as historical. That should make the 502 log search more precise.", milestone_id="meera_current_stack", milestone_note="Meera's current checkout webhook receiver is FastAPI 0.115 on Python 3.11. This supersedes an older Flask note. JWT clock skew of +47s was resolved with NTP sync."),
            _interaction(11, 22, "Retry completed after NTP fix", "billing", "The billing retry completed after the NTP change, but I still want the 502 guarded.", "I will keep the NTP resolution separate from the webhook 502 investigation and avoid assuming one caused the other."),
            _interaction(12, 24, "Communication preference", "support", "Please do not call me for routine updates.", "Understood. I will keep routine updates in writing and only suggest a call if you explicitly ask for one."),
            _interaction(13, 26, "Support availability", "support", "Email follow-ups before 1pm IST are best for our finance team.", "Noted. I will format follow-ups for email and aim for the 10am to 1pm IST window."),
            _interaction(14, 28, "GST invoice format", "billing", "Our finance team needs the monthly GST invoice as a PDF, not a spreadsheet export.", "I will note the PDF preference for monthly GST invoices and keep the ticket references in the email summary."),
            _interaction(15, 30, "Finance follow-up preferences", "support", "Please keep the email concise, include the invoice number, and use the monthly GST PDF format.", "1. I will send concise written updates.\n2. I will include the invoice reference.\n3. I will use the monthly GST PDF format before 1pm IST.", milestone_id="meera_preferences", milestone_note="Meera prefers concise numbered written updates, no routine phone calls, and email follow-ups in the 10am-1pm IST window. Finance needs monthly GST invoices as PDF files."),
            _interaction(16, 33, "3DS route review", "billing", "The gateway team says the VPN route still has intermittent 3DS latency.", "Please collect one timestamped comparison between Zscaler and a mobile hotspot; the hotspot remains the known working path."),
            _interaction(17, 35, "Webhook secret rotation check", "webhooks", "We rotated the webhook secret last week and want to rule out a signing mismatch.", "Check the receiver's active secret version and signature validation logs. Do not paste the secret into the ticket."),
            _interaction(18, 37, "Staging webhook retry", "webhooks", "Staging replayed a webhook successfully after the proxy timeout was increased.", "Good signal. Keep the replay ID and proxy timing in the incident record, then verify production separately before changing defaults."),
            _interaction(19, 40, "Checkout incident monitoring", "billing", "Finance wants a short status note if another checkout timeout happens.", "I will use a short email update with the invoice reference, current network path, and next action."),
            _interaction(20, 42, "Checkout and staging webhook repeat", "billing", "INV-2026-5018 is stuck at checkout again and our staging webhook threw a 502.", "1. Skip clearing cookies; that already failed.\n2. Compare Zscaler VPN with a mobile hotspot, which previously worked.\n3. Check the FastAPI 0.115 receiver and the rotated webhook-secret version for the staging 502.\n4. I will send a concise update before 1pm IST.", recall_query="For Meera's repeated checkout timeout and staging webhook 502, what environment, failed fix, working workaround, current stack, and communication preferences matter?", milestone_id="meera_deep_context", milestone_note="At interaction 20, Meera repeated checkout timeout on INV-2026-5018 plus a staging webhook 502. Use the VPN versus hotspot comparison, skip failed cookie clearing, inspect FastAPI 0.115 and webhook-secret rotation, and send concise email before 1pm IST."),
            _interaction(21, 43, "Invoice status update", "billing", "Please send the status for INV-2026-5018 to finance this morning.", "I will send a concise written update with the invoice number, VPN comparison status, and webhook investigation next step."),
            _interaction(22, 44, "Final monitoring note", "support", "The finance team confirmed the PDF update was useful. Keep monitoring the 3DS path.", "I will continue to watch the Zscaler versus hotspot comparison and keep future finance updates in the same concise PDF-friendly format."),
        ),
    ),
    DemoCustomer(
        customer_id="cust_karthik",
        name="Karthik Reddy",
        company="Deccan Logistics",
        email="karthik@deccanlogistics.in",
        plan_tier="Pro",
        interactions=(
            _interaction(1, 3, "CSV upload encoding error", "imports", "batch_8831.csv with 14,200 rows fails with CSV_ENCODING_BOM_ERR.", "Please share the operating system, browser, and whether the file opens correctly as UTF-8 in a text editor."),
            _interaction(2, 5, "Windows CSV environment", "imports", "This is Chrome 131 on Windows 11. The file was exported from our warehouse desktop tool.", "Please export the file explicitly as UTF-8 without BOM, then upload the same batch again.", milestone_id="karthik_environment", milestone_note="Karthik uses Chrome 131 on Windows 11. batch_8831.csv has 14,200 rows and fails with CSV_ENCODING_BOM_ERR after a warehouse export."),
            _interaction(3, 7, "Timeout increase did not help", "imports", "Increasing the upload timeout did not change CSV_ENCODING_BOM_ERR.", "The error points to file bytes rather than duration, so keep the timeout unchanged and test a UTF-8-without-BOM export."),
            _interaction(4, 9, "UTF-8 without BOM works", "imports", "Saving batch_8831.csv as UTF-8 without BOM worked. Increasing timeout did not help.", "Great. Use UTF-8 without BOM for future warehouse exports; do not spend time increasing the timeout for this error.", milestone_id="karthik_workaround", milestone_note="For Karthik's CSV_ENCODING_BOM_ERR, increasing timeout FAILED while exporting batch_8831.csv as UTF-8 without BOM WORKED."),
            _interaction(5, 14, "Next bulk upload", "imports", "We have another 16,000-row warehouse import tomorrow. What should the team check first?", "1. Export as UTF-8 without BOM.\n2. Do not increase timeout for this encoding error.\n3. Validate the header and a small sample before uploading all 16,000 rows.", recall_query="What worked and failed for Karthik's bulk CSV upload error?"),
        ),
    ),
    DemoCustomer(
        customer_id="cust_aisha",
        name="Aisha Siddiqui",
        company="CloudKite SaaS",
        email="aisha@cloudkite.io",
        plan_tier="Starter",
        interactions=(
            _interaction(1, 8, "Orders API rate limit", "api", "GET /api/orders returned HTTP 429 with Retry-After: 18s during our catalog sync.", "Wait the full 18 seconds, apply exponential backoff with jitter, and avoid parallel retries for the same sync window.", milestone_id="aisha_rate_limit", milestone_note="Aisha's CloudKite catalog sync received HTTP 429 on GET /api/orders with Retry-After: 18 seconds. Use exponential backoff with jitter and avoid parallel retries."),
            _interaction(2, 11, "Catalog sync retry", "api", "The next catalog sync is due soon. Can you remind me of the safe retry pattern?", "Wait the server-provided 18 seconds first, then retry with exponential backoff and jitter. Keep one worker responsible for the sync to prevent parallel retry bursts.", recall_query="What rate-limit response and safe retry pattern did Aisha's catalog sync need?", milestone_id="aisha_retry_pattern", milestone_note="For Aisha's HTTP 429 catalog sync, the safe retry pattern is one worker, honor Retry-After: 18s, then exponential backoff with jitter."),
        ),
    ),
    DemoCustomer(
        customer_id="cust_devika",
        name="Devika Menon",
        company="BrightCart Retail",
        email="devika@brightcart.in",
        plan_tier="Starter",
        interactions=(
            _interaction(1, 15, "First checkout report", "billing", "A customer says checkout is spinning, but I do not have an error code yet.", "I can help investigate. Please share the browser, exact timestamp, affected order or invoice reference, and any visible error code so we can narrow the cause."),
        ),
    ),
)


def _parsed_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _existing_ticket(conn: sqlite3.Connection, customer_id: str, number: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM tickets WHERE customer_id = ? AND interaction_number = ?",
        (customer_id, number),
    ).fetchone()


def _ensure_customer(conn: sqlite3.Connection, customer: DemoCustomer, report: SeedReport) -> None:
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer.customer_id,)).fetchone()
    if row:
        if row["hindsight_bank_id"] != customer.customer_id:
            raise RuntimeError(
                f"Customer '{customer.customer_id}' uses an unexpected memory bank; seed stopped without changing it."
            )
        return

    conn.execute(
        """
        INSERT INTO customers (id, name, company, email, plan_tier, hindsight_bank_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            customer.customer_id,
            customer.name,
            customer.company,
            customer.email,
            customer.plan_tier,
            customer.customer_id,
            customer.interactions[0].occurred_at,
        ),
    )
    report.created_customers += 1


def _ensure_ticket(
    conn: sqlite3.Connection, customer: DemoCustomer, item: Interaction, report: SeedReport
) -> sqlite3.Row:
    row = _existing_ticket(conn, customer.customer_id, item.number)
    if row:
        return row
    cur = conn.execute(
        """
        INSERT INTO tickets (
            customer_id, interaction_number, subject, category, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            customer.customer_id,
            item.number,
            item.subject,
            item.category,
            item.status,
            item.occurred_at,
            item.occurred_at,
        ),
    )
    report.created_tickets += 1
    return conn.execute("SELECT * FROM tickets WHERE id = ?", (cur.lastrowid,)).fetchone()


def _has_message(conn: sqlite3.Connection, ticket_id: int, role: str) -> bool:
    return bool(
        conn.execute(
            "SELECT 1 FROM messages WHERE ticket_id = ? AND role = ? LIMIT 1", (ticket_id, role)
        ).fetchone()
    )


def _insert_customer_message(
    conn: sqlite3.Connection, ticket_id: int, item: Interaction, report: SeedReport
) -> None:
    if _has_message(conn, ticket_id, "customer"):
        return
    conn.execute(
        """
        INSERT INTO messages (ticket_id, role, content, memory_mode, created_at)
        VALUES (?, 'customer', ?, 'on', ?)
        """,
        (ticket_id, item.customer_message, item.occurred_at),
    )
    report.created_messages += 1


def _insert_agent_message(
    conn: sqlite3.Connection,
    ticket_id: int,
    item: Interaction,
    recalled: list[dict[str, Any]],
    report: SeedReport,
) -> None:
    if _has_message(conn, ticket_id, "agent"):
        return
    conn.execute(
        """
        INSERT INTO messages (
            ticket_id, role, content, memory_mode, model_used, recalled_json,
            retained_flag, redacted_flag, tool_calls_json, created_at
        ) VALUES (?, 'agent', ?, 'on', ?, ?, 0, 0, '[]', ?)
        """,
        (
            ticket_id,
            item.agent_message,
            "seeded-demo-response",
            json.dumps(recalled),
            item.occurred_at,
        ),
    )
    report.created_messages += 1


def _milestone_recorded(conn: sqlite3.Connection, ticket_id: int, milestone_id: str) -> bool:
    return bool(
        conn.execute(
            """
            SELECT 1 FROM memory_activity_logs
            WHERE ticket_id = ? AND operation = 'retain' AND status = 'ok'
              AND payload_preview LIKE ?
            LIMIT 1
            """,
            (ticket_id, f"[Demo milestone:{milestone_id}]%"),
        ).fetchone()
    )


async def _retain_milestone(
    conn: sqlite3.Connection,
    service: SeedHindsight,
    customer: DemoCustomer,
    ticket_id: int,
    item: Interaction,
    report: SeedReport,
) -> None:
    assert item.milestone_id and item.milestone_note
    if _milestone_recorded(conn, ticket_id, item.milestone_id):
        report.skipped_retains += 1
        return

    content = f"[Demo milestone:{item.milestone_id}] {item.milestone_note}"
    result = await service.retain(
        bank_id=customer.customer_id,
        content=content,
        context=f"support milestone, interaction {item.number}",
        tags=["support", "demo", f"category:{item.category}", f"interaction:{item.number}"],
        metadata={
            "source": "supportmind_demo_seed",
            "customer_id": customer.customer_id,
            "interaction_number": str(item.number),
            "milestone_id": item.milestone_id,
        },
        timestamp=_parsed_datetime(item.occurred_at),
        document_id=f"supportmind-demo:{customer.customer_id}:{item.milestone_id}",
    )
    if not result.get("success"):
        raise HindsightUnavailableError(
            f"Hindsight did not accept milestone '{item.milestone_id}'."
        )
    log_memory_activity(
        conn,
        customer_id=customer.customer_id,
        ticket_id=ticket_id,
        bank_id=customer.customer_id,
        operation="retain",
        status="ok",
        latency_ms=result.get("latency_ms"),
        item_count=result.get("items_count", 0),
        payload_preview=content,
    )
    conn.execute(
        "UPDATE messages SET retained_flag = 1 WHERE ticket_id = ? AND role = 'agent'",
        (ticket_id,),
    )
    report.hindsight_retains += 1


async def _recall_for_interaction(
    conn: sqlite3.Connection,
    service: SeedHindsight,
    customer: DemoCustomer,
    ticket_id: int,
    item: Interaction,
    report: SeedReport,
) -> list[dict[str, Any]]:
    if not item.recall_query:
        return []
    result = await service.recall(
        bank_id=customer.customer_id,
        query=item.recall_query,
        budget="low",
        max_tokens=700,
    )
    recalled = list(result.get("results", []))
    log_memory_activity(
        conn,
        customer_id=customer.customer_id,
        ticket_id=ticket_id,
        bank_id=customer.customer_id,
        operation="recall",
        status="ok",
        latency_ms=result.get("latency_ms"),
        item_count=len(recalled),
        payload_preview=item.recall_query,
    )
    report.hindsight_recalls += 1
    return recalled


def _validate_local_dataset(conn: sqlite3.Connection) -> dict[str, int]:
    totals: dict[str, int] = {}
    for customer in DEMO_CUSTOMERS:
        numbers = [item.number for item in customer.interactions]
        placeholders = ",".join("?" for _ in numbers)
        found = conn.execute(
            f"""
            SELECT COUNT(*) AS total FROM tickets
            WHERE customer_id = ? AND interaction_number IN ({placeholders})
            """,
            (customer.customer_id, *numbers),
        ).fetchone()["total"]
        if found != len(numbers):
            raise RuntimeError(
                f"Verification failed for {customer.customer_id}: expected {len(numbers)} planned interactions, found {found}."
            )
        message_total = conn.execute(
            f"""
            SELECT COUNT(*) AS total FROM messages m
            JOIN tickets t ON t.id = m.ticket_id
            WHERE t.customer_id = ? AND t.interaction_number IN ({placeholders})
            """,
            (customer.customer_id, *numbers),
        ).fetchone()["total"]
        expected_messages = len(numbers) * 2
        if message_total != expected_messages:
            raise RuntimeError(
                f"Verification failed for {customer.customer_id}: expected {expected_messages} messages, found {message_total}."
            )
        totals[customer.customer_id] = int(found)
    return totals


async def seed_demo(
    *,
    db_path: Path | None = None,
    hindsight_service: SeedHindsight | None = None,
    use_hindsight: bool = True,
) -> SeedReport:
    """Seed the local dataset and limited Cloud milestones, safely on repeated runs."""
    if use_hindsight and not settings.hindsight_configured and hindsight_service is None:
        raise HindsightUnavailableError(
            "HINDSIGHT_API_KEY is missing or still a placeholder in backend/.env."
        )

    db_module.init_db(db_path)
    report = SeedReport()
    service = hindsight_service if use_hindsight else None
    owns_service = service is None and use_hindsight
    if owns_service:
        service = HindsightService()

    try:
        with db_module.get_db_connection(db_path) as conn:
            for customer in DEMO_CUSTOMERS:
                _ensure_customer(conn, customer, report)
                for item in customer.interactions:
                    ticket = _ensure_ticket(conn, customer, item, report)
                    ticket_id = int(ticket["id"])
                    _insert_customer_message(conn, ticket_id, item, report)

                    recalled: list[dict[str, Any]] = []
                    if service is not None and item.recall_query and not _has_message(conn, ticket_id, "agent"):
                        recalled = await _recall_for_interaction(
                            conn, service, customer, ticket_id, item, report
                        )
                    _insert_agent_message(conn, ticket_id, item, recalled, report)

                    if service is not None and item.milestone_id:
                        await _retain_milestone(conn, service, customer, ticket_id, item, report)

            report.customer_interactions = _validate_local_dataset(conn)
    finally:
        if owns_service and service is not None:
            await service.close()
    return report


def _print_report(report: SeedReport, verify_only: bool) -> None:
    print("Demo dataset verified.")
    for customer_id, total in report.customer_interactions.items():
        print(f"- {customer_id}: {total} interactions")
    if verify_only:
        print("No Hindsight calls were made (--verify-only).")
    else:
        print(
            "Hindsight activity this run: "
            f"{report.hindsight_retains} retains, {report.hindsight_recalls} recalls, "
            f"{report.skipped_retains} existing milestones skipped."
        )
    print(
        "Local inserts this run: "
        f"{report.created_customers} customers, {report.created_tickets} tickets, "
        f"{report.created_messages} messages."
    )


async def _main() -> int:
    parser = argparse.ArgumentParser(description="Seed or verify the SupportMind demo dataset.")
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify the local dataset only; do not call Hindsight Cloud.",
    )
    args = parser.parse_args()
    try:
        report = await seed_demo(use_hindsight=not args.verify_only)
        _print_report(report, args.verify_only)
        return 0
    except HindsightUnavailableError as exc:
        print(f"ERROR: Hindsight seeding stopped: {exc}")
        return 1
    except Exception as exc:
        print(f"ERROR: Demo seed failed: {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_main()))
