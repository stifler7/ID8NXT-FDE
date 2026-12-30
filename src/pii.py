"""Deterministic PII detection and redaction before any downstream processing or model call."""

from __future__ import annotations

import re
from dataclasses import dataclass

# 12-digit Aadhaar-format number: e.g. synthetic "0000 0000 0001", "0000-0000-0001", or "000000000001"
_AADHAAR_RE = re.compile(r"(?<!\d)(\d{4}[\s\-]?\d{4}[\s\-]?\d{4})(?!\d)")

# Indian mobile phone number: optional +91 / 91 prefix followed by 10 digits starting with 6-9 (e.g. synthetic "+91 99999 00001")
_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?91[\s\-]?)?([6-9]\d{4}[\s\-]?\d{5})(?!\d)"
)


@dataclass(frozen=True)
class RedactionResult:
    redacted_text: str
    pii_types: tuple[str, ...]
    counts: dict[str, int]

    @property
    def has_pii(self) -> bool:
        return bool(self.pii_types)


def redact_pii(text: str) -> RedactionResult:
    """Mask Aadhaar numbers and Indian mobile numbers without logging raw values."""
    counts: dict[str, int] = {}

    def _mask_aadhaar(match: re.Match[str]) -> str:
        digits = re.sub(r"\D", "", match.group(1))
        if len(digits) != 12:
            return match.group(0)
        counts["aadhaar"] = counts.get("aadhaar", 0) + 1
        return "[REDACTED_AADHAAR]"

    # Run phone redaction first when explicit +91 prefix is present so "+91 99999 00001"
    # is never misread as a 12-digit Aadhaar number.
    def _mask_phone(match: re.Match[str]) -> str:
        counts["phone"] = counts.get("phone", 0) + 1
        return "[REDACTED_PHONE]"

    # Step 1: explicit +91 / 91-prefixed Indian phone numbers
    explicit_phone_re = re.compile(
        r"(?<!\d)\+?91[\s\-]?([6-9]\d{4}[\s\-]?\d{5})(?!\d)"
    )
    redacted = explicit_phone_re.sub(_mask_phone, text)

    # Step 2: 12-digit Aadhaar numbers
    redacted = _AADHAAR_RE.sub(_mask_aadhaar, redacted)

    # Step 3: standalone 10-digit Indian mobile numbers
    redacted = _PHONE_RE.sub(_mask_phone, redacted)

    return RedactionResult(
        redacted_text=redacted,
        pii_types=tuple(sorted(counts.keys())),
        counts=counts,
    )
