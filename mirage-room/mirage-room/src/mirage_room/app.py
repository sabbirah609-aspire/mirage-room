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
