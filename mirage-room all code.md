# mirage-room: all files

## .dockerignore

````
.git
.venv
data
__pycache__
.pytest_cache
.env
````

## .env.example

````
# Copy values into your shell or a .env file (read by docker compose).
# Leave empty for the offline, rule-based persona.
MIRAGE_LLM_URL=
# With the compose "llm" profile: MIRAGE_LLM_URL=http://ollama:11434
````

## .github/workflows/ci.yml

````yaml
name: ci
on: [push, pull_request]
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - run: pip install -e ".[dev]"
      - run: pytest -q
````

## .gitignore

````
__pycache__/
*.py[cod]
.pytest_cache/
.venv/
venv/
*.egg-info/
build/
dist/
.env
data/
*.jsonl
*.jsonl.1
incident-*.md
.DS_Store
.vscode/
.idea/
````

## Dockerfile

````
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 mirage \
    && mkdir -p /app/data && chown mirage /app/data
USER mirage
ENV MIRAGE_HOST=0.0.0.0 MIRAGE_IN_CONTAINER=1 MIRAGE_DATA_DIR=/app/data
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"
CMD ["mirage-room", "serve"]
````

## LICENSE

````
MIT License

Copyright (c) 2026 mirage-room contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
````

## README.md

````markdown
# mirage-room

A small, **defensive** deception workspace: fake admin backups, fake keys and fake
config files, all seeded with harmless canary tokens. It records *how* a client
behaves, tags that behaviour ATT&CK-style, and writes a Markdown incident brief.

It is a learning and portfolio project for **localhost or an isolated lab**.
It is not a production honeypot and not an offensive tool.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q
mirage-room serve                                   # http://127.0.0.1:8080
```

In a second terminal:

```bash
curl http://127.0.0.1:8080/robots.txt
curl http://127.0.0.1:8080/api/v1/keys-decoy
curl http://127.0.0.1:8080/.env
mirage-room report -o incident-brief.md
```

Copy a `CANARY-NOT-A-SECRET-...` value into an `Authorization` header and run the
report again: the replay is flagged.

### Docker

```bash
docker compose up --build
docker compose exec mirage mirage-room report
```

### Optional local AI persona

```bash
MIRAGE_LLM_URL=http://ollama:11434 docker compose --profile llm up --build -d
docker compose exec ollama ollama pull llama3.2:1b
docker compose restart mirage
```

Without a model, or if it fails, built-in rules are used. The model only writes one
cosmetic sentence per resource type. It never sees request data, and its output is
length- and character-checked.

## Decoys

| Route | Pretends to be |
|---|---|
| `/` , `POST /login` | Sign-in page that always refuses |
| `/admin-backup` | Backup listing and a fake SQL dump |
| `/api/v1/keys-decoy` | API key store |
| `/.env`, `/config.yaml`, `/wp-config.php.bak` | Leaked config files |
| `/.git/config` | Exposed repository metadata |

## How it works

```
request -> lab-only + Host check -> rate limit -> size cap
        -> decoy + persona -> redacted JSONL event -> offline report
