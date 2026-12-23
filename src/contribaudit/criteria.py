"""Eligibility thresholds and pure helper functions.

The thresholds below come from the Claude for Open Source program page
(https://claude.com/contact-sales/claude-for-oss) and its Terms and Conditions
(https://www.anthropic.com/claude-for-oss-terms), both checked on 2026-12-23.
contribaudit is an unofficial tool and is not affiliated with Anthropic.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

# General requirements (Terms, section 2.3).
ACCOUNT_MIN_AGE_YEARS = 2
RECENT_ACTIVITY_DAYS = 90

# Program tracks (Terms, section 2.1).
MERGED_PR_WINDOW_DAYS = 365
MERGED_PR_THRESHOLD = 100
EXTERNAL_CONTRIBUTOR_WINDOW_DAYS = 365
EXTERNAL_CONTRIBUTORS_THRESHOLD = 20

# Public events that count as "commits, pull requests, reviews, or releases".
ACTIVITY_EVENT_TYPES = frozenset(
    {
        "PushEvent",
        "PullRequestEvent",
        "PullRequestReviewEvent",
        "IssuesEvent",
        "ReleaseEvent",
    }
)

# SPDX identifiers that GitHub reports in ``license.spdx_id`` for licenses the
# Open Source Initiative has approved. This covers the licenses GitHub detects
# most often; it is not the full OSI list.
OSI_APPROVED_SPDX = frozenset(
    {
        "0BSD",
        "AFL-3.0",
        "AGPL-3.0",
        "AGPL-3.0-only",
        "Apache-2.0",
        "Artistic-2.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "BSD-4-Clause",
        "BSL-1.0",
        "CDDL-1.0",
        "EPL-1.0",
        "EPL-2.0",
        "EUPL-1.2",
        "GPL-2.0",
        "GPL-2.0-only",
        "GPL-3.0",
        "GPL-3.0-only",
        "ISC",
        "LGPL-2.1",
        "LGPL-2.1-only",
        "LGPL-3.0",
        "LGPL-3.0-only",
        "MIT",
        "MPL-2.0",
        "NCSA",
        "OFL-1.1",
        "OSL-3.0",
        "PostgreSQL",
        "Unlicense",
        "Zlib",
    }
)


def parse_timestamp(value: str) -> datetime:
    """Parse a GitHub ISO-8601 timestamp such as ``2026-02-21T17:13:20Z``."""
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def add_years(moment: datetime, years: int) -> datetime:
    """Add whole years; clamp 29 February to 28 February in non-leap years."""
    try:
        return moment.replace(year=moment.year + years)
    except ValueError:
        return moment.replace(year=moment.year + years, day=28)


def format_age(created_at: datetime, now: datetime) -> str:
    """Return a short human-readable age such as ``10 months``."""
    total_months = (now.year - created_at.year) * 12 + (now.month - created_at.month)
    if now.day < created_at.day:
        total_months -= 1
    total_months = max(total_months, 0)
    years, months = divmod(total_months, 12)
    parts: list[str] = []
    if years:
        parts.append(f"{years} year" + ("s" if years != 1 else ""))
    if months or not parts:
        parts.append(f"{months} month" + ("s" if months != 1 else ""))
    return ", ".join(parts)


def is_osi_licensed(repo: dict[str, Any]) -> bool:
    """True when a non-fork repository uses an OSI-approved license GitHub recognizes."""
    if repo.get("fork"):
        return False
    license_info = repo.get("license") or {}
    spdx = (license_info.get("spdx_id") or "").strip()
    return spdx in OSI_APPROVED_SPDX


def merged_in_window(items: Iterable[dict[str, Any]], since: datetime) -> list[dict[str, Any]]:
    """Keep pull requests whose ``merged_at`` timestamp is on or after ``since``."""
    kept: list[dict[str, Any]] = []
    for item in items:
        merged_at = (item.get("pull_request") or {}).get("merged_at")
        if not merged_at:
            continue
        try:
            if parse_timestamp(merged_at) >= since:
                kept.append(item)
        except ValueError:
            continue
    return kept


def unique_external_authors(
    items: Iterable[dict[str, Any]], owner: str
) -> set[str]:
    """Collect unique PR authors that are not the owner and not bots."""
    owner_key = owner.lower()
    authors: set[str] = set()
    for item in items:
        user = item.get("user") or {}
        login = (user.get("login") or "").strip()
        if not login:
            continue
        key = login.lower()
        if key == owner_key or key.endswith("[bot]") or user.get("type") == "Bot":
            continue
        authors.add(key)
    return authors
