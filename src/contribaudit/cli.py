"""Command-line interface for contribaudit."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Callable, Sequence

from . import __version__
from .audit import build_report
from .github import GitHubClient, GitHubError
from .report import render_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="contribaudit",
        description=(
            "Audit a GitHub account against the Claude for Open Source thresholds. "
            "Unofficial tool; reads public GitHub data only."
        ),
    )
    parser.add_argument("username", help="GitHub username to audit")
    parser.add_argument(
        "--json", action="store_true", help="print the report as JSON"
    )
    parser.add_argument(
        "--token",
        default=None,
        help="GitHub token (default: GITHUB_TOKEN or GH_TOKEN environment variable)",
    )
    parser.add_argument(
        "--version", action="version", version=f"contribaudit {__version__}"
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    client_factory: Callable[..., GitHubClient] | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    factory = client_factory or GitHubClient
    try:
        client = factory(token=args.token)
        report = build_report(client, args.username)
    except GitHubError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(render_text(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