```

## What is (and is not) logged

| Stored | Not stored |
|---|---|
| Time, method, redacted path, status | IP addresses |
| Header names; redacted User-Agent, Accept, Content-Type | Cookie and Authorization values |
| Parameter names, body size, pattern labels | Parameter values, request bodies, passwords |
| Keyed session hash, timing, canary tokens we issued | Names, accounts, location |

Redaction is **best effort**: a name typed into a URL path or User-Agent can slip
through. Treat `data/` as sensitive and delete it when you finish.

## Safety guardrails

- Binds to `127.0.0.1` by default; public addresses are always refused.
- A private lab address needs `MIRAGE_LAB_MODE=1`, and its name or IP must be in
  `MIRAGE_ALLOWED_HOSTS`.
- Non-private clients get 403, even if started directly with another server.
- No scanning, callbacks, exploit payloads or hack-back. The only optional outbound
  call goes to a local model server.
- Body cap, rate limit, session cap and log rotation.

A reverse proxy or tunnel makes every visitor look local and **defeats the client
check**. Do not put one in front of this.

## Honeypot reality vs. Hollywood

| Myth | Reality |
|---|---|
| "We traced the hacker to their house." | A source address is often a VPN, Tor exit, NAT gateway or someone else's compromised machine. |
| "The honeytoken reveals who they are." | It shows that a planted value was used. That is a strong alert, not an identity. |
| "Attackers can't tell it's fake." | Low-interaction decoys are easy to fingerprint. This one even labels itself. |
| "Hack them back." | Accessing systems without permission is generally illegal, and may hit an innocent victim. |
| "A honeypot blocks attacks." | It detects and informs. It does not replace patching, MFA or monitoring. |
| "The AI understands the attacker." | Tags here are pattern matches, with false positives and false negatives. |

Attribution needs corroborating evidence and legal authority. Leave it to incident
responders and law enforcement.

## Other limits

- This decoy announces itself as synthetic, which suits demos, not real deception.
- Sessions split if the User-Agent changes, and merge behind shared addresses
  (including Docker's bridge, where clients appear as one gateway).
- Session IDs and token recognition reset on restart.
- Rate-limited requests are not logged, so counts are a lower bound during floods.
- ATT&CK IDs are approximate learning aids.

## Ideas for contributions

More decoys, Sigma-style rule export, a local read-only dashboard.

## License

MIT
````

## SECURITY.md

````markdown
# Security and acceptable use

- Run only on systems and networks you own or are authorised to test.
- Never expose this project to the internet or a production network.
- Do not add exploit payloads, scanners, or any form of hack-back.
- Never replace canary values with real credentials.

To report a vulnerability, use GitHub's private vulnerability reporting on this
repository. Please do not open a public issue.
````

## docker-compose.yml

````yaml
services:
  mirage:
    build: .
    ports:
      - "127.0.0.1:8080:8080" # loopback only. Do not remove the 127.0.0.1 prefix.
    environment:
      MIRAGE_LLM_URL: "${MIRAGE_LLM_URL:-}"
    volumes:
      - mirage-data:/app/data
    read_only: true
    tmpfs: [/tmp]
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    mem_limit: 256m
    pids_limit: 100

  ollama: # optional: docker compose --profile llm up
    image: ollama/ollama:latest
    profiles: [llm]
    volumes:
      - ollama-models:/root/.ollama

volumes:
  mirage-data:
  ollama-models:
````

## docs/sample_incident_brief.md

````markdown
# mirage-room incident brief

Generated: 2026-12-27T17:11:44+00:00

## Summary

- Severity (heuristic): **HIGH - a canary token was sent back to the decoy**
- Window: 2026-12-27T17:11:44.405+00:00 to 2026-12-27T17:11:44.439+00:00
- Requests: 4
- Sessions: 2
- Canary replays: 1

## Techniques (ATT&CK-style, heuristic)

| ID | Name | Hits |
|---|---|---|
| T1552.001 | Unsecured Credentials: Credentials In Files | 2 |
| T1078 | Valid Accounts (canary replay) | 1 |
| T1190 | Exploit Public-Facing Application | 1 |
| T1595 | Active Scanning | 1 |

## Canary replays

- 2026-12-27T17:11:44.428+00:00: session `b6e7c8902cce` sent a token issued to `b6e7c8902cce`

## Sessions

### Session `b6e7c8902cce`

- User-Agent: curl/8.5.0
- Requests: 3
- Patterns: none

| Time (UTC) | Method | Path | Status | Tags |
|---|---|---|---|---|
| 17:11:44.405 | GET | /robots.txt | 200 | - |
| 17:11:44.418 | GET | /api/v1/keys-decoy | 200 | T1552.001 |
| 17:11:44.428 | GET | /admin-backup | 200 | T1078, T1552.001 |

### Session `caba238aa3b5`

- User-Agent: gobuster/3
- Requests: 1
- Patterns: sql-injection

| Time (UTC) | Method | Path | Status | Tags |
|---|---|---|---|---|
| 17:11:44.439 | GET | /search | 404 | T1190, T1595 |

## Suggested defensive actions

1. Check real systems' logs for the same paths and time window.
2. Confirm no real .env, backup or .git files are web-accessible.
3. Apply rate limiting and MFA to real login endpoints.
4. If this decoy was reached unexpectedly, review lab network exposure.

## Limits of this brief

- It does not identify or locate anyone, and must not be used for attribution.
- Tags come from simple patterns and can be wrong in both directions.
- A session is a keyed hash of address and User-Agent, not a person.
````

## pyproject.toml

````toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "mirage-room"
version = "0.1.0"
description = "Defensive, lab-only deception workspace (honeypot) with telemetry and incident briefs"
readme = "README.md"
license = { file = "LICENSE" }
requires-python = ">=3.10"
dependencies = ["fastapi>=0.110", "uvicorn>=0.29"]

[project.optional-dependencies]
dev = ["pytest>=8", "httpx>=0.27"]

[project.scripts]
mirage-room = "mirage_room.__main__:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src", "tests"]
````

## requirements-dev.txt

````
-r requirements.txt
pytest>=8
httpx>=0.27
````

## requirements.txt

````
fastapi>=0.110
uvicorn>=0.29
````

## src/mirage_room/__init__.py

````python
"""mirage-room: a defensive, lab-only, low-interaction deception workspace."""

__version__ = "0.1.0"
````

## src/mirage_room/__main__.py

````python
"""CLI: `mirage-room serve` and `mirage-room report`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Settings
from .guardrails import GuardrailViolation, check_bind
from .report import build_brief
from .telemetry import read_events


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mirage-room")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("serve", help="run the decoy (localhost by default)")
    report = sub.add_parser("report", help="write a Markdown incident brief")
    report.add_argument("-o", "--output", type=Path, help="file to write (default: stdout)")
    args = parser.parse_args(argv)
    settings = Settings.from_env()

    if args.command == "report":
        brief = build_brief(read_events(settings.log_path))
        if args.output:
            args.output.write_text(brief, encoding="utf-8")
        else:
            print(brief)
        return 0

    try:
        check_bind(settings)
        import uvicorn

        from .app import create_app

        app = create_app(settings)
    except GuardrailViolation as error:
        print(f"SAFETY: {error}", file=sys.stderr)
        return 2
    uvicorn.run(app, host=settings.host, port=settings.port, proxy_headers=False,
                server_header=False, access_log=False)  # access logs would record IPs
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
````

## src/mirage_room/app.py

````python
"""FastAPI application: one guarded catch-all that serves decoys and records events.

There is deliberately no admin or telemetry API. Operators read the log with the CLI.
"""

from __future__ import annotations

import time

from fastapi import FastAPI, Request, Response
from starlette.concurrency import run_in_threadpool

from . import __version__, decoys
from .config import Settings
from .guardrails import host_header_allowed, is_lab_address
from .honeytokens import HoneytokenVault
from .persona import PersonaEngine
from .redaction import redact
from .tagger import match_patterns, tag_event
from .telemetry import EventLog, SessionTracker, summarise_headers, summarise_payload

METHODS = ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]


async def read_capped(request: Request, limit: int) -> tuple[bytes, bool]:
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            return bytes(body[:limit]), True
    return bytes(body), False


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    vault = HoneytokenVault(settings.secret)
    persona = PersonaEngine(settings)
    tracker = SessionTracker(settings)
    limiter = SessionTracker(settings)  # by address, so rotating User-Agents cannot evade it
    log = EventLog(settings.log_path, settings.max_log_bytes)
    app = FastAPI(title="demo", version=__version__, docs_url=None, redoc_url=None,
                  openapi_url=None)

    @app.api_route("/{full_path:path}", methods=METHODS)
    async def decoy(request: Request, full_path: str) -> Response:
        started = time.perf_counter()
        client = request.client.host if request.client else ""
        # X-Forwarded-For is ignored on purpose: it is trivially spoofed.
        if not is_lab_address(client) or not host_header_allowed(
            request.headers.get("host", ""), settings
        ):
            return Response("forbidden", status_code=403)

        path = request.url.path
        if path == "/healthz":
            return Response("ok")

        user_agent = request.headers.get("user-agent", "")
        session = tracker.session_id(client, user_agent)
        gap_ms, _ = tracker.hit(session)
        _, recent = limiter.hit(tracker.session_id(client, ""))
        if recent > settings.rate_limit_per_minute:
            return Response("slow down", status_code=429, headers={"Retry-After": "60"})

        body, too_large = await read_capped(request, settings.max_body_bytes)
        query = request.url.query
        header_items = list(request.headers.items())
        inspected = "\n".join(
            [path, query, body.decode("utf-8", "replace"), *(v for _, v in header_items)]
        )[:20_000]

        replayed = vault.find_replayed(inspected)
        patterns = match_patterns(inspected)

        if too_large:
            result = decoys.Decoy("unknown", 413, "payload too large")
        else:
            result = decoys.resolve(request.method, path,
                                    lambda kind: vault.issue(session, kind))
            result = await run_in_threadpool(persona.dress, result)

        log.write({
            "session": session,
            "method": request.method[:10],
            "path": redact(path),
            "category": result.category,
            "status": result.status,
            "headers": summarise_headers(header_items),
            "payload": summarise_payload(query, body, request.headers.get("content-type", "")),
            "patterns": patterns,
            "tags": tag_event(result.category, request.method, patterns, user_agent,
                              bool(replayed)),
            "replayed": replayed,
            "gap_ms": gap_ms,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        })
        headers = {**result.headers, "X-Canary": "synthetic-data", "Cache-Control": "no-store"}
        return Response(result.body, status_code=result.status, headers=headers,
                        media_type=result.content_type)

    return app
````

## src/mirage_room/config.py

````python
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
````

## src/mirage_room/decoys.py

````python
"""Fake resources. Everything here is invented; nothing is read from disk."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Decoy:
    category: str
    status: int
    body: str
    content_type: str = "text/plain"
    headers: dict[str, str] = field(default_factory=dict)


Issue = Callable[[str], str]  # kind -> canary token
BANNER = "CANARY / SYNTHETIC DATA - mirage-room decoy. Nothing here is real."


def _json(category: str, status: int, data: dict) -> Decoy:
    return Decoy(category, status, json.dumps({"_notice": BANNER, **data}), "application/json")


def _index(issue: Issue) -> Decoy:
    html = (
        f"<!doctype html><!-- {BANNER} --><title>Acme Demo Workspace</title>"
        "<h1>Acme Demo Workspace</h1><p>Internal use (fictional).</p>"
        '<form method="post" action="/login"><input name="user" placeholder="user">'
        '<input name="password" type="password"><button>Sign in</button></form>'
    )
    return Decoy("index", 200, html, "text/html")


def _robots(issue: Issue) -> Decoy:
    return Decoy(
        "robots",
        200,
        "User-agent: *\nDisallow: /admin-backup\nDisallow: /api/v1/keys-decoy\n",
    )


def _backup_list(issue: Issue) -> Decoy:
    return _json(
        "backup",
        200,
        {"backups": [{"name": "db-demo-01.sql", "size": 48211}, {"name": "users-demo.csv", "size": 913}]},
    )


def _backup_file(issue: Issue) -> Decoy:
    return Decoy(
        "backup",
        200,
        f"-- {BANNER}\n-- restore key: {issue('backup')}\n"
        "CREATE TABLE demo_widgets (id INT, label TEXT);\n"
        "INSERT INTO demo_widgets VALUES (1, 'placeholder');\n",
    )


def _keys(issue: Issue) -> Decoy:
    return _json(
        "keys",
        200,
        {"keys": [{"id": "demo-reporting", "scope": "read", "value": issue("apikey")}]},
    )


def _env(issue: Issue) -> Decoy:
    return Decoy(
        "config",
        200,
        f"# {BANNER}\nAPP_ENV=demo\nDB_HOST=db.invalid\n"
        f"DB_PASSWORD={issue('dbpass')}\nAPI_TOKEN={issue('apitoken')}\n",
    )


def _yaml(issue: Issue) -> Decoy:
    return Decoy(
        "config",
        200,
        f"# {BANNER}\nservice: demo-workspace\nupstream: http://api.invalid\n"
        f"service_token: {issue('service')}\n",
        "application/yaml",
    )


def _wp(issue: Issue) -> Decoy:
    return Decoy(
        "config",
        200,
        f"<?php // {BANNER}\ndefine('DB_HOST', 'db.invalid');\n"
        f"define('DB_PASSWORD', '{issue('wpdb')}');\n",
    )


def _git(issue: Issue) -> Decoy:
    return Decoy(
        "vcs",
        200,
        f"# {BANNER}\n[core]\n\tbare = false\n[remote \"origin\"]\n"
        "\turl = https://git.invalid/acme/demo.git\n",
    )


ROUTES: dict[tuple[str, str], Callable[[Issue], Decoy]] = {
    ("GET", "/"): _index,
    ("GET", "/robots.txt"): _robots,
    ("GET", "/admin-backup"): _backup_list,
    ("GET", "/admin-backup/db-demo-01.sql"): _backup_file,
    ("GET", "/api/v1/keys-decoy"): _keys,
    ("GET", "/.env"): _env,
    ("GET", "/config.yaml"): _yaml,
    ("GET", "/wp-config.php.bak"): _wp,
    ("GET", "/.git/config"): _git,
}


def resolve(method: str, path: str, issue: Issue) -> Decoy:
    method = "GET" if method == "HEAD" else method
    if method == "POST" and path == "/login":
        # Never accepts a login, and never reads or stores the submitted values.
        return _json("login", 401, {"error": "invalid credentials"})
    handler = ROUTES.get((method, path.rstrip("/") or "/"))
    if handler:
        return handler(issue)
    return _json("unknown", 404, {"error": "not found"})
````

## src/mirage_room/guardrails.py

````python
"""Safety guardrails: where the decoy may listen, who may talk to it, what it may call."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from .config import Settings

LAB_NETWORKS = tuple(
    ipaddress.ip_network(n)
    for n in (
        "127.0.0.0/8",
        "::1/128",
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "fc00::/7",
    )
)


class GuardrailViolation(RuntimeError):
    """Raised when a configuration would be unsafe."""


def _parse_ip(value: str):
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return None
    mapped = getattr(ip, "ipv4_mapped", None)
    return mapped or ip


def is_lab_address(value: str) -> bool:
    ip = _parse_ip(value)
    return ip is not None and any(ip in net for net in LAB_NETWORKS)


def check_bind(settings: Settings) -> None:
    """Refuse to listen anywhere that could be reached from the public internet."""
    host = settings.host
    ip = _parse_ip(host)
    if host == "localhost" or (ip is not None and ip.is_loopback):
        return
    if host == "0.0.0.0" and settings.in_container:
        return  # docker-compose publishes the port on 127.0.0.1 only
    if settings.lab_mode and is_lab_address(host):
        return
    raise GuardrailViolation(
        f"Refusing to bind to {host!r}. Use 127.0.0.1, or set MIRAGE_LAB_MODE=1 "
        "with a specific private lab address."
    )


def host_header_allowed(header: str, settings: Settings) -> bool:
    """Block DNS-rebinding: only expected Host header values are served."""
    try:
        name = urlsplit(f"//{header}").hostname
    except ValueError:
        return False
    return name is not None and name in settings.allowed_hosts


def check_llm_url(url: str) -> None:
    """The only permitted outbound call is to a local model server."""
    parts = urlsplit(url)
    ip = _parse_ip(parts.hostname or "")
    local = parts.hostname in {"localhost", "ollama"} or (ip is not None and ip.is_loopback)
    if parts.scheme != "http" or not local or parts.username or parts.password:
        raise GuardrailViolation("MIRAGE_LLM_URL must be http:// on localhost or 'ollama'.")
````

## src/mirage_room/honeytokens.py

````python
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
````

## src/mirage_room/persona.py

````python
"""Persona engine: makes decoy responses feel lived-in.

Rules are the default and the fallback. An optional local model may supply one
cosmetic sentence. Attacker-controlled input is NEVER sent to the model, so
there is no path for prompt injection from a request.
"""

from __future__ import annotations

import json
import re
import urllib.request

from .config import Settings
from .decoys import Decoy
from .guardrails import check_llm_url

RULE_NOTES = {
    "backup": "Nightly snapshot rotation is handled by the ops-demo job.",
    "keys": "Legacy reporting key, scheduled for rotation.",
    "config": "Loaded at boot by the demo service.",
    "login": "Sign-in is temporarily limited. Contact the demo helpdesk.",
    "unknown": "The resource may have moved.",
}
_SAFE_NOTE = re.compile(r"^[A-Za-z0-9 ,.'()-]{10,140}$")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class PersonaEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._cache: dict[str, str] = {}
        if settings.llm_url:
            check_llm_url(settings.llm_url)

    def _ask_model(self, category: str) -> str | None:
        prompt = (
            "Write one short, dull sentence an internal IT system might show about "
            f"a '{category}' resource. No names, numbers, links or secrets."
        )
        request = urllib.request.Request(
            self.settings.llm_url.rstrip("/") + "/api/generate",
            data=json.dumps(
                {"model": self.settings.llm_model, "prompt": prompt, "stream": False}
            ).encode(),
            headers={"Content-Type": "application/json"},
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
        try:
            with opener.open(request, timeout=self.settings.llm_timeout) as response:
                text = json.loads(response.read(16_384))["response"].strip()
        except Exception:  # any failure means: use the rules
            return None
        return text if _SAFE_NOTE.fullmatch(text) else None

    def note_for(self, category: str) -> str:
        if category not in RULE_NOTES:
            return ""
        if category not in self._cache:
            note = self._ask_model(category) if self.settings.llm_url else None
            # Cache failures too, so a dead model cannot slow every request.
            self._cache[category] = note or RULE_NOTES[category]
        return self._cache[category]

    def dress(self, decoy: Decoy) -> Decoy:
        note = self.note_for(decoy.category)
        if not note:
            return decoy
        if decoy.content_type == "application/json":
            data = json.loads(decoy.body)
            data["note"] = note
            decoy.body = json.dumps(data)
        else:
            decoy.headers["X-Demo-Note"] = note
        return decoy
````

## src/mirage_room/redaction.py

````python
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
````

## src/mirage_room/report.py

````python
"""Markdown incident brief generator. Runs offline from the event log."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

from .tagger import TECHNIQUES, tag_session

# Logged text is attacker-controlled: strip anything Markdown or HTML could act on.
_UNSAFE = re.compile(r"[`|<>\[\]()!*#\\\r\n]|://|www\.")
MAX_TIMELINE = 25


