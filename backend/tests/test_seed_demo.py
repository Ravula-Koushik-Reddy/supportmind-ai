"""Phase 7 tests for the repeatable, low-credit demonstration seed."""

import asyncio
from pathlib import Path

from scripts.seed_demo import DEMO_CUSTOMERS, seed_demo


class FakeHindsight:
    def __init__(self) -> None:
        self.retain_calls: list[dict] = []
        self.recall_calls: list[dict] = []

    async def retain(self, **kwargs):
        self.retain_calls.append(kwargs)
        return {
            "success": True,
            "bank_id": kwargs["bank_id"],
            "items_count": 1,
            "latency_ms": 4,
        }

    async def recall(self, **kwargs):
        self.recall_calls.append(kwargs)
        return {
            "results": [
                {
                    "id": "fake-memory-1",
                    "text": "A previously retained support fact.",
                    "type": "world",
                    "mentioned_at": "2026-11-01T10:30:00+05:30",
                }
            ],
            "latency_ms": 3,
        }

    async def close(self) -> None:
        return None


def test_seed_dataset_has_planned_interaction_counts() -> None:
    assert {customer.customer_id: len(customer.interactions) for customer in DEMO_CUSTOMERS} == {
        "cust_meera": 22,
        "cust_karthik": 5,
        "cust_aisha": 2,
        "cust_devika": 1,
    }


def test_seed_is_idempotent_and_limits_cloud_writes(tmp_path: Path) -> None:
    service = FakeHindsight()
    db_path = tmp_path / "seed.db"

    first = asyncio.run(seed_demo(db_path=db_path, hindsight_service=service))
    assert first.customer_interactions == {
        "cust_meera": 22,
        "cust_karthik": 5,
        "cust_aisha": 2,
        "cust_devika": 1,
    }
    assert first.created_customers == 4
    assert first.created_tickets == 30
    assert first.created_messages == 60
    assert first.hindsight_retains == 11
    assert first.hindsight_recalls == 4
    assert len(service.retain_calls) == 11
    assert len(service.recall_calls) == 4
    assert all(call["document_id"].startswith("supportmind-demo:") for call in service.retain_calls)
    assert all(len(call["content"].split()) < 75 for call in service.retain_calls)

    second = asyncio.run(seed_demo(db_path=db_path, hindsight_service=service))
    assert second.created_customers == 0
    assert second.created_tickets == 0
    assert second.created_messages == 0
    assert second.hindsight_retains == 0
    assert second.hindsight_recalls == 0
    assert second.skipped_retains == 11
    assert len(service.retain_calls) == 11
    assert len(service.recall_calls) == 4


def test_verify_only_populates_no_cloud_activity(tmp_path: Path) -> None:
    db_path = tmp_path / "verify.db"
    report = asyncio.run(seed_demo(db_path=db_path, use_hindsight=False))
    assert report.customer_interactions["cust_meera"] == 22
    assert report.hindsight_retains == 0
    assert report.hindsight_recalls == 0
