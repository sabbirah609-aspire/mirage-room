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
