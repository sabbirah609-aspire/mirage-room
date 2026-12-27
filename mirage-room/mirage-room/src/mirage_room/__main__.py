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
