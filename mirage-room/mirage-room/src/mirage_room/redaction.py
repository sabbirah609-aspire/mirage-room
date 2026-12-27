"""Data minimisation: scrub likely personal data before anything is stored.

Best effort only. Pattern matching cannot recognise every kind of personal data.
"""

from __future__ import annotations

import re

_RULES = (
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
    (re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]+"), "[jwt]"),
    (re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])"), "[ip]"),
    (re.compile(r"(?<![0-9a-fA-F])\+?\d(?:[ -]?\d){7,}(?![0-9a-fA-F])"), "[number]"),
)
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]")


def redact(text: str, limit: int = 200) -> str:
    text = _CONTROL.sub(" ", text[: limit * 2])
    for pattern, replacement in _RULES:
        text = pattern.sub(replacement, text)
    return text[:limit]