def clean(value: object, limit: int = 80) -> str:
    return _UNSAFE.sub("?", str(value))[:limit]


def build_brief(events: list[dict]) -> str:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out = ["# mirage-room incident brief", "", f"Generated: {now}", ""]
    if not events:
        return "\n".join(out + ["No events recorded.", ""])

    sessions: dict[str, list[dict]] = defaultdict(list)
    for event in events:
        sessions[event["session"]].append(event)

    techniques: Counter[str] = Counter()
    for event in events:
        techniques.update(event["tags"])
    behaviour = {sid: tag_session(items) for sid, items in sessions.items()}
    for findings in behaviour.values():
        techniques.update(findings.keys())

    replays = [(e, hit) for e in events for hit in e.get("replayed", [])]
    if replays:
        severity = "HIGH - a canary token was sent back to the decoy"
    elif any(e["patterns"] for e in events):
        severity = "MEDIUM - attack-like input patterns observed"
    else:
        severity = "LOW - browsing or reconnaissance only"

    out += [
        "## Summary", "",
        f"- Severity (heuristic): **{severity}**",
        f"- Window: {clean(events[0]['ts'])} to {clean(events[-1]['ts'])}",
        f"- Requests: {len(events)}",
        f"- Sessions: {len(sessions)}",
        f"- Canary replays: {len(replays)}",
        "", "## Techniques (ATT&CK-style, heuristic)", "",
        "| ID | Name | Hits |", "|---|---|---|",
    ]
    out += [f"| {t} | {TECHNIQUES.get(t, 'Unknown')} | {n} |" for t, n in techniques.most_common()]

    if replays:
        out += ["", "## Canary replays", ""]
        out += [
            f"- {clean(e['ts'])}: session `{clean(e['session'])}` sent a token issued to "
            f"`{clean(hit['issued_to'])}`"
            for e, hit in replays
        ]

    out += ["", "## Sessions"]
    for sid, items in sessions.items():
        patterns = sorted({p for e in items for p in e["patterns"]})
        out += ["", f"### Session `{clean(sid)}`", "",
                f"- User-Agent: {clean(items[0]['headers']['values'].get('user-agent', 'none'))}",
                f"- Requests: {len(items)}",
                f"- Patterns: {', '.join(patterns) or 'none'}"]
        out += [f"- Behaviour: {tag} - {clean(why)}" for tag, why in behaviour[sid].items()]
        out += ["", "| Time (UTC) | Method | Path | Status | Tags |", "|---|---|---|---|---|"]
        out += [
            f"| {clean(e['ts'][11:23])} | {clean(e['method'], 10)} | {clean(e['path'])} "
            f"| {e['status']} | {', '.join(e['tags']) or '-'} |"
            for e in items[:MAX_TIMELINE]
        ]
        if len(items) > MAX_TIMELINE:
            out.append(f"\n{len(items) - MAX_TIMELINE} more requests are in the JSONL log.")

    out += [
        "", "## Suggested defensive actions", "",
        "1. Check real systems' logs for the same paths and time window.",
        "2. Confirm no real .env, backup or .git files are web-accessible.",
        "3. Apply rate limiting and MFA to real login endpoints.",
        "4. If this decoy was reached unexpectedly, review lab network exposure.",
        "", "## Limits of this brief", "",
        "- It does not identify or locate anyone, and must not be used for attribution.",
        "- Tags come from simple patterns and can be wrong in both directions.",
        "- A session is a keyed hash of address and User-Agent, not a person.",
        "",
    ]
    return "\n".join(out)
