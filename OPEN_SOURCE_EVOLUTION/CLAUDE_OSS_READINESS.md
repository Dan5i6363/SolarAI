# Claude for Open Source readiness

**Assessment date:** 2026-12-23 UTC
**Recommendation:** An application is not currently supported by the available public evidence.

The current official [Claude for Open Source program page](https://claude.com/contact-sales/claude-for-oss) and [terms](https://www.anthropic.com/claude-for-oss-terms) were checked for this assessment. The program's published maintainer criteria include 500 dependent repositories, 100 dependent packages, 200,000 combined monthly package downloads, recognized maintainer status, 100 merged PRs to projects outside the applicant's ownership during 12 months, 20 unique external merged contributors to a maintained project during 12 months, or an OpenSSF criticality score of at least 0.4. An ecosystem-impact route is discretionary. Meeting a minimum does not guarantee approval.

## General requirements

| Requirement | Status | Evidence / next step |
| --- | --- | --- |
| GitHub account at least two years old | **Verified met** | Public account created 2024-05-06; age is more than two years on the assessment date. [GitHub profile](https://github.com/Dan5i6363) |
| Account in good standing | **Not publicly verifiable** | Public profile and repository reads work, but no reliable public standing flag was available. The account holder must confirm this. |
| Recent public GitHub activity in the preceding 90 days | **Verified met** | Public commit `1b37079` in `internet-calling-app` on 2026-10-28, 56 days before assessment. [Commit](https://github.com/Dan5i6363/internet-calling-app/commit/1b37079) |
| Maintain or contribute to an OSI-licensed project | **Not met on the current public default branches** | None of the four inventoried public repositories declared a license at baseline. This branch adds MIT to SolarAI, but it has not been merged into the public default branch. |
| Natural person, age of majority, eligible country/residence, and no disqualifying affiliation | **Requires account-holder confirmation** | These personal facts are not inferable from public GitHub information. |

## Maintainer and contributor routes

| Route | Current evidence | Assessment |
| --- | --- | --- |
| Package adoption: 500 dependent repos, 100 dependent packages, or 200,000 monthly downloads | No qualifying package or dependency count was verified. GitHub's dependency graph metrics were unavailable to the connected integration. | **No evidence for threshold.** Missing data is not interpreted as zero. |
| Recognized core contributor | No recognized project maintainer/committer listing was found in the inventoried portfolio. | **No qualifying evidence found.** Third-party rosters were not exhaustively searched. |
| 100 merged PRs to public repositories not owned during prior 12 months | The searched public history returned one merged PR in the owner's SolarAI repository and no qualifying external PRs. | **Not met on searched evidence.** [Search query](https://github.com/search?q=author%3ADan5i6363+is%3Amerged+created%3A2025-12-23..2026-12-23&type=pullrequests) |
| 20 unique external contributors with merged PRs to a maintained repository during prior 12 months | No external merged contributors were observed in the inventoried repositories. | **Not met on searched evidence.** |
| OpenSSF criticality score >= 0.4 | No current score was available. The OpenSSF criticality project reported public infrastructure was not running since May 2026, with its last successful run in July 2025. | **Unavailable.** No score is inferred. [Project status](https://github.com/ossf/criticality_score) |
| Discretionary Ecosystem Impact Track | SolarAI had one star and no forks at baseline; no downstream package/dependency metric or broad external use evidence was verified. | **Insufficient evidence for a strong impact case.** Counts do not establish that no one uses the project. |

## Honest next steps

1. Merge the reviewed license and engineering changes before describing SolarAI's default branch as OSI-licensed.
2. Confirm personal program conditions directly, including residence, age and account standing.
3. Publish useful, tested work and contribute to upstream projects for engineering reasons; do not set numerical PR targets.
4. Recheck public dependency, registry, contributor and criticality evidence after real adoption exists.

Do not apply on the evidence collected here. This is an evidence assessment, not a determination by Anthropic, and it makes no claim about acceptance.
