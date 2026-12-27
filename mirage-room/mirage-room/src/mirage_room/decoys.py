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
