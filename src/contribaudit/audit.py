"""Build an audit report from public GitHub data."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from . import __version__
from .criteria import (
    ACCOUNT_MIN_AGE_YEARS,
    ACTIVITY_EVENT_TYPES,
    EXTERNAL_CONTRIBUTOR_WINDOW_DAYS,
    EXTERNAL_CONTRIBUTORS_THRESHOLD,
    MERGED_PR_THRESHOLD,
    MERGED_PR_WINDOW_DAYS,
    RECENT_ACTIVITY_DAYS,
    add_years,
    format_age,
    is_osi_licensed,
    merged_in_window,
    parse_timestamp,
    unique_external_authors,
)
from .github import GitHubClient, GitHubError

MAX_REPOS_TO_SCAN = 25
MAX_EVENT_ITEMS = 300
MAX_SEARCH_ITEMS = 500

NOTES = [
    "contribaudit is unofficial and is not affiliated with Anthropic. Thresholds were copied "
    "from the Claude for Open Source page and terms on 2026-12-23; check the current terms "
    "before you apply.",
    "Passing every automatic check does not guarantee acceptance. Anthropic reviews each "
    "application and may discount trivial, duplicative, or automated activity.",
    "Counts come from public GitHub data and have limits: the public events feed keeps at "
    "most 300 events; search results are capped; only the first 25 owned repositories are "
    "scanned for external contributors.",
]


def _check(
    group: str,
    key: str,
    label: str,
    value: str,
    target: str,
    met: bool | None,
    note: str = "",
) -> dict[str, Any]:
    return {
        "group": group,
        "key": key,
        "label": label,
        "value": value,
        "target": target,
        "met": met,
        "note": note,
    }


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_report(
    client: GitHubClient, username: str, now: datetime | None = None
) -> dict[str, Any]:
    """Collect public GitHub data for ``username`` and evaluate the thresholds."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)

    profile = client.get(f"/users/{username}")
    if not isinstance(profile, dict) or "created_at" not in profile:
        raise GitHubError(f"Unexpected GitHub response for user {username}")

    created_at = parse_timestamp(profile["created_at"])
    age_text = format_age(created_at, now)
    two_year_date = add_years(created_at, ACCOUNT_MIN_AGE_YEARS)
    account_old_enough = now >= two_year_date

    # 1. Recent public activity (approximate: GitHub caps this feed at 300 events).
    events = client.get_paginated(
        f"/users/{username}/events/public", max_items=MAX_EVENT_ITEMS, per_page=100
    )
    activity_cutoff = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    recent_events = []
    for event in events:
        if event.get("type") not in ACTIVITY_EVENT_TYPES:
            continue
        try:
            if parse_timestamp(event["created_at"]) >= activity_cutoff:
                recent_events.append(event)
        except (KeyError, ValueError):
            continue

    # 2. Owned public repositories and their licenses.
    repos = client.get_paginated(
        f"/users/{username}/repos",
        {"type": "owner", "sort": "pushed"},
        max_items=300,
        per_page=100,
    )
    owned = [
        repo
        for repo in repos
        if not repo.get("fork")
        and ((repo.get("owner") or {}).get("login") or "").lower() == username.lower()
    ]
    osi_repos = sorted(repo["name"] for repo in owned if is_osi_licensed(repo))

    # 3. Merged PRs authored by the user in repositories they do not own (12 months).
    window_start = now - timedelta(days=MERGED_PR_WINDOW_DAYS)
    since = window_start.date().isoformat()
    pr_query = f"author:{username} is:pr is:merged -user:{username} merged:>={since}"
    pr_total, pr_items = client.search_issues(pr_query, max_items=MAX_SEARCH_ITEMS)
    merged_items = merged_in_window(pr_items, window_start)
    merged_count = max(pr_total, len(merged_items))
    merged_capped = pr_total > MAX_SEARCH_ITEMS

    # 4. External contributors with merged PRs on owned repositories (12 months).
    contributor_since = now - timedelta(days=EXTERNAL_CONTRIBUTOR_WINDOW_DAYS)
    best_repo = ""
    best_count = 0
    repo_rows: list[dict[str, Any]] = []
    for repo in owned[:MAX_REPOS_TO_SCAN]:
        owner = (repo.get("owner") or {}).get("login") or username
        name = repo["name"]
        query = f"repo:{owner}/{name} is:pr is:merged merged:>={since}"
        total, items = client.search_issues(query, max_items=MAX_SEARCH_ITEMS)
        in_window = merged_in_window(items, contributor_since)
        authors = unique_external_authors(in_window, owner)
        if len(authors) > best_count:
            best_count = len(authors)
            best_repo = f"{owner}/{name}"
        if authors or total:
            repo_rows.append(
                {
                    "repo": f"{owner}/{name}",
                    "external_contributors": len(authors),
                    "merged_prs": total,
                }
            )
    repo_rows.sort(key=lambda row: (-row["external_contributors"], row["repo"]))
    contributors_value = f"{best_count} (best repository: {best_repo})" if best_repo else "0 (no owned public repositories with merged PRs)"

    checks = [
        _check(
            "general",
            "account_age",
            "GitHub account is at least 2 years old",
            f"{age_text} (created {created_at:%Y-%m-%d})",
            "2 years or older",
            account_old_enough,
            f"Earliest date this rule can be met: {two_year_date:%Y-%m-%d}",
        ),
        _check(
            "general",
            "recent_activity",
            "Public open-source activity in the last 90 days",
            f"{len(recent_events)} qualifying event(s) in the public events feed",
            "at least 1 (commit, pull request, review, or release)",
            len(recent_events) > 0,
            "Approximate: GitHub exposes at most 300 recent public events.",
        ),
        _check(
            "general",
            "osi_project",
            "Maintains or contributes to at least one OSI-licensed project",
            f"{len(osi_repos)} OSI-licensed public repositor"
            + ("y" if len(osi_repos) == 1 else "ies")
            + " you own",
            "at least 1",
            len(osi_repos) > 0,
            "Based on the license GitHub detects for your owned repositories."
            if osi_repos
            else "GitHub license detection must find an OSI-approved license on a repository you own or contribute to.",
        ),
        _check(
            "general",
            "adult",
            "Applicant is at least 18 years old",
            "confirm manually",
            "18 or older (or the age of majority where you live)",
            None,
        ),
        _check(
            "general",
            "residence",
            "Legal residence in a region where Claude.ai is offered",
            "confirm manually",
            "eligible region, not under US export controls or sanctions",
            None,
        ),
        _check(
            "track",
            "track_merged_prs",
            "Active contributor: merged PRs into repositories you do not own (last 12 months)",
            f"{merged_count}" + ("+" if merged_capped else ""),
            f"{MERGED_PR_THRESHOLD} or more",
            merged_count >= MERGED_PR_THRESHOLD,
        ),
        _check(
            "track",
            "track_external_contributors",
            "Community builder: unique external contributors with merged PRs (last 12 months)",
            contributors_value,
            f"{EXTERNAL_CONTRIBUTORS_THRESHOLD} or more on one repository you maintain",
            best_count >= EXTERNAL_CONTRIBUTORS_THRESHOLD,
        ),
        _check(
            "track",
            "track_dependents",
            "Maintainer: dependent repositories or packages",
            "not checked",
            "500+ dependent repos or 100+ dependent packages",
            None,
            "Check the GitHub dependency graph or your package registry.",
        ),
        _check(
            "track",
            "track_downloads",
            "Maintainer: monthly package downloads",
            "not checked",
            "200,000+ combined monthly downloads",
            None,
            "Check npm, PyPI, crates.io, RubyGems, Packagist, or Maven.",
        ),
        _check(
            "track",
            "track_foundation",
            "Core contributor: listed committer or maintainer of a recognized foundation or language project",
            "not checked",
            "listed role",
            None,
            "Examples: CPython, Rust team, Node.js TSC, Apache PMC, CNCF, Kubernetes, Linux kernel, Django, Rails.",
        ),
        _check(
            "track",
            "track_criticality",
            "Critical infrastructure: OpenSSF criticality score",
            "not checked",
            "0.4 or higher on a repository you maintain",
            None,
        ),
    ]

    tracks_met = [
        check["key"]
        for check in checks
        if check["group"] == "track" and check["met"] is True
    ]
    unmet_checks = [check["key"] for check in checks if check["met"] is False]
    manual_checks = [check["key"] for check in checks if check["met"] is None]

    return {
        "tool": {"name": "contribaudit", "version": __version__, "unofficial": True},
        "username": username,
        "generated_at": _iso(now),
        "account": {
            "url": profile.get("html_url"),
            "created_at": profile["created_at"],
            "age": age_text,
            "two_year_date": f"{two_year_date:%Y-%m-%d}",
        },
        "stats": {
            "owned_public_repos": len(owned),
            "osi_licensed_repos": osi_repos,
            "merged_external_prs_12m": merged_count,
            "recent_public_events_90d": len(recent_events),
            "external_contributors_best_repo": best_repo or None,
            "external_contributors_best_count": best_count,
            "owned_repo_contributor_rows": repo_rows,
        },
        "checks": checks,
        "summary": {
            "tracks_met": tracks_met,
            "unmet_checks": unmet_checks,
            "manual_checks": manual_checks,
        },
        "notes": list(NOTES),
    }
