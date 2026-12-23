import json
import unittest

from contribaudit.github import GitHubClient, GitHubError, RateLimitError


def make_transport(responses):
    """Build a fake transport. ``responses`` is a list of (url_fragment, status, payload)."""
    calls = []

    def transport(url, headers, timeout):
        calls.append({"url": url, "headers": headers})
        for fragment, status, payload in responses:
            if fragment in url:
                body = json.dumps(payload).encode("utf-8") if payload is not None else b""
                return status, {}, body
        return 404, {}, b'{"message": "Not Found"}'

    transport.calls = calls
    return transport


class BuildUrlTests(unittest.TestCase):
    def test_build_url_skips_none(self):
        url = GitHubClient.build_url(
            "/search/issues", {"q": "author:alice is:pr", "page": 2, "x": None}
        )
        self.assertEqual(
            url,
            "https://api.github.com/search/issues?q=author%3Aalice+is%3Apr&page=2",
        )


class AuthTests(unittest.TestCase):
    def test_token_header(self):
        transport = make_transport([("/users/alice", 200, {"login": "alice"})])
        client = GitHubClient(token="secret-token", transport=transport)
        client.get("/users/alice")
        self.assertEqual(
            transport.calls[0]["headers"]["Authorization"], "Bearer secret-token"
        )

    def test_no_authorization_header_without_token(self):
        transport = make_transport([("/users/alice", 200, {"login": "alice"})])
        client = GitHubClient(token="", transport=transport)
        client.get("/users/alice")
        self.assertNotIn("Authorization", transport.calls[0]["headers"])


class ErrorTests(unittest.TestCase):
    def test_rate_limit_error_mentions_token(self):
        transport = make_transport(
            [("/users/alice", 403, {"message": "API rate limit exceeded for 1.2.3.4."})]
        )
        client = GitHubClient(token="", transport=transport)
        with self.assertRaises(RateLimitError) as ctx:
            client.get("/users/alice")
        self.assertIn("GITHUB_TOKEN", str(ctx.exception))

    def test_not_found_error(self):
        transport = make_transport([])
        client = GitHubClient(token="", transport=transport)
        with self.assertRaises(GitHubError):
            client.get("/users/missing")

    def test_invalid_json_raises(self):
        def transport(url, headers, timeout):
            return 200, {}, b"not-json"

        client = GitHubClient(token="", transport=transport)
        with self.assertRaises(GitHubError):
            client.get("/users/alice")


class PaginationTests(unittest.TestCase):
    def test_get_paginated_stops_on_short_page(self):
        transport = make_transport(
            [
                (
                    "type=owner&sort=pushed&per_page=2&page=1",
                    200,
                    [{"name": "a"}, {"name": "b"}],
                ),
                (
                    "type=owner&sort=pushed&per_page=2&page=2",
                    200,
                    [{"name": "c"}],
                ),
            ]
        )
        client = GitHubClient(token="", transport=transport)
        repos = client.get_paginated(
            "/users/alice/repos",
            {"type": "owner", "sort": "pushed"},
            max_items=10,
            per_page=2,
        )
        self.assertEqual([repo["name"] for repo in repos], ["a", "b", "c"])
        self.assertEqual(len(transport.calls), 2)

    def test_search_issues_combines_pages_and_returns_total(self):
        transport = make_transport(
            [
                ("page=1", 200, {"total_count": 3, "items": [{"number": 1}, {"number": 2}]}),
                ("page=2", 200, {"total_count": 3, "items": [{"number": 3}]}),
            ]
        )
        client = GitHubClient(token="", transport=transport)
        total, items = client.search_issues("author:alice is:pr", max_items=10, per_page=2)
        self.assertEqual(total, 3)
        self.assertEqual([item["number"] for item in items], [1, 2, 3])
        self.assertIn("q=author%3Aalice+is%3Apr", transport.calls[0]["url"])


if __name__ == "__main__":
    unittest.main()
