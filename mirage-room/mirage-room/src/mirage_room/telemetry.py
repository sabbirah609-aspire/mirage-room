"""Privacy-preserving request telemetry, stored as JSON Lines."""

from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from collections import OrderedDict, deque
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl

from .config import Settings
from .redaction import redact

# Only these header VALUES are kept (redacted). Cookie, Authorization etc. never are.
SAFE_HEADERS = ("user-agent", "accept", "content-type")


class SessionTracker:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._sessions: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def session_id(self, client_ip: str, user_agent: str) -> str:
        """Keyed pseudonym. The address itself is never stored."""
        raw = f"{client_ip}|{user_agent}".encode()
        return hmac.new(self.settings.secret, raw, hashlib.sha256).hexdigest()[:12]

    def hit(self, session_id: str) -> tuple[float | None, int]:
        """Record a request; return (ms since previous, requests in last 60 s)."""
        now = time.monotonic()
        limit = self.settings.rate_limit_per_minute
        with self._lock:
            times = self._sessions.setdefault(session_id, deque(maxlen=limit + 1))
            self._sessions.move_to_end(session_id)
            while len(self._sessions) > self.settings.max_sessions:
                self._sessions.popitem(last=False)
            gap = round((now - times[-1]) * 1000, 1) if times else None
            while times and now - times[0] > 60:
                times.popleft()
            times.append(now)
            return gap, len(times)


def summarise_headers(headers: list[tuple[str, str]]) -> dict:
    values = {k: redact(v, 120) for k, v in headers if k in SAFE_HEADERS}
    names = sorted({redact(k, 40) for k, _ in headers})[:40]
    return {"names": names, "values": values}


def summarise_payload(query: str, body: bytes, content_type: str) -> dict:
    """Describe a payload's shape without keeping its contents."""
    keys = [k for k, _ in parse_qsl(query, keep_blank_values=True)]
    if "x-www-form-urlencoded" in content_type:
        keys += [k for k, _ in parse_qsl(body.decode("utf-8", "replace"), keep_blank_values=True)]
    return {
        "param_names": sorted({redact(k, 40) for k in keys})[:20],
        "body_bytes": len(body),
    }


class EventLog:
    def __init__(self, path: Path, max_bytes: int):
        self.path = path
        self.max_bytes = max_bytes
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event: dict) -> None:
        event = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), **event}
        line = json.dumps(event, ensure_ascii=True) + "\n"
        with self._lock:
            # Keep one rotated file so a flood cannot fill the disk.
            if self.path.exists() and self.path.stat().st_size + len(line) > self.max_bytes:
                self.path.replace(self.path.with_suffix(".jsonl.1"))
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line)


def read_events(path: Path) -> list[dict]:
    if not path.exists():
        return []
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events
