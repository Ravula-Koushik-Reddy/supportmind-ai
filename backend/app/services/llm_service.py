"""Groq LLM wrapper with graceful function-calling error handling.

Handles:
- Reasoning token budget for openai/gpt-oss-120b (max_completion_tokens >= 2048)
- Malformed tool-call JSON and invalid tool names without crashing
- Plain-text JSON tool-call recovery (known quirk on qwen/qwen3-32b)
- Retry with corrective hint, then fallback model, then tool-free fallback
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from groq import AsyncGroq, BadRequestError

from app.config import settings
from app.services.tools import ALLOWED_TOOL_NAMES, TOOL_SCHEMAS, execute_tool

DEFAULT_MAX_COMPLETION_TOKENS = 2048
MAX_TOOL_ROUNDS = 2


@dataclass
class LLMResult:
    content: str
    model_used: str | None
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    fallback_used: bool = False
    error: str | None = None


def _try_parse_plaintext_tool_call(text: str | None) -> dict[str, Any] | None:
    """Detect when a model prints a tool call as raw JSON text instead of tool_calls."""
    if not text:
        return None
    stripped = text.strip()
    # Allow optional ```json ... ``` fence
    fenced = re.match(r"^```(?:json)?\s*(\{.*\})\s*```$", stripped, flags=re.DOTALL)
    candidate = fenced.group(1) if fenced else stripped
    if not (candidate.startswith("{") and candidate.endswith("}")):
        return None
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    name = parsed.get("name")
    args = parsed.get("arguments", {})
    if isinstance(name, str) and name in ALLOWED_TOOL_NAMES and isinstance(args, dict):
        return {"name": name, "arguments": args}
    return None


def _extract_assistant_payload(message: Any) -> dict[str, Any]:
    """Serialize assistant message cleanly (preserving reasoning fields when present)."""
    payload: dict[str, Any] = {"role": "assistant", "content": message.content or ""}
    reasoning = getattr(message, "reasoning", None)
    if reasoning:
        payload["reasoning"] = reasoning
    raw_calls = getattr(message, "tool_calls", None) or []
    if raw_calls:
        payload["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in raw_calls
        ]
    return payload


class GroqLLMService:
    def __init__(
        self,
        api_key: str | None = None,
        primary_model: str | None = None,
        fallback_model: str | None = None,
        client: Any | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.groq_api_key
        self.primary_model = primary_model or settings.groq_primary_model
        self.fallback_model = fallback_model or settings.groq_fallback_model
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.api_key or "your_" in self.api_key:
            raise ValueError("GROQ_API_KEY is missing or still a placeholder in backend/.env.")
        self._client = AsyncGroq(api_key=self.api_key, timeout=45.0)
        return self._client

    async def _run_with_model(
        self,
        model: str,
        messages: list[dict[str, Any]],
        use_tools: bool,
        tool_log: list[dict[str, Any]],
    ) -> str:
        client = self._get_client()
        working_messages = list(messages)

        for round_idx in range(MAX_TOOL_ROUNDS + 1):
            kwargs: dict[str, Any] = {
                "model": model,
                "messages": working_messages,
                "max_completion_tokens": DEFAULT_MAX_COMPLETION_TOKENS,
                "temperature": 0.3,
            }
            if use_tools and round_idx < MAX_TOOL_ROUNDS:
                kwargs["tools"] = TOOL_SCHEMAS
                kwargs["tool_choice"] = "auto"

            response = await client.chat.completions.create(**kwargs)
            choice = response.choices[0]
            msg = choice.message
            structured_calls = getattr(msg, "tool_calls", None) or []

            # Case 1: Model requested structured tool call(s)
            if structured_calls and use_tools and round_idx < MAX_TOOL_ROUNDS:
                working_messages.append(_extract_assistant_payload(msg))
                for tc in structured_calls:
                    name = tc.function.name
                    raw_args = tc.function.arguments
                    result, had_error = execute_tool(name, raw_args)
                    tool_log.append(
                        {
                            "tool": name,
                            "model": model,
                            "status": "error" if had_error else "ok",
                            "mode": "structured",
                            "result_preview": json.dumps(result)[:180],
                        }
                    )
                    working_messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": json.dumps(result),
                        }
                    )
                continue

            # Case 2: Plain-text JSON tool-call quirk (seen occasionally on qwen3-32b)
            recovered = (
                _try_parse_plaintext_tool_call(msg.content)
                if use_tools and round_idx < MAX_TOOL_ROUNDS
                else None
            )
            if recovered:
                result, had_error = execute_tool(recovered["name"], recovered["arguments"])
                tool_log.append(
                    {
                        "tool": recovered["name"],
                        "model": model,
                        "status": "error" if had_error else "recovered",
                        "mode": "plaintext_json_recovery",
                        "result_preview": json.dumps(result)[:180],
                    }
                )
                working_messages.append({"role": "assistant", "content": msg.content or ""})
                working_messages.append(
                    {
                        "role": "system",
                        "content": (
                            f"Tool '{recovered['name']}' returned: {json.dumps(result)}. "
                            "Now give a clear, helpful plain-text reply to the customer."
                        ),
                    }
                )
                continue

            text = (msg.content or "").strip()
            if not text:
                raise RuntimeError(f"Model '{model}' returned an empty response.")
            return text

        raise RuntimeError(f"Model '{model}' exceeded max tool-call rounds.")

    async def generate_reply(
        self,
        messages: list[dict[str, Any]],
        use_tools: bool = True,
    ) -> LLMResult:
        """Generate a support reply with retry, tool-error recovery, and model fallback."""
        tool_log: list[dict[str, Any]] = []
        attempts: list[tuple[str, bool, bool, str | None]] = [
            (self.primary_model, use_tools, False, None),
        ]
        if use_tools:
            # Retry primary once with explicit formatting guidance on tool failure
            attempts.append(
                (
                    self.primary_model,
                    True,
                    True,
                    "If calling a tool, use valid JSON matching the exact parameter schema.",
                )
            )
        if self.fallback_model and self.fallback_model != self.primary_model:
            attempts.append((self.fallback_model, use_tools, True, None))
            if use_tools:
                # Final graceful safety net: answer without tools so user is never blocked
                attempts.append(
                    (
                        self.fallback_model,
                        False,
                        True,
                        "Answer directly using the provided conversation and memory context without calling tools.",
                    )
                )

        last_error: str | None = None
        for model, tools_enabled, is_fallback, hint in attempts:
            attempt_messages = list(messages)
            if hint:
                attempt_messages.append({"role": "system", "content": hint})
            try:
                content = await self._run_with_model(
                    model=model,
                    messages=attempt_messages,
                    use_tools=tools_enabled,
                    tool_log=tool_log,
                )
                return LLMResult(
                    content=content,
                    model_used=model,
                    tool_calls=tool_log,
                    fallback_used=is_fallback,
                    error=None,
                )
            except BadRequestError as exc:
                last_error = f"BadRequestError ({model}): {exc}"
                tool_log.append(
                    {
                        "tool": "llm_call",
                        "model": model,
                        "status": "error",
                        "mode": "bad_request_retry",
                        "result_preview": str(exc)[:180],
                    }
                )
            except Exception as exc:
                last_error = f"{type(exc).__name__} ({model}): {exc}"
                tool_log.append(
                    {
                        "tool": "llm_call",
                        "model": model,
                        "status": "error",
                        "mode": "fallback_triggered",
                        "result_preview": str(exc)[:180],
                    }
                )

        return LLMResult(
            content="I encountered a temporary language-model error and could not complete this reply. Please retry in a moment.",
            model_used=None,
            tool_calls=tool_log,
            fallback_used=True,
            error=last_error or "Unknown LLM error.",
        )
