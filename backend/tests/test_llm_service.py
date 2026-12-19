"""Phase 4 unit tests for tool execution and Groq error recovery (0 API credits)."""

import asyncio
from types import SimpleNamespace

from app.services.llm_service import GroqLLMService
from app.services.tools import execute_tool


def _make_response(content: str | None = None, tool_calls: list | None = None):
    msg = SimpleNamespace(content=content, tool_calls=tool_calls or [], reasoning=None)
    choice = SimpleNamespace(message=msg)
    return SimpleNamespace(choices=[choice])


def _make_tool_call(call_id: str, name: str, arguments: str):
    fn = SimpleNamespace(name=name, arguments=arguments)
    return SimpleNamespace(id=call_id, function=fn)


class _FakeCompletions:
    def __init__(self, handler):
        self._handler = handler

    async def create(self, **kwargs):
        return await self._handler(**kwargs)


class _FakeGroqClient:
    def __init__(self, handler):
        self.chat = SimpleNamespace(completions=_FakeCompletions(handler))


def test_execute_tool_handles_invalid_json_and_unknown_name() -> None:
    res, err = execute_tool("lookup_order_status", "{bad json")
    assert err is True
    assert "Invalid JSON" in res["error"]

    res2, err2 = execute_tool("drop_database", "{}")
    assert err2 is True
    assert "Unknown tool" in res2["error"]

    res3, err3 = execute_tool("lookup_order_status", '{"invoice_id": "INV-2026-5018"}')
    assert err3 is False
    assert res3["simulated"] is True
    assert res3["last_error"] == "ERR_3DS_TIMEOUT"

    invalid_region, region_error = execute_tool(
        "check_payment_gateway_status", '{"region": "XYZ"}'
    )
    assert region_error is True
    assert "Unsupported region 'XYZ'" in invalid_region["error"]
    assert "GLOBAL" in invalid_region["error"]

    default_region, default_error = execute_tool("check_payment_gateway_status", "{}")
    assert default_error is False
    assert default_region["region"] == "IN"

    lowercase_region, lowercase_error = execute_tool(
        "check_payment_gateway_status", '{"region": "us"}'
    )
    assert lowercase_error is False
    assert lowercase_region["region"] == "US"


def test_structured_tool_call_roundtrip() -> None:
    calls = []

    async def handler(**kwargs):
        calls.append(kwargs)
        assert kwargs["max_completion_tokens"] >= 2048
        if len(calls) == 1:
            tc = _make_tool_call("call_1", "lookup_order_status", '{"invoice_id":"INV-2026-5018"}')
            return _make_response(content=None, tool_calls=[tc])
        return _make_response(content="Invoice INV-2026-5018 is pending 3DS (ERR_3DS_TIMEOUT).")

    service = GroqLLMService(
        api_key="fake",
        primary_model="openai/gpt-oss-120b",
        fallback_model="qwen/qwen3-32b",
        client=_FakeGroqClient(handler),
    )
    result = asyncio.run(service.generate_reply([{"role": "user", "content": "Check INV-2026-5018"}]))
    assert result.error is None
    assert result.fallback_used is False
    assert "ERR_3DS_TIMEOUT" in result.content
    assert result.tool_calls[0]["status"] == "ok"


def test_plaintext_json_tool_call_recovery() -> None:
    step = {"n": 0}

    async def handler(**kwargs):
        step["n"] += 1
        if step["n"] == 1:
            return _make_response(
                content='{"name": "check_payment_gateway_status", "arguments": {"region": "IN"}}'
            )
        return _make_response(content="IN gateway is operational with a VPN 3DS advisory.")

    service = GroqLLMService(
        api_key="fake",
        primary_model="qwen/qwen3-32b",
        fallback_model="qwen/qwen3-32b",
        client=_FakeGroqClient(handler),
    )
    result = asyncio.run(service.generate_reply([{"role": "user", "content": "Is IN gateway up?"}]))
    assert result.error is None
    assert result.tool_calls[0]["mode"] == "plaintext_json_recovery"
    assert "advisory" in result.content.lower()


def test_fallback_model_used_when_primary_fails() -> None:
    async def handler(**kwargs):
        if kwargs["model"] == "openai/gpt-oss-120b":
            raise RuntimeError("tool_use_failed simulated")
        return _make_response(content="Fallback model handled the reply cleanly.")

    service = GroqLLMService(
        api_key="fake",
        primary_model="openai/gpt-oss-120b",
        fallback_model="qwen/qwen3-32b",
        client=_FakeGroqClient(handler),
    )
    result = asyncio.run(service.generate_reply([{"role": "user", "content": "Help me"}]))
    assert result.error is None
    assert result.fallback_used is True
    assert result.model_used == "qwen/qwen3-32b"
    assert "Fallback model" in result.content


def test_total_outage_returns_graceful_error() -> None:
    async def handler(**kwargs):
        raise RuntimeError("network down")

    service = GroqLLMService(
        api_key="fake",
        primary_model="openai/gpt-oss-120b",
        fallback_model="qwen/qwen3-32b",
        client=_FakeGroqClient(handler),
    )
    result = asyncio.run(service.generate_reply([{"role": "user", "content": "Hello"}]))
    assert result.error is not None
    assert result.fallback_used is True
    assert "temporary language-model error" in result.content.lower()