````

## src/mirage_room/tagger.py

````python
"""Heuristic MITRE ATT&CK-style tagging. Labels are hints, not findings."""

from __future__ import annotations

import re
from statistics import median
from urllib.parse import unquote_plus

TECHNIQUES = {
    "T1595": "Active Scanning",
    "T1595.003": "Active Scanning: Wordlist Scanning",
    "T1190": "Exploit Public-Facing Application",
    "T1059": "Command and Scripting Interpreter",
    "T1083": "File and Directory Discovery",
    "T1552.001": "Unsecured Credentials: Credentials In Files",
    "T1110": "Brute Force",
    "T1078": "Valid Accounts (canary replay)",
}

# Detection signatures only. Only the label is stored, never the matched text.
PATTERNS: dict[str, tuple[re.Pattern[str], str]] = {
    name: (re.compile(expr, re.IGNORECASE), technique)
    for name, expr, technique in (
        ("sql-injection", r"\bunion\b.{0,40}\bselect\b|['\"]\s*or\s+\d+\s*=\s*\d+", "T1190"),
        ("cross-site-scripting", r"<\s*script\b|javascript:|\bonerror\s*=", "T1190"),
        ("path-traversal", r"\.\./|\.\.\\", "T1083"),
        ("command-injection", r"(;|\||&&)\s*(cat|id|whoami|uname|curl|wget)\b|\$\(", "T1059"),
        ("template-injection", r"\{\{.{0,200}?\}\}|\$\{.{0,200}?\}", "T1190"),
    )
}

