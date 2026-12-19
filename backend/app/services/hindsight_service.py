
"""Async wrapper around the verified hindsight-client 1.3.3 SDK.

Never invents fallback memories: if Hindsight is unavailable, raises
HindsightUnavailableError so the API and UI display a clear error.
"""

from __future__ import annotations

import sqlite3
import time
from datetime import datetime, timezone
from typing import Any

from hindsight_client import Hindsight

from app.config import settings
from app.db import utc_now_iso


class HindsightUnavailableError(RuntimeError):
    """Raised when Hindsight Cloud cannot be reached or is not configured."""


def log_memory_activity(
    conn: sqlite3.Connection,
    *,
    customer_id: str,
    bank_id: str,
    operation: str,
    status: str,
    ticket_id: int | None = None,
    latency_ms: int | None = None,
    item_count: int | None = None,
    payload_preview: str | None = None,
    error_message: str | None = None,
) -> dict[str, Any]:
    """Persist a readable activity log entry for the UI Activity Log panel."""
    now = utc_now_iso()
    preview = (payload_preview or "")[:240] or None
    err = (error_message or "")[:240] or None

    cur = conn.execute(
        """
        INSERT INTO memory_activity_logs (
            customer_id, ticket_id, bank_id, operation, status,
            latency_ms, item_count, payload_preview, error_message, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            customer_id,
            ticket_id,
            bank_id,
            operation,
            status,
            latency_ms,
            item_count,
            preview,
            err,
            now,
        ),
    )

    return {
        "id": cur.lastrowid,
        "customer_id": customer_id,
        "ticket_id": ticket_id,
        "bank_id": bank_id,
        "operation": operation,
        "status": status,
        "latency_ms": latency_ms,
        "item_count": item_count,
        "payload_preview": preview,
        "error_message": err,
        "created_at": now,
    }


def _to_iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


class HindsightService:
    """Thin wrapper over hindsight-client 1.3.3 async methods."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 60.0,
        client: Any | None = None,
    ) -> None:
        self.base_url = (base_url or settings.hindsight_base_url).strip()
        self.api_key = (
            api_key if api_key is not None else settings.hindsight_api_key
        ).strip()
        self.timeout = timeout
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client

        if not self.api_key or "your_" in self.api_key:
            raise HindsightUnavailableError(
                "HINDSIGHT_API_KEY is missing or still a placeholder in backend/.env."
            )

        self._client = Hindsight(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=self.timeout,
        )

        return self._client

    async def close(self) -> None:
        if self._client is not None and hasattr(self._client, "aclose"):
            await self._client.aclose()
            self._client = None

    async def create_bank(self, *, bank_id: str) -> dict[str, Any]:
        """Create or initialize a customer's isolated Hindsight memory bank."""
        try:
            client = self._get_client()

            await client.acreate_bank(
                bank_id=bank_id,
                name=f"SupportMind Customer {bank_id}",
            )

            return {
                "success": True,
                "bank_id": bank_id,
            }

        except HindsightUnavailableError:
            raise

        except Exception as exc:
            raise HindsightUnavailableError(
                f"Hindsight bank initialization failed: "
                f"{type(exc).__name__}: {exc}"
            ) from exc

    async def retain(
        self,
        *,
        bank_id: str,
        content: str,
        context: str = "customer support interaction",
        tags: list[str] | None = None,
        metadata: dict[str, str] | None = None,
        timestamp: datetime | str | None = None,
        document_id: str | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()

        try:
            client = self._get_client()

            resp = await client.aretain(
                bank_id=bank_id,
                content=content,
                context=context,
                timestamp=timestamp or datetime.now(timezone.utc),
                tags=tags,
                metadata=metadata,
                document_id=document_id,
            )

            latency_ms = int((time.perf_counter() - t0) * 1000)

            return {
                "success": bool(resp.success),
                "bank_id": bank_id,
                "items_count": int(resp.items_count or 0),
                "latency_ms": latency_ms,
            }

        except HindsightUnavailableError:
            raise

        except Exception as exc:
            raise HindsightUnavailableError(
                f"Hindsight retain failed: {type(exc).__name__}: {exc}"
            ) from exc

    async def recall(
        self,
        *,
        bank_id: str,
        query: str,
        budget: str | None = None,
        max_tokens: int = 1024,
        tags: list[str] | None = None,
        tags_match: str = "any",
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        effective_budget = budget or settings.hindsight_recall_budget or "low"

        try:
            client = self._get_client()

            resp = await client.arecall(
                bank_id=bank_id,
                query=query,
                budget=effective_budget,
                max_tokens=max_tokens,
                tags=tags,
                tags_match=tags_match,
            )

            latency_ms = int((time.perf_counter() - t0) * 1000)

            results = [
                {
                    "id": str(item.id),
                    "text": item.text,
                    "type": item.type,
                    "mentioned_at": _to_iso(item.mentioned_at),
                    "occurred_start": _to_iso(item.occurred_start),
                    "tags": list(item.tags or []),
                    "metadata": dict(item.metadata or {}),
                    "context": item.context,
                    "proof_count": item.proof_count,
                    "layer": "private",
                }
                for item in (resp.results or [])
            ]

            return {
                "results": results,
                "latency_ms": latency_ms,
            }

        except HindsightUnavailableError:
            raise

        except Exception as exc:
            raise HindsightUnavailableError(
                f"Hindsight recall failed: {type(exc).__name__}: {exc}"
            ) from exc

    async def reflect(
        self,
        *,
        bank_id: str,
        query: str,
        budget: str = "low",
        max_tokens: int = 600,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()

        try:
            client = self._get_client()

            resp = await client.areflect(
                bank_id=bank_id,
                query=query,
                budget=budget,
                max_tokens=max_tokens,
            )

            latency_ms = int((time.perf_counter() - t0) * 1000)

            return {
                "text": resp.text,
                "abstained": bool(getattr(resp, "abstained", False)),
                "latency_ms": latency_ms,
            }

        except HindsightUnavailableError:
            raise

        except Exception as exc:
            raise HindsightUnavailableError(
                f"Hindsight reflect failed: {type(exc).__name__}: {exc}"
            ) from exc

    async def list_memories(
        self,
        *,
        bank_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()

        try:
            client = self._get_client()

            resp = await client.alist_memories(
                bank_id=bank_id,
                limit=limit,
                offset=offset,
            )

            latency_ms = int((time.perf_counter() - t0) * 1000)

            # MemoryUnitListItem uses fact_type and var_date.
            items = [
                {
                    "id": str(mem.id),
                    "text": mem.text,
                    "type": mem.fact_type,
                    "state": mem.state,
                    "context": mem.context,
                    "mentioned_at": _to_iso(mem.mentioned_at),
                    "occurred_start": _to_iso(mem.occurred_start),
                    "date": _to_iso(mem.var_date),
                    "tags": list(mem.tags or []),
                    "metadata": dict(mem.metadata or {}),
                    "proof_count": mem.proof_count,
                }
                for mem in (resp.items or [])
            ]

            return {
                "total": int(resp.total or 0),
                "items": items,
                "latency_ms": latency_ms,
            }

        except HindsightUnavailableError:
            raise

        except Exception as exc:
            raise HindsightUnavailableError(
                f"Hindsight list_memories failed: {type(exc).__name__}: {exc}"
            ) from exc

    async def delete_bank(self, *, bank_id: str) -> dict[str, Any]:
        t0 = time.perf_counter()

        try:
            client = self._get_client()

            await client.adelete_bank(bank_id=bank_id)

            latency_ms = int((time.perf_counter() - t0) * 1000)

            return {
                "deleted": True,
                "bank_id": bank_id,
                "latency_ms": latency_ms,
            }

        except HindsightUnavailableError:
            raise

        except Exception as exc:
            raise HindsightUnavailableError(
                f"Hindsight delete_bank failed: {type(exc).__name__}: {exc}"
            ) from exc
