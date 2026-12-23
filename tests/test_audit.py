import unittest

from contribaudit.audit import build_report
from contribaudit.criteria import parse_timestamp

NOW = parse_timestamp("2026-12-23T16:00:00Z")


class FakeClient:
    def __init__(
        self,
        *,
        created_at="2026-02-21T17:13:20Z",
        repos=None,
        events=None,
        searches=None,
    ):
        self.created_at = created_at
        self.repos = repos if repos is not None else []
        self.events = events if events is not None else []
        self.searches = searches if searches is not None else {}
        self.search_queries = []

    def get(self, path, params=None):
        if path == "/users/alice":
            return {
                "login": "alice",
                "created_at": self.created_at,
                "html_url": "https://github.com/alice",
            }
        raise AssertionError(f"unexpected get {path}")

    def get_paginated(self, path, params=None, *, max_items=100, per_page=100):
        if path.endswith("/events/public"):
            return self.events
        if path.endswith("/repos"):
            return self.repos
        raise AssertionError(f"unexpected get_paginated {path}")

    def search_issues(self, query, *, max_items=100, per_page=100):
        self.search_queries.append(query)
        for fragment, result in self.searches.items():
            if fragment in query:
                total, items = result
                return total, items
        return 0, []


class ReportTests(unittest.TestCase):
    def test_young_empty_account(self):
        report = build_report(FakeClient(), "alice", now=NOW)
        checks = {check["key"]: check for check in report["checks"]}
        self.assertEqual(report["account"]["two_year_date"], "2028-02-21")
        self.assertFalse(checks["account_age"]["met"])
        self.assertFalse(checks["recent_activity"]["met"])
        self.assertFalse(checks["osi_project"]["met"])
        self.assertFalse(checks["track_merged_prs"]["met"])
        self.assertFalse(checks["track_external_contributors"]["met"])
        self.assertIsNone(checks["track_downloads"]["met"])
        self.assertEqual(report["summary"]["tracks_met"], [])
        self.assertIn("account_age", report["summary"]["unmet_checks"])
        self.assertIn("track_downloads", report["summary"]["manual_checks"])

    def test_active_account_meets_automatic_checks(self):
        events = [{"type": "PushEvent", "created_at": "2026-12-01T00:00:00Z"}]
        repos = [
            {
                "name": "tool",
                "fork": False,
                "owner": {"login": "alice"},
                "license": {"spdx_id": "MIT"},
            }
        ]
        merged_prs = [
            {
                "user": {"login": f"user{i}"},
                "pull_request": {"merged_at": "2026-05-01T00:00:00Z"},
            }
            for i in range(20)
        ]
        client = FakeClient(
            created_at="2023-01-01T00:00:00Z",
            repos=repos,
            events=events,
            searches={
                "author:alice is:pr is:merged -user:alice": (100, []),
                "repo:alice/tool is:pr is:merged": (20, merged_prs),
            },
        )
        report = build_report(client, "alice", now=NOW)
        checks = {check["key"]: check for check in report["checks"]}
        self.assertTrue(checks["account_age"]["met"])
        self.assertTrue(checks["recent_activity"]["met"])
        self.assertTrue(checks["osi_project"]["met"])
        self.assertTrue(checks["track_merged_prs"]["met"])
        self.assertTrue(checks["track_external_contributors"]["met"])
        self.assertEqual(
            set(report["summary"]["tracks_met"]),
            {"track_merged_prs", "track_external_contributors"},
        )
        self.assertEqual(report["stats"]["merged_external_prs_12m"], 100)
        self.assertEqual(report["stats"]["external_contributors_best_count"], 20)
        self.assertEqual(
            report["stats"]["external_contributors_best_repo"], "alice/tool"
        )
        self.assertTrue(
            any("merged:>=2025-12-23" in q for q in client.search_queries)
        )

    def test_forks_and_other_owners_are_not_osi_projects(self):
        repos = [
            {
                "name": "forked",
                "fork": True,
                "owner": {"login": "alice"},
                "license": {"spdx_id": "MIT"},
            },
            {
                "name": "other",
                "fork": False,
                "owner": {"login": "someone-else"},
                "license": {"spdx_id": "MIT"},
            },
        ]
        report = build_report(FakeClient(repos=repos), "alice", now=NOW)
        checks = {check["key"]: check for check in report["checks"]}
        self.assertFalse(checks["osi_project"]["met"])
        self.assertEqual(report["stats"]["owned_public_repos"], 0)

    def test_old_events_do_not_count_as_recent_activity(self):
        events = [{"type": "PushEvent", "created_at": "2026-01-01T00:00:00Z"}]
        report = build_report(FakeClient(events=events), "alice", now=NOW)
        checks = {check["key"]: check for check in report["checks"]}
        self.assertFalse(checks["recent_activity"]["met"])
        self.assertEqual(report["stats"]["recent_public_events_90d"], 0)


if __name__ == "__main__":
    unittest.main()
