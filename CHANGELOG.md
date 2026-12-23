# Changelog

## 0.1.0 - 2026-12-23

First release.

- Audits the general requirements that can be read from public GitHub data:
  account age (two years), recent public activity (90 days), and projects with
  a detected OSI-approved license.
- Audits two program tracks: merged pull requests into repositories you do not
  own (last 12 months) and unique external contributors with merged pull
  requests on repositories you own (last 12 months).
- Lists the remaining tracks and requirements as manual checks.
- Adds `--json` output and a `--token` option (or `GITHUB_TOKEN` / `GH_TOKEN`).
- Has no runtime dependencies and is tested on Python 3.10 to 3.13.