SCANNER_AGENTS = re.compile(r"sqlmap|nikto|nmap|gobuster|dirbuster|ffuf|nuclei|masscan|zgrab", re.I)


def match_patterns(text: str) -> list[str]:
    decoded = unquote_plus(unquote_plus(text))  # also catches double encoding
    return [name for name, (regex, _) in PATTERNS.items() if regex.search(decoded)]


def tag_event(category: str, method: str, patterns: list[str], user_agent: str,
              replayed: bool) -> list[str]:
    tags = {PATTERNS[p][1] for p in patterns}
    if category in {"config", "keys", "backup"}:
        tags.add("T1552.001")
    if category == "vcs":
        tags.add("T1083")
    if SCANNER_AGENTS.search(user_agent):
        tags.add("T1595")
    if replayed:
        tags.add("T1078")
    return sorted(tags)


def tag_session(events: list[dict]) -> dict[str, str]:
    """Behaviour visible only across several requests: technique -> reason."""
    findings: dict[str, str] = {}
    unknown = {e["path"] for e in events if e["category"] == "unknown"}
    if len(unknown) >= 8:
        findings["T1595.003"] = f"{len(unknown)} distinct non-existent paths"
    logins = sum(1 for e in events if e["category"] == "login" and e["method"] == "POST")
    if logins >= 5:
        findings["T1110"] = f"{logins} login attempts"
    gaps = [e["gap_ms"] for e in events if e.get("gap_ms") is not None]
    if len(gaps) >= 5 and median(gaps) < 500:
        findings["T1595"] = f"machine-like cadence (median gap {median(gaps):.0f} ms)"
    return findings
