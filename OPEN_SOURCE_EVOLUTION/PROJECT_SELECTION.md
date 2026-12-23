# Project selection

**Selection date:** 2026-12-23 UTC

## Portfolio ranking

| Rank | Repository | Engineering value and usefulness | Existing state and risks | Decision |
| --- | --- | --- | --- | --- |
| 1 | [SolarAI](https://github.com/Dan5i6363/SolarAI) | A niche renewable-energy engineering tool combining PV/MPPT simulation, replayable telemetry, a classifier, camera heuristics and diagnostics. Its subject directly matches the maintainer's stated solar, simulation, embedded and Python experience. | Public `main` was an early prototype with no license or CI. The local checkout already contained a substantial uncommitted implementation and 105 passing tests, so its current local engineering state is ahead of the public branch. Hardware accuracy and field use are unvalidated. | **Primary project.** Improve the existing work, validate it, and publish it on `codex/oss-readiness`. |
| 2 | [internet-calling-app](https://github.com/Dan5i6363/internet-calling-app) | A real Next.js/WebRTC calling application with signaling, persistence, telephony adapters and automated tests. | More common product category, larger externally managed dependency surface and optional service integrations. It has no license, releases or public adoption evidence. Its local checkout was clean, so there is no urgent existing local implementation to preserve. | Keep as a secondary project; revisit after SolarAI has a maintainable release. |
| 3 | [daniel2025.github.io](https://github.com/Dan5i6363/daniel2025.github.io) | A small static profile site can serve as a project index. | Four small commits, no project description, no license, no testable software component. | Improve discoverability when the project pages are stable; not an open-source engineering focus. |
| 4 | [portfolio](https://github.com/Dan5i6363/portfolio) | Could eventually hold a portfolio site. | At audit time it contained only a 19-byte README, with no application implementation. | Do not invest before there is an actual portfolio implementation. |

## Why SolarAI is the strongest opportunity

SolarAI addresses a real engineering workflow: generate or import PV measurements, inspect operating behavior around maximum power point tracking, classify simulated operating conditions, replay data and expose diagnostics. The mix of electrical simulation and practical telemetry makes it more distinctive than a generic CRUD or calling demo and gives contributors concrete work in PV modeling, Python data tooling, visualization and embedded adapters.

The choice is based on the code and local state, not on the project name or README alone. The public `main` tree had working simulation, model training and dashboard modules but little test infrastructure. The local checkout added data-source abstractions, analytics, serial telemetry support and tests. Its existing project virtual environment ran **105 tests successfully** on Python 3.12.10. These local changes were already present before this mission and are still uncommitted until reviewed and included in the proposed branch.

SolarAI is not yet a validated field-monitoring product. The classifier and generated telemetry use synthetic data; camera analysis is heuristic; physical sensors, serial hardware and RF behavior have not been tested here. Those limits are now part of the project scope and docs.

## Scope

The intensive work is limited to SolarAI. The other repositories received a read-only inventory and ranking. No unrelated repository will be modified as part of this branch.
