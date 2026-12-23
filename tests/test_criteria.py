import unittest

from contribaudit.criteria import (
    add_years,
    format_age,
    is_osi_licensed,
    merged_in_window,
    parse_timestamp,
    unique_external_authors,
)


def dt(text):
    return parse_timestamp(text)


class AccountAgeTests(unittest.TestCase):
    def test_format_age(self):
        created = dt("2026-02-21T17:13:20Z")
        self.assertEqual(format_age(created, dt("2026-12-23T16:00:00Z")), "10 months")
        self.assertEqual(format_age(created, dt("2028-02-21T17:13:20Z")), "2 years")
        self.assertEqual(format_age(created, dt("2026-02-21T17:13:20Z")), "0 months")
        self.assertEqual(format_age(created, dt("2026-03-21T17:13:20Z")), "1 month")

    def test_add_years_clamps_leap_day(self):
        self.assertEqual(
            add_years(dt("2024-02-29T00:00:00Z"), 2).date().isoformat(), "2026-02-28"
        )

    def test_two_year_boundary(self):
        created = dt("2026-02-21T17:13:20Z")
        boundary = add_years(created, 2)
        self.assertEqual(boundary.isoformat(), "2028-02-21T17:13:20+00:00")
        self.assertFalse(dt("2028-02-21T17:13:19Z") >= boundary)
        self.assertTrue(dt("2028-02-21T17:13:20Z") >= boundary)


class LicenseTests(unittest.TestCase):
    def test_osi_license_requires_non_fork_and_known_spdx(self):
        self.assertTrue(is_osi_licensed({"fork": False, "license": {"spdx_id": "MIT"}}))
        self.assertTrue(
            is_osi_licensed({"fork": False, "license": {"spdx_id": "Apache-2.0"}})
        )
        self.assertFalse(is_osi_licensed({"fork": True, "license": {"spdx_id": "MIT"}}))
        self.assertFalse(
            is_osi_licensed({"fork": False, "license": {"spdx_id": "NOASSERTION"}})
        )
        self.assertFalse(is_osi_licensed({"fork": False, "license": None}))
        self.assertFalse(is_osi_licensed({"fork": False, "license": {"spdx_id": "CC0-1.0"}}))


class MergeWindowTests(unittest.TestCase):
    def test_merged_in_window_filters_by_merged_at(self):
        since = dt("2025-12-23T00:00:00Z")
        items = [
            {"pull_request": {"merged_at": "2026-06-01T00:00:00Z"}},
            {"pull_request": {"merged_at": "2025-12-22T23:59:59Z"}},
            {"pull_request": {"merged_at": None}},
            {"pull_request": {}},
        ]
        kept = merged_in_window(items, since)
        self.assertEqual(len(kept), 1)


class ContributorTests(unittest.TestCase):
    def test_unique_external_authors_skips_owner_and_bots(self):
        items = [
            {"user": {"login": "Alice"}},
            {"user": {"login": "alice"}},
            {"user": {"login": "OWNER"}},
            {"user": {"login": "dependabot[bot]", "type": "Bot"}},
            {"user": {"login": "helper[bot]", "type": "User"}},
            {"user": {"login": "bot-account", "type": "Bot"}},
            {},
        ]
        self.assertEqual(unique_external_authors(items, "owner"), {"alice"})


if __name__ == "__main__":
    unittest.main()
