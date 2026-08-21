"""Best-effort minimization for sensitive text stored by the demo."""

from copy import deepcopy
import re
from typing import Any


_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED SSN]"),
    (re.compile(r"\b(?:\d[ -]*?){13,19}\b"), "[REDACTED CARD NUMBER]"),
    (re.compile(r"\b(?:password|passcode|pin)\s*(?:is|:|=)\s*\S+", re.I), "[REDACTED SECRET]"),
)


def redact_sensitive_text(value: str) -> str:
    """Remove a narrow set of high-risk values before persistence."""
    result = value
    for pattern, replacement in _PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def _redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact_sensitive_text(value)
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _redact_value(item) for key, item in value.items()}
    return value


def minimize_assessment_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a deep copy with sensitive patterns removed from every text field."""
    return _redact_value(deepcopy(payload))
