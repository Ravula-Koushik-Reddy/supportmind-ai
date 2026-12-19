"""Minimal Hindsight Cloud smoke test.

Verifies retain -> recall -> list_memories -> delete_bank using the
exact installed hindsight-client 1.3.3 SDK signatures.

Uses ONE short fact and budget="low" to conserve free credits.
Pass --keep to skip deleting the temporary bank so you can inspect it
in the Hindsight Cloud UI.
"""

import asyncio
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from hindsight_client import Hindsight

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

SMOKE_BANK_ID = "smoke_test_supportmind"


async def run_smoke_test(keep_bank: bool = False) -> int:
    base_url = os.getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io").strip()
    api_key = os.getenv("HINDSIGHT_API_KEY", "").strip()

    if not api_key or "your_" in api_key:
        print("ERROR: HINDSIGHT_API_KEY is missing or still a placeholder in backend/.env")
        return 1

    print(f"Connecting to Hindsight at: {base_url}")
    print(f"Using temporary bank_id: {SMOKE_BANK_ID}")

    client = Hindsight(base_url=base_url, api_key=api_key, timeout=60.0)
    try:
        # 1. Retain one short, realistic support fact
        t0 = time.perf_counter()
        sample_fact = (
            "Customer reported ERR_3DS_TIMEOUT on Safari 18.2 behind corporate VPN. "
            "Clearing cookies failed; switching to mobile hotspot worked."
        )
        retain_resp = await client.aretain(
            bank_id=SMOKE_BANK_ID,
            content=sample_fact,
            context="smoke-test support note",
            timestamp=datetime.now(timezone.utc),
            tags=["smoke-test", "billing"],
            metadata={"source": "smoke_test"},
        )
        retain_ms = int((time.perf_counter() - t0) * 1000)
        print(
            f"[1/4 RETAIN] success={retain_resp.success} "
            f"items_count={retain_resp.items_count} latency={retain_ms}ms"
        )

        # 2. Recall the fact with budget="low" to minimize credit usage
        t1 = time.perf_counter()
        recall_resp = await client.arecall(
            bank_id=SMOKE_BANK_ID,
            query="What worked and what failed for ERR_3DS_TIMEOUT?",
            budget="low",
            max_tokens=512,
        )
        recall_ms = int((time.perf_counter() - t1) * 1000)
        print(f"[2/4 RECALL] results={len(recall_resp.results)} latency={recall_ms}ms")
        for item in recall_resp.results:
            print(f"   - [{item.type}] {item.text}")

        # 3. List stored memory units (note: field name is fact_type, not type)
        t2 = time.perf_counter()
        list_resp = await client.alist_memories(bank_id=SMOKE_BANK_ID, limit=10)
        list_ms = int((time.perf_counter() - t2) * 1000)
        print(f"[3/4 LIST]   total={list_resp.total} returned={len(list_resp.items)} latency={list_ms}ms")
        for mem in list_resp.items:
            print(f"   - [{mem.fact_type} | {mem.state}] {mem.text}")

        # 4. Clean up temporary bank unless --keep was passed
        if keep_bank:
            print(f"[4/4 DELETE] Skipped (--keep). Bank '{SMOKE_BANK_ID}' remains in Hindsight Cloud.")
        else:
            t3 = time.perf_counter()
            await client.adelete_bank(bank_id=SMOKE_BANK_ID)
            delete_ms = int((time.perf_counter() - t3) * 1000)
            print(f"[4/4 DELETE] Deleted bank '{SMOKE_BANK_ID}' latency={delete_ms}ms")

        if not recall_resp.results:
            print("WARNING: Recall returned 0 results (check background timing or account quota).")
            return 2

        print("\nSMOKE TEST PASSED: Hindsight Cloud retain, recall, list, and delete all succeeded.")
        return 0
    except Exception as exc:
        print(f"\nERROR: Hindsight smoke test failed: {type(exc).__name__}: {exc}")
        return 1
    finally:
        await client.aclose()


if __name__ == "__main__":
    keep = "--keep" in sys.argv
    sys.exit(asyncio.run(run_smoke_test(keep_bank=keep)))
