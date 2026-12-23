"""Human-readable rendering of a contribaudit report."""

from __future__ import annotations

from typing import Any


def _box(met: bool | None) -> str:
    if met is True:
        return "[x]"
    if met is False:
        return "[ ]"
    return "[?]"


def _append_checks(lines: list[str], checks: list[dict[str, Any]]) -> None:
    for check in checks:
        lines.append(f"  {_box(check['met'])} {check['label']}")
        lines.append(f"        now: {check['value']}  |  target: {check['target']}")
        if check.get("note"):
            lines.append(f"        note: {check['note']}")


def render_text(report: dict[str, Any]) -> str:
    """Render a report dictionary as plain text for the terminal."""
    checks = report["checks"]
    labels = {check["key"]: check["label"] for check in checks}
    general = [check for check in checks if check["group"] == "general"]
    tracks = [check for check in checks if check["group"] == "track"]
    account = report["account"]
    summary = report["summary"]

    lines: list[str] = []
    lines.append(f"contribaudit {report['tool']['version']} - github.com/{report['username']}")
    lines.append(f"Generated {report['generated_at']}")
    lines.append("")
    lines.append("Account")
    lines.append(f"  Created {account['created_at'][:10]} ({account['age']} ago)")
    lines.append(f"  2-year account-age rule reached on {account['two_year_date']}")
    lines.append("")
    lines.append("General requirements (all applicants must meet these)")
    _append_checks(lines, general)
    lines.append("")
    lines.append("Program tracks (meet any one)")
    _append_checks(lines, tracks)
    lines.append("")
    lines.append("Summary")
    met = ", ".join(labels[key] for key in summary["tracks_met"]) or "none"
    unmet = ", ".join(labels[key] for key in summary["unmet_checks"]) or "none"
    manual = ", ".join(labels[key] for key in summary["manual_checks"]) or "none"
    lines.append(f"  Tracks met automatically: {met}")
    lines.append(f"  Automatic checks not met: {unmet}")
    lines.append(f"  Checks to confirm manually: {manual}")
    lines.append("")
    lines.append("Notes")
    for note in report["notes"]:
        lines.append(f"  - {note}")
    return "\n".join(lines)
