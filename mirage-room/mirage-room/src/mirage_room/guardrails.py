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
