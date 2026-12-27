"""Synthetic canary tokens. They grant access to nothing, anywhere."""

from __future__ import annotations

import hashlib
import hmac
import re

PREFIX = "CANARY-NOT-A-SECRET"
TOKEN_RE = re.compile(PREFIX + r"-([a-z]{2,12})-([0-9a-f]{16})")


class HoneytokenVault:
    """Issues one token per (session, kind) and recognises them if replayed."""

    def __init__(self, secret: bytes, max_tokens: int = 10_000):
        self._secret = secret
        self._max = max_tokens
        self._issued: dict[str, str] = {}  # token -> session it was issued to

    def issue(self, session_id: str, kind: str) -> str:
        digest = hmac.new(self._secret, f"{session_id}:{kind}".encode(), hashlib.sha256)
        token = f"{PREFIX}-{kind}-{digest.hexdigest()[:16]}"
        if len(self._issued) < self._max:
            self._issued.setdefault(token, session_id)
        return token

    def find_replayed(self, text: str) -> list[dict[str, str]]:
        hits = []
        for token in sorted({m.group(0) for m in TOKEN_RE.finditer(text)}):
            origin = self._issued.get(token)
            if origin:  # ignore look-alikes we never issued
                hits.append({"token": token, "issued_to": origin})
        return hits
