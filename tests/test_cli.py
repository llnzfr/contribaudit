import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from contribaudit.audit import build_report
from contribaudit.cli import main
from contribaudit.criteria import parse_timestamp
from contribaudit.github import GitHubError
from contribaudit.report import render_text

NOW = parse_timestamp("2026-12-23T16:00:00Z")


class FakeClient:
    def __init__(self, token=None):
        self.token = token

    def get(self, path, params=None):
        return {
            "login": "alice",
            "created_at": "2020-01-01T00:00:00Z",
            "html_url": "https://github.com/alice",
        }

    def get_paginated(self, path, params=None, *, max_items=100, per_page=100):
        return []

    def search_issues(self, query, *, max_items=100, per_page=100):
        return 0, []


class RaisingClient:
    def __init__(self, token=None):
        pass

    def get(self, path, params=None):
        raise GitHubError("Not found (404): /users/missing")


class CliTests(unittest.TestCase):
    def test_json_output(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["alice", "--json"], client_factory=lambda token: FakeClient())
        self.assertEqual(code, 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["username"], "alice")
        self.assertEqual(report["tool"]["name"], "contribaudit")
        self.assertTrue(report["checks"])

    def test_text_output(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["alice"], client_factory=lambda token: FakeClient())
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("contribaudit 0.1.0 - github.com/alice", text)
        self.assertIn("Program tracks (meet any one)", text)
        self.assertIn("[x] GitHub account is at least 2 years old", text)

    def test_api_error_returns_exit_code_one(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = main(["alice"], client_factory=lambda token: RaisingClient())
        self.assertEqual(code, 1)
        self.assertIn("error:", err.getvalue())


class RenderTests(unittest.TestCase):
    def test_render_contains_general_and_tracks(self):
        report = build_report(FakeClient(), "alice", now=NOW)
        text = render_text(report)
        self.assertIn("General requirements (all applicants must meet these)", text)
        self.assertIn("[x] GitHub account is at least 2 years old", text)
        self.assertIn("[?] Maintainer: monthly package downloads", text)
        self.assertIn("unofficial", text.lower())


if __name__ == "__main__":
    unittest.main()
