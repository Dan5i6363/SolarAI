# Open source baseline audit

**Audit date:** 2026-12-23 UTC
**GitHub account:** [Dan5i6363](https://github.com/Dan5i6363)

This is the read-only baseline captured before the current mission's repository changes. Public GitHub data was checked through the connected GitHub integration and GitHub's public REST API. The GitHub CLI is not installed in this environment, so `gh auth status` could not be run. The connected GitHub integration could read the account's public repositories and repository metadata.

## Public repository inventory

The account search returned four public repositories.

| Repository | Default branch | Language / contents observed | Created | Last public push | Stars / forks | License | Releases / tags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [SolarAI](https://github.com/Dan5i6363/SolarAI) | `main` | Python, Modelica, PowerShell, Batch; PV model, MPPT simulation, synthetic classifier, CV demo, dashboard, telemetry and replay code | 2026-08-23 | 2026-08-25 | 1 / 0 | None declared |
| [internet-calling-app](https://github.com/Dan5i6363/internet-calling-app) | `master` | TypeScript, JavaScript, CSS; Next.js, WebRTC, signaling, PostgreSQL/Neon, telephony adapters, tests | 2026-10-28 | 2026-10-28 | 0 / 0 | None declared |
| [portfolio](https://github.com/Dan5i6363/portfolio) | `main` | A 19-byte README only (`my bio`) | 2026-04-28 | 2026-04-28 | 0 / 0 | None declared |
| [daniel2025.github.io](https://github.com/Dan5i6363/daniel2025.github.io) | `main` | Static HTML profile site | 2025-06-19 | 2025-06-20 | 0 / 0 | None declared |

SolarAI had `main` and `development` branches; `internet-calling-app` had `master`; the two profile repositories had `main`. No tags or published releases were found in the checked repositories. None had a public description or topics except `portfolio`'s description, `my bio`. No repository had GitHub Discussions enabled. `daniel2025.github.io` had GitHub Pages enabled. The inventory does not include private repositories or other GitHub accounts.

## Local workspace inventory

- `C:\SolarAI` is a local checkout of `Dan5i6363/SolarAI` on `main`, at the same commit as `origin/main` (`458c735`, 2026-08-25). Before this mission it already had two modified tracked files and substantial untracked source and test work. Its status was recorded before edits; these changes were retained. Its existing `.venv` is Python 3.12.10.
- `C:\Users\Daniel\internet-calling-app` is a clean local checkout on `master`, at public commit `1b37079` (2026-10-28).
- No local checkouts of `portfolio` or `daniel2025.github.io` were found in the top-level profile scan.
- Other local repositories and agent/test worktrees exist, including an `agy-source` checkout of `google-antigravity/antigravity-cli` and `agy-x`, which has no remote configured. They are not repositories in the public inventory for `Dan5i6363` and were not considered owned portfolio projects.

## Public activity and repository state

The GitHub account was created on 2024-05-06. On the audit date it was more than two years old. The profile and public API were accessible; GitHub does not expose a reliable public account-standing field, so standing is **unverified**, not assumed good or bad.

The last public commit to `internet-calling-app` was on 2026-10-28, 56 days before this audit. This verifies public contribution activity in the preceding 90 days. The latest public SolarAI commit was 2026-08-25, outside that 90-day window. Local uncommitted work is not public activity and was not counted.

The current public SolarAI default branch was `458c735` and its only merged PR in the available repository history was authored by the account owner. The queried 12-month authored-PR search returned one merged PR, in SolarAI, and no merged PR to an externally owned repository. `internet-calling-app` had no public PRs in the checked history. No external merged contributors were found in the four-repository portfolio. A search result or endpoint omission is not treated as proof about private or inaccessible activity.

## Claude for Open Source eligibility baseline

Anthropic's current terms require every general condition plus at least one maintainer-track criterion, or a discretionary ecosystem-impact case. The public page and terms are linked below. They state that thresholds are minimums for consideration and do not guarantee approval.

| Criterion | Baseline position | Evidence and gap |
| --- | --- | --- |
| GitHub account at least two years old | **Verified met** | Public account API reports creation on 2024-05-06; age on 2026-12-23 is over two years. [Profile](https://github.com/Dan5i6363) |
| Account in good standing | **Unavailable** | Public profile and repository reads work, but a public standing flag is not exposed. |
| Public open-source activity in prior 90 days | **Verified met** | `internet-calling-app` commit `1b37079` on 2026-10-28. [Commit](https://github.com/Dan5i6363/internet-calling-app/commit/1b37079) |
| Maintain or contribute to an OSI-licensed project | **Not met in the inventoried portfolio** | GitHub reports no license for any of the four public repositories. A repository with no license is not treated as open source. |
| Natural person; age of majority; eligible residence; not Anthropic-affiliated | **Not publicly verifiable** | These are personal facts and are not inferred from public GitHub metadata. |
| 500+ dependent repositories or 100+ dependent packages | **Unavailable / no evidence** | GitHub dependency-graph counts were not exposed by the connected integration. Missing data is not counted as zero. |
| 200,000+ combined monthly package downloads | **Unavailable / no evidence** | No published package was identified in the four repositories' manifests or releases. No qualifying registry metric was verified; no package count is inferred from that absence. |
| Listed committer or maintainer of a recognized foundation or language project | **No qualifying evidence found** | The public portfolio shows no such listing. This is not a comprehensive check of third-party project rosters. |
| 100+ merged PRs to public repositories not owned in prior 12 months | **Not met on searched public evidence** | Search returned one merged PR in the period, to the owner's SolarAI repository; zero qualifying external PRs were observed. [PR search](https://github.com/search?q=author%3ADan5i6363+is%3Amerged+created%3A2025-12-23..2026-12-23&type=pullrequests) |
| 20+ unique external contributors with merged PRs to a maintained repository in prior 12 months | **Not met on searched public evidence** | SolarAI's observed merged PR was owner-authored; no external merged contributors were observed in the portfolio. |
| OpenSSF criticality score at least 0.4 | **Unavailable** | The OpenSSF criticality project reports its public infrastructure has not been running since May 2026 and its last successful run was July 2025. No current score was verified; the gap is unknown rather than zero. |
| Discretionary Ecosystem Impact Track | **No supporting adoption evidence yet** | SolarAI had one star and no forks; the portfolio had no verified package or downstream-dependency metric. These counts do not establish absence of all usage, but do not support a strong impact claim. |

## Baseline conclusion

At baseline, the account met the age and recent-public-activity checks, but none of the four repositories declared an OSI-approved license and no maintainer-track threshold was verified. A strong, evidence-backed application was not reasonable on the baseline data. The profile standing and personal eligibility requirements remain for the account holder to confirm. No adoption metric is represented as zero unless the public result directly showed zero.

## Sources

- [Claude for Open Source program](https://claude.com/contact-sales/claude-for-oss)
- [Claude for Open Source Terms and Conditions](https://www.anthropic.com/claude-for-oss-terms)
- [GitHub profile](https://github.com/Dan5i6363)
- [SolarAI repository](https://github.com/Dan5i6363/SolarAI)
- [internet-calling-app repository](https://github.com/Dan5i6363/internet-calling-app)
- [OpenSSF criticality score project](https://github.com/ossf/criticality_score)