````

## src/mirage_room/telemetry.py

````python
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
````

## tests/conftest.py

````python
import pytest
from fastapi.testclient import TestClient

from mirage_room.app import create_app
from mirage_room.config import Settings


@pytest.fixture
def settings(tmp_path):
    return Settings(data_dir=tmp_path, secret=b"test-secret")


def make_client(settings, ip="127.0.0.1"):
    return TestClient(create_app(settings), base_url="http://127.0.0.1", client=(ip, 50000))


@pytest.fixture
def client(settings):
    return make_client(settings)
````

## tests/test_analysis.py

````python
from dataclasses import replace

from mirage_room.persona import RULE_NOTES, PersonaEngine
from mirage_room.report import build_brief
from mirage_room.tagger import match_patterns, tag_session
from mirage_room.telemetry import read_events


def test_patterns_are_labelled_even_when_encoded():
    assert "path-traversal" in match_patterns("%252e%252e%252fetc")
    assert "sql-injection" in match_patterns("q=1'+OR+1=1")
    assert match_patterns("/products/blue-widget") == []


def test_wordlist_and_bruteforce_behaviour():
    events = [{"category": "unknown", "method": "GET", "path": f"/{i}", "gap_ms": 20}
              for i in range(10)]
    events += [{"category": "login", "method": "POST", "path": "/login", "gap_ms": 20}] * 5
    assert {"T1595", "T1595.003", "T1110"} <= set(tag_session(events))


