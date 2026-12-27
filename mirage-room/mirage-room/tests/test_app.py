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
