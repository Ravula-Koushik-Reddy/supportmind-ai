"""Phase 5 unit tests for PII redaction, low-signal filtering, and agent loop (0 credits)."""

import asyncio
from pathlib import Path

import pytest

from app import db as db_module
from app.services.agent_service import run_chat_turn
from app.services.hindsight_service import HindsightUnavailableError
from app.services.llm_service import LLMResult
from app.services.pii_redactor import is_low_signal_message, redact_sensitive_text


class _FakeHindsight:
    def __init__(self, memories=None, fail_recall=False):
        self.memories = memories or []
        self.fail_recall = fail_recall
        self.recall_calls = []
        self.retain_calls = []

    async def recall(self, *, bank_id, query, budget=None, max_tokens=1024, **_):
        self.recall_calls.append({"bank_id": bank_id, "query": query})
        if self.fail_recall:
            raise HindsightUnavailableError("simulated outage")
        return {"results": list(self.memories), "latency_ms": 120}

    async def retain(self, *, bank_id, content, context="", tags=None, metadata=None, **_):
        self.retain_calls.append({"bank_id": bank_id, "content": content, "tags": tags})
        return {"success": True, "bank_id": bank_id, "items_count": 1, "latency_ms": 210}

    async def close(self):
        return None


class _FakeLLM:
    def __init__(self):
        self.seen_messages = []

    async def generate_reply(self, messages, use_tools=True):
        self.seen_messages.append(messages)
        return LLMResult(
            content="1. Skip clearing cookies.\n2. Switch off corporate VPN.",
            model_used="openai/gpt-oss-120b",
            tool_calls=[],
            fallback_used=False,
        )


def _setup_ticket(tmp_path: Path, customer_id: str = "cust_meera") -> Path:
    db_path = tmp_path / "phase5.db"
    db_module.init_db(db_path)
    with db_module.get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO customers (id, name, company, email, plan_tier, hindsight_bank_id, created_at)
            VALUES (?, 'Meera Kulkarni', 'FinEdge', 'meera@finedge.in', 'Enterprise', ?, '2026-12-01T00:00:00Z')
            """,
            (customer_id, customer_id),
        )
        conn.execute(
            """
            INSERT INTO tickets (customer_id, interaction_number, subject, category, status, created_at, updated_at)
            VALUES (?, 5, 'Checkout stuck again', 'billing', 'open', '2026-12-10T00:00:00Z', '2026-12-10T00:00:00Z')
            """,
            (customer_id,),
        )
    return db_path


def test_pii_redactor_scrubs_secrets_and_keeps_error_codes() -> None:
    raw = (
        "INV-2026-5018 failed with ERR_3DS_TIMEOUT. "
        "My card 4111 1111 1111 1234 cvv: 789 password: Secret123! "
        "PAN ABCDE1234F key hsk_1234567890abcdef"
    )
    cleaned, was_redacted, cats = redact_sensitive_text(raw)
    assert was_redacted is True
    assert "4111" not in cleaned
    assert "789" not in cleaned
    assert "Secret123!" not in cleaned
    assert "ABCDE1234F" not in cleaned
    assert "hsk_1234567890abcdef" not in cleaned
    assert "INV-2026-5018" in cleaned
    assert "ERR_3DS_TIMEOUT" in cleaned
    assert set(["card", "cvv", "secret", "id", "token"]).issubset(set(cats))


def test_low_signal_filter() -> None:
    assert is_low_signal_message("Hi!") is True
    assert is_low_signal_message("Thanks a lot") is True
    assert is_low_signal_message("ok") is True
    assert is_low_signal_message("INV-2026-5018 failed with ERR_3DS_TIMEOUT") is False
    assert is_low_signal_message("HTTP 502 on webhook") is False


def test_memory_on_recalls_redacts_and_retains(tmp_path: Path) -> None:
    db_path = _setup_ticket(tmp_path)
    hs = _FakeHindsight(
        memories=[
            {
                "id": "m1",
                "text": "Clearing cookies did not resolve ERR_3DS_TIMEOUT on Safari 18.2.",
                "type": "world",
                "mentioned_at": "2026-12-01T10:00:00Z",
            }
        ]
    )
    llm = _FakeLLM()

    with db_module.get_db_connection(db_path) as conn:
        res = asyncio.run(
            run_chat_turn(
                conn,
                ticket_id=1,
                user_message="INV-2026-5018 failed again. password: DoNotSaveThis!",
                memory_mode="on",
                hindsight_service=hs,
                llm_service=llm,
            )
        )

    assert len(hs.recall_calls) == 1
    assert hs.recall_calls[0]["bank_id"] == "cust_meera"
    assert len(hs.retain_calls) == 1
    assert "DoNotSaveThis!" not in hs.retain_calls[0]["content"]
    assert "[REDACTED_SECRET]" in hs.retain_calls[0]["content"]
    assert res["retain_status"] == "ok"
    assert "secret" in res["redacted_categories"]
    assert len(res["failed_fix_memories"]) == 1
    assert [e["operation"] for e in res["activity_events"]] == ["recall", "retain"]


def test_outcome_hint_is_redacted_before_hindsight_retain(tmp_path: Path) -> None:
    db_path = _setup_ticket(tmp_path)
    hs = _FakeHindsight()
    llm = _FakeLLM()
    sensitive_outcome = "Fix worked after retry; password: OutcomeSecret123!"

    with db_module.get_db_connection(db_path) as conn:
        asyncio.run(
            run_chat_turn(
                conn,
                ticket_id=1,
                user_message="The checkout retry succeeded.",
                memory_mode="on",
                outcome_hint=sensitive_outcome,
                hindsight_service=hs,
                llm_service=llm,
            )
        )

    retained_note = hs.retain_calls[0]["content"]
    assert "OutcomeSecret123!" not in retained_note
    assert "[REDACTED_SECRET]" in retained_note
    assert "Fix worked after retry" in retained_note


def test_memory_off_skips_hindsight(tmp_path: Path) -> None:
    db_path = _setup_ticket(tmp_path)
    hs = _FakeHindsight(memories=[{"id": "m1", "text": "Secret history", "type": "world"}])
    llm = _FakeLLM()

    with db_module.get_db_connection(db_path) as conn:
        res = asyncio.run(
            run_chat_turn(
                conn,
                ticket_id=1,
                user_message="INV-2026-5018 failed again.",
                memory_mode="off",
                hindsight_service=hs,
                llm_service=llm,
            )
        )

    assert hs.recall_calls == []
    assert hs.retain_calls == []
    assert res["retain_status"] == "skipped"
    assert res["agent_message"]["recalled"] == []


def test_hindsight_outage_raises_and_logs_error(tmp_path: Path) -> None:
    db_path = _setup_ticket(tmp_path)
    hs = _FakeHindsight(fail_recall=True)
    llm = _FakeLLM()

    with db_module.get_db_connection(db_path) as conn:
        with pytest.raises(HindsightUnavailableError):
            asyncio.run(
                run_chat_turn(
                    conn,
                    ticket_id=1,
                    user_message="Checkout failed again.",
                    memory_mode="on",
                    hindsight_service=hs,
                    llm_service=llm,
                )
            )
        logs = conn.execute("SELECT operation, status FROM memory_activity_logs").fetchall()
        assert len(logs) == 1
        assert logs[0]["operation"] == "recall"
        assert logs[0]["status"] == "error"
