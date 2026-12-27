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
