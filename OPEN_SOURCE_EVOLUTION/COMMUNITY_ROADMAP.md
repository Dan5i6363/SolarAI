# Community and maintenance roadmap

This plan is a set of review targets. It does not promise adoption, contributors, a release date or program eligibility.

## Genuine contribution areas

### SolarAI starter task: test OpenModelica MAT replay imports

- **Problem:** MAT replay is optional and needs reproducible regression coverage that does not depend on a local OpenModelica installation or physical hardware.
- **Expected behavior:** Read a small temporary MAT fixture, map named time/voltage/current channels to canonical telemetry, preserve ordering, and return clear errors for missing channels, malformed input or missing SciPy.
- **Acceptance criteria:** A valid fixture and each failure case are covered; no large generated result is committed; `ruff check .` and `pytest -q` pass.
- **Relevant files:** `simulation/data_sources.py`, `simulation/openmodelica_reader.py`, `tests/test_sources.py`, `requirements-optional.txt`.
- **Difficulty:** Beginner to intermediate Python/data handling.
- **GitHub status:** A proposed issue body with `good first issue` and `help wanted` labels was prepared, but the connected GitHub integration returned HTTP 403 (`Resource not accessible by integration`) on issue creation. No public issue exists yet. The repository's baseline labels included both labels.

Other real areas include fixtures for documented OpenModelica signal-name variants, tests for hardware adapter reconnect and malformed packets, and platform-specific install troubleshooting. These tasks should be opened only when an owner can review the result and keep the test environment current.

## Upstream contribution opportunity

- **Repository:** [pvlib/pvlib-python](https://github.com/pvlib/pvlib-python)
- **Issue:** [#3022 — `read_solrad` selects the Madison layout from the file path](https://github.com/pvlib/pvlib-python/issues/3022), observed open and updated 2026-12-20.
- **Problem:** `read_solrad` chooses a fixed-width file layout from a lowercase `msn` substring anywhere in the input path. A directory or username containing that substring can select the wrong layout, while an uppercase Madison filename can select the standard layout.
- **Likely approach:** Use the station metadata parsed from the file header to choose the layout, then verify output is independent of directory and filename. Add tests for a normal station in an `msn` directory and a Madison file with an uppercase name, and update the release note entry as requested by the repository's conventions.
- **Relevant upstream files:** `pvlib/iotools/solrad.py`, `tests/iotools/test_solrad.py`, and the current release-note location.
- **Skills and testing:** Python, fixed-width text parsing, pandas; run the focused `solrad` tests and the project's documented checks.
- **Difficulty:** Intermediate, small parsing change with regression tests.
- **Action taken:** No upstream branch or PR was created. The upstream repository is not part of the selected checkout and a proper, tested contribution would first require a clean clone, maintainer-convention checks, and a writable fork. The public issue itself contains reproduction evidence and an initial implementation direction.

## Six-month maintenance plan

| Month | Target work | Evidence to review |
| --- | --- | --- |
| 1 | Review the readiness PR, fix CI findings, validate a clean installation, finish setup and limitations documentation, and make the first tagged release only if maintainers judge it stable. | Merged changes, green CI, repeatable install, release notes if a release is justified. |
| 2 | Ask for technical feedback through the project repository and improve the demo or data replay based on reproducible reports. | Issues with reproduction steps and resolved usability defects; no assumed user count. |
| 3 | Review any external PRs carefully and make the starter issue reviewable once issue creation is available. | External contributions only if real; review quality and response time. |
| 4 | Extend useful telemetry or simulation interoperability based on documented user needs; add regression fixtures before adapters. | Tests and user reports supporting each change. |
| 5 | Improve reproducibility, platform setup and known-gap tests; update the dependency exception if Pillow publishes a fix. | Repeated environment checks, coverage of named failure paths, audit result. |
| 6 | Review repository activity, issue reports, contributors, downstream dependency data and real package or release use. Reassess maintainership and eligibility from verifiable data. | Public repository history, registry/dependency metrics if available, and documented gaps. |

## Community operating rules

- Keep synthetic output and heuristic camera results labeled as such.
- Ask for a minimal reproduction, environment and expected result in bug reports.
- Prefer small changes with tests and a documented physical-hardware boundary.
- Review dependency updates and security findings before merging.
- Use GitHub Discussions only after enabling the feature and writing clear categories; Discussions were not enabled in the baseline, so no categories are claimed as live.
- Build usage through useful software and honest documentation. Do not treat stars, downloads or contribution counts as targets to manufacture.
