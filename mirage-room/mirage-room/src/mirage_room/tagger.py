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
