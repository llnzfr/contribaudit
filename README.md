<p align="center">
  <img src="assets/banner.svg" alt="contribaudit banner" width="100%">
</p>

<h1 align="center">contribaudit</h1>

<p align="center">
  <a href="https://github.com/llnzfr/contribaudit/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/llnzfr/contribaudit/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green">
  <img alt="Dependencies: none" src="https://img.shields.io/badge/dependencies-none-brightgreen">
  <a href="https://github.com/llnzfr/contribaudit/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/llnzfr/contribaudit?style=flat&logo=github"></a>
  <a href="https://7owy.fun"><img alt="Support on 7owy.fun" src="https://img.shields.io/badge/%E2%98%95_support-7owy.fun-ff6f91"></a>
</p>

Audit a GitHub account against the published thresholds of the
[Claude for Open Source program](https://claude.com/contact-sales/claude-for-oss).

`contribaudit` reads public GitHub data and shows, check by check, which
requirements are met, which are not met yet, and which ones you must confirm
yourself.

> **Unofficial.** This tool is not affiliated with or endorsed by Anthropic.
> Thresholds were copied from the program page and its
> [Terms and Conditions](https://www.anthropic.com/claude-for-oss-terms) on
> 2026-12-23. Requirements can change; always check the current official terms.
> Meeting a threshold does not guarantee acceptance.

## Install

Requires Python 3.10 or newer. There are no third-party dependencies.

```sh
pip install git+https://github.com/llnzfr/contribaudit.git
```

Or from a clone:

```sh
git clone https://github.com/llnzfr/contribaudit.git
cd contribaudit
pip install -e .
```

## Usage

```sh
contribaudit YOUR_GITHUB_USERNAME
contribaudit YOUR_GITHUB_USERNAME --json
```

Set `GITHUB_TOKEN` (or pass `--token`) to raise the GitHub API rate limit from
60 to 5,000 requests per hour. No token scopes are needed for public data.

### Example output (excerpt)

```text
$ contribaudit llnzfr
contribaudit 0.1.0 - github.com/llnzfr
Generated 2026-12-23T16:15:22Z

Account
  Created 2026-02-21 (10 months ago)
  2-year account-age rule reached on 2028-02-21

General requirements (all applicants must meet these)
  [ ] GitHub account is at least 2 years old
        now: 10 months (created 2026-02-21)  |  target: 2 years or older
        note: Earliest date this rule can be met: 2028-02-21
  [ ] Public open-source activity in the last 90 days
        now: 0 qualifying event(s) in the public events feed  |  target: at least 1 (commit, pull request, review, or release)
  [ ] Maintains or contributes to at least one OSI-licensed project
        now: 0 OSI-licensed public repositories you own  |  target: at least 1
  [?] Applicant is at least 18 years old
        now: confirm manually  |  target: 18 or older (or the age of majority where you live)
  [?] Legal residence in a region where Claude.ai is offered
        now: confirm manually  |  target: eligible region, not under US export controls or sanctions

Program tracks (meet any one)
  [ ] Active contributor: merged PRs into repositories you do not own (last 12 months)
        now: 0  |  target: 100 or more
  [ ] Community builder: unique external contributors with merged PRs (last 12 months)
        now: 0 (no owned public repositories with merged PRs)  |  target: 20 or more on one repository you maintain
  [?] Maintainer: dependent repositories or packages
        now: not checked  |  target: 500+ dependent repos or 100+ dependent packages
  ... (more checks and notes)
```

Exit codes: `0` when the report is printed, `1` when the GitHub API returns an
error, `130` when the run is interrupted.

## What it checks

| Check | Source | Automatic? |
| --- | --- | --- |
| GitHub account at least 2 years old | Terms 2.3 | Yes |
| Public open-source activity in the last 90 days | Terms 2.3 | Approximate, from the public events feed |
| At least one OSI-licensed project | Terms 2.3 | Partly: licenses GitHub detects on repositories you own |
| Age 18+ and eligible residence | Terms 2.3 | No, confirm manually |
| Active contributor: 100+ merged PRs into repositories you do not own (last 12 months) | Terms 2.1 | Yes, GitHub search |
| Community builder: 20+ unique external contributors with merged PRs on one of your repositories (last 12 months) | Terms 2.1 | Yes, first 25 owned public repositories |
| Maintainer: dependents, downloads, foundation role, OpenSSF criticality | Terms 2.1 | No, check the linked sources |
| Ecosystem impact track | Terms 2.2 | No, discretionary |

## Limitations

- The tool uses public GitHub data. The public events feed keeps at most 300
  events; GitHub search returns at most 1,000 results per query.
- License detection relies on what GitHub reports for each repository.
- Only the first 25 owned public repositories are scanned for external
  contributors.
- The tool reports facts. It cannot predict Anthropic's decision.

## Development

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m contribaudit llnzfr
```

## License

MIT. See [LICENSE](LICENSE).

## Support this project

If this tool saves you time, you can support its development with crypto:

| Coin | Address |
| --- | --- |
| Bitcoin (BTC) | `bc1qnj5js9852vjmumhcdaha4mnhc7xts35s72cgwj` |
| Ethereum (ETH and EVM chains) | `0x4d294f2d6Aa0561c57BaBF7Bb232F51cC478Ccbe` |
| Solana (SOL) | `2td52UovFixDkG745QpEkVZaACpBnH1EdDWKej9oihLy` |

More about me at [7owy.fun](https://7owy.fun) · GitHub [@llnzfr](https://github.com/llnzfr).
