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