def test_offline_fallback(settings):
    engine = PersonaEngine(replace(settings, llm_url="http://127.0.0.1:9", llm_timeout=0.2))
    assert engine.note_for("keys") == RULE_NOTES["keys"]


def test_brief_neutralises_attacker_markdown(client, settings):
    client.get("/%3Cimg%20src=x%3E%7C%60%5Bclick%5D(http://evil.invalid)")
    brief = build_brief(read_events(settings.log_path))
    assert "<img" not in brief and "](http" not in brief
    assert "Limits of this brief" in brief


def test_empty_brief():
    assert "No events recorded" in build_brief([])
````

## tests/test_app.py

````python
from dataclasses import replace

import pytest

from conftest import make_client
from mirage_room.honeytokens import PREFIX, TOKEN_RE
from mirage_room.telemetry import read_events


@pytest.mark.parametrize("path", [
    "/admin-backup", "/admin-backup/db-demo-01.sql", "/api/v1/keys-decoy",
    "/.env", "/config.yaml", "/wp-config.php.bak", "/.git/config",
])
def test_decoys_respond_and_are_marked(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["X-Canary"] == "synthetic-data"
    assert "CANARY" in response.text


def test_tokens_are_marked_canaries(client):
    assert TOKEN_RE.search(client.get("/.env").text).group(0).startswith(PREFIX)


def test_replayed_token_is_detected(client, settings):
    token = TOKEN_RE.search(client.get("/api/v1/keys-decoy").text).group(0)
    client.get("/", headers={"Authorization": f"Bearer {token}"})
    event = read_events(settings.log_path)[-1]
    assert event["replayed"][0]["token"] == token
    assert "T1078" in event["tags"]


def test_made_up_token_is_ignored(client, settings):
    client.get("/", params={"k": f"{PREFIX}-apikey-0000000000000000"})
    assert read_events(settings.log_path)[-1]["replayed"] == []


def test_secrets_and_pii_are_not_stored(client, settings):
    client.post(
        "/login?email=someone@example.com",
        data={"user": "alice@example.com", "password": "hunter2-secret"},
        headers={"Authorization": "Bearer topsecret", "Cookie": "sid=abc123",
                 "User-Agent": "tool bob@example.com"},
    )
    client.get("/users/carol@example.com/+8801712345678")
    raw = settings.log_path.read_text()
    for secret in ("alice@", "hunter2", "topsecret", "abc123", "bob@", "someone@",
                   "carol@", "8801712345678", "127.0.0.1"):
        assert secret not in raw


def test_public_client_is_rejected(settings):
    assert make_client(settings, ip="8.8.8.8").get("/.env").status_code == 403


def test_forwarded_header_cannot_bypass(settings):
    client = make_client(settings, ip="8.8.8.8")
    response = client.get("/", headers={"X-Forwarded-For": "127.0.0.1"})
    assert response.status_code == 403


def test_unexpected_host_header_is_rejected(client):
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 403


def test_large_body_is_refused(client):
    assert client.post("/login", content=b"a" * 20_000).status_code == 413


def test_rate_limit(settings):
    client = make_client(replace(settings, rate_limit_per_minute=3))
    codes = [client.get("/").status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]


def test_no_api_docs_or_telemetry_endpoint(client):
    for path in ("/docs", "/openapi.json", "/telemetry", "/events"):
        assert client.get(path).status_code == 404


def test_rotating_user_agent_does_not_evade_rate_limit(settings):
    client = make_client(replace(settings, rate_limit_per_minute=3))
    codes = [client.get("/", headers={"User-Agent": f"ua{i}"}).status_code for i in range(5)]
    assert codes[-1] == 429
````

## tests/test_guardrails.py

````python
import pytest

from mirage_room.config import Settings
from mirage_room.guardrails import GuardrailViolation, check_bind, check_llm_url


@pytest.mark.parametrize("kwargs", [
    {"host": "127.0.0.1"},
    {"host": "localhost"},
    {"host": "192.168.56.10", "lab_mode": True},
    {"host": "0.0.0.0", "in_container": True},
])
def test_safe_binds(kwargs):
    check_bind(Settings(**kwargs))


@pytest.mark.parametrize("kwargs", [
    {"host": "0.0.0.0"},
    {"host": "0.0.0.0", "lab_mode": True},
    {"host": "192.168.56.10"},
    {"host": "8.8.8.8", "lab_mode": True},
])
def test_unsafe_binds(kwargs):
    with pytest.raises(GuardrailViolation):
        check_bind(Settings(**kwargs))


@pytest.mark.parametrize("url", [
    "https://api.example.com", "http://10.0.0.5:11434", "http://localhost.evil.example",
    "file:///etc/passwd",
])
def test_remote_model_urls_are_refused(url):
    with pytest.raises(GuardrailViolation):
        check_llm_url(url)
````
