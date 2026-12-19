"""PII redaction and low-signal message filtering before Hindsight retain.

Ensures card numbers, CVVs, passwords, OTPs, API tokens, and government IDs
never leave the backend into persistent memory.
"""

from __future__ import annotations

import re

_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
_CVV_RE = re.compile(r"\b(?:cvv|cvc)\s*[:=#-]?\s*\d{3,4}\b", flags=re.IGNORECASE)
_SECRET_KV_RE = re.compile(
    r"\b(password|passwd|pwd|otp|pin|passcode|secret)\s*(?:is|=|:)\s*([^\s,;]+)",
    flags=re.IGNORECASE,
)
_TOKEN_RE = re.compile(
    r"\b(?:sk|gsk|hsk|pk_live|sk_live)_[A-Za-z0-9_\-]{8,}\b|Bearer\s+[A-Za-z0-9._\-]{10,}",
    flags=re.IGNORECASE,
)
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_AADHAAR_RE = re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

_LOW_SIGNAL_PHRASES = {
    "hi",
    "hello",
    "hey",
    "ok",
    "okay",
    "k",
    "thanks",
    "thank you",
    "thanks a lot",
    "thanks so much",
    "thank you so much",
    "thx",
    "got it",
    "got it thanks",
    "cool",
    "great",
    "awesome",
    "nice",
    "bye",
    "goodbye",
    "sure",
    "yes",
    "no",
}


def redact_sensitive_text(text: str) -> tuple[str, bool, list[str]]:
    """Replace sensitive secrets/PII with safe placeholders.

    Returns (redacted_text, was_redacted, matched_categories).
    """
    categories: list[str] = []
    out = text

    def _sub(pattern: re.Pattern[str], replacement: str, label: str) -> None:
        nonlocal out
        new_out, count = pattern.subn(replacement, out)
        if count > 0:
            out = new_out
            if label not in categories:
                categories.append(label)

    # Run specific patterns before broader matchers.
    # Run 13-19 digit card check BEFORE 12-digit Aadhaar check so cards aren't partially matched.
    _sub(_TOKEN_RE, "[REDACTED_TOKEN]", "token")
    _sub(_CVV_RE, "[REDACTED_CVV]", "cvv")
    _sub(_SECRET_KV_RE, r"\1: [REDACTED_SECRET]", "secret")
    _sub(_CARD_RE, "[REDACTED_CARD]", "card")
    _sub(_SSN_RE, "[REDACTED_ID]", "id")
    _sub(_AADHAAR_RE, "[REDACTED_ID]", "id")
    _sub(_PAN_RE, "[REDACTED_ID]", "id")

    return out, bool(categories), categories


def is_low_signal_message(text: str) -> bool:
    """Return True for greetings/acks that shouldn't consume retain credits."""
    cleaned = re.sub(r"[^a-z0-9\s]", "", text.strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return True
    if cleaned in _LOW_SIGNAL_PHRASES:
        return True
    # Very short non-technical messages with no digits or error markers
    if len(cleaned) < 12 and not any(ch.isdigit() for ch in cleaned):
        return True
    return False
