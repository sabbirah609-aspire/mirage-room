"""Runtime configuration, read from environment variables."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path


def _flag(name: str) -> bool:
    return os.getenv(name, "0").strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8080
    lab_mode: bool = False
    in_container: bool = False
    data_dir: Path = Path("data")
    allowed_hosts: tuple[str, ...] = ("127.0.0.1", "localhost", "::1")
    # Ephemeral by default: session IDs and tokens cannot be linked across restarts.
    secret: bytes = field(default_factory=lambda: secrets.token_bytes(32))
    llm_url: str = ""
    llm_model: str = "llama3.2:1b"
    llm_timeout: float = 4.0
    max_body_bytes: int = 8192
    rate_limit_per_minute: int = 120
    max_sessions: int = 2000
    max_log_bytes: int = 10_000_000

    @property
    def log_path(self) -> Path:
        return self.data_dir / "events.jsonl"

    @classmethod
    def from_env(cls) -> "Settings":
        extra = tuple(
            h.strip().lower()
            for h in os.getenv("MIRAGE_ALLOWED_HOSTS", "").split(",")
            if h.strip()
        )
        return cls(
            host=os.getenv("MIRAGE_HOST", "127.0.0.1"),
            port=int(os.getenv("MIRAGE_PORT", "8080")),
            lab_mode=_flag("MIRAGE_LAB_MODE"),
            in_container=_flag("MIRAGE_IN_CONTAINER"),
            data_dir=Path(os.getenv("MIRAGE_DATA_DIR", "data")),
            allowed_hosts=cls.allowed_hosts + extra,
            llm_url=os.getenv("MIRAGE_LLM_URL", ""),
            llm_model=os.getenv("MIRAGE_LLM_MODEL", "llama3.2:1b"),
        )
