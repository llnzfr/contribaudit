"""Minimal read-only GitHub REST API client built on the standard library."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

API_ROOT = "https://api.github.com"
DEFAULT_TIMEOUT = 20

Transport = Callable[[str, dict[str, str], int], tuple[int, dict[str, str], bytes]]


class GitHubError(Exception):
    """Raised when the GitHub API returns an error."""


class RateLimitError(GitHubError):
    """Raised when the GitHub API rate limit is exhausted."""


def _default_transport(
    url: str, headers: dict[str, str], timeout: int
) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers.items()), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers.items()), error.read()
    except urllib.error.URLError as error:
        raise GitHubError(f"Network error while calling GitHub: {error.reason}") from error


class GitHubClient:
    """Small read-only client for the public GitHub REST API.

    ``transport`` can be replaced in tests. It must return ``(status, headers, body)``.
    """

    def __init__(
        self,
        token: str | None = None,
        *,
        timeout: int = DEFAULT_TIMEOUT,
        transport: Transport | None = None,
    ) -> None:
        if token is None:
            token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        self.token = token
        self.timeout = timeout
        self._transport: Transport = transport or _default_transport
        self._headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "contribaudit",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            self._headers["Authorization"] = f"Bearer {self.token}"

    @staticmethod
    def build_url(path: str, params: dict[str, Any] | None = None) -> str:
        url = API_ROOT + path if path.startswith("/") else path
        if params:
            query = urllib.parse.urlencode(
                {key: value for key, value in params.items() if value is not None}
            )
            if query:
                url = f"{url}?{query}"
        return url

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = self.build_url(path, params)
        status, headers, body = self._transport(url, dict(self._headers), self.timeout)
        return self._handle(status, headers, body, url, authenticated=bool(self.token))

    @staticmethod
    def _handle(
        status: int,
        headers: dict[str, str],
        body: bytes,
        url: str,
        authenticated: bool = False,
    ) -> Any:
        data: Any = None
        if body:
            try:
                text = body.decode("utf-8") if isinstance(body, bytes) else body
                data = json.loads(text)
            except (ValueError, UnicodeDecodeError) as error:
                raise GitHubError(f"GitHub returned invalid JSON for {url}") from error
        if status == 200:
            return data

        message = ""
        if isinstance(data, dict):
            message = str(data.get("message", ""))
        lowered = {str(key).lower(): str(value) for key, value in (headers or {}).items()}
        if status in (403, 429) and (
            "rate limit" in message.lower()
            or lowered.get("x-ratelimit-remaining") == "0"
        ):
            reset = lowered.get("x-ratelimit-reset", "unknown")
            hint = "" if authenticated else " Set GITHUB_TOKEN to raise the limit."
            raise RateLimitError(
                f"GitHub rate limit reached (resets at {reset} UTC epoch).{hint}"
            )
        if status == 404:
            raise GitHubError(f"Not found (404): {url}")
        detail = f": {message}" if message else ""
        raise GitHubError(f"GitHub API error {status} for {url}{detail}")

    def get_paginated(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        *,
        max_items: int = 100,
        per_page: int = 100,
    ) -> list[Any]:
        """Fetch list endpoints page by page until ``max_items`` or the end."""
        items: list[Any] = []
        page = 1
        base = dict(params or {})
        base["per_page"] = per_page
        while len(items) < max_items:
            base["page"] = page
            batch = self.get(path, base)
            if not isinstance(batch, list) or not batch:
                break
            items.extend(batch)
            if len(batch) < per_page:
                break
            page += 1
        return items[:max_items]

    def search_issues(
        self,
        query: str,
        *,
        max_items: int = 100,
        per_page: int = 100,
    ) -> tuple[int, list[Any]]:
        """Run an issue/PR search and return ``(total_count, items)``."""
        total = 0
        items: list[Any] = []
        page = 1
        while len(items) < max_items:
            data = self.get(
                "/search/issues",
                {
                    "q": query,
                    "per_page": per_page,
                    "page": page,
                    "sort": "created",
                    "order": "desc",
                },
            )
            if not isinstance(data, dict):
                raise GitHubError("Unexpected GitHub search response")
            total = int(data.get("total_count", 0))
            batch = data.get("items") or []
            if not batch:
                break
            items.extend(batch)
            if len(items) >= total or len(batch) < per_page:
                break
            page += 1
        return total, items[:max_items]
