# Test and quality report

**Run date:** 2026-12-23 UTC
**Environment:** Windows, Python 3.12.10, existing `C:\SolarAI\.venv`.

## Results

| Check | Command | Result |
| --- | --- | --- |
| Unit and integration test suite | `python -m pytest -q --cov=ai --cov=analytics --cov=camera --cov=communication --cov=hardware --cov=simulation --cov=integration --cov=config --cov-report=term-missing` | **111 passed**, 0 failed, in 29.88 seconds. |
| Scoped line coverage | Same pytest command | **77%**: 1,933 statements, 437 missed. |
| Lint | `ruff check .` | Passed: all checks passed. |
| Dependency audit | `python -m pip_audit -r requirements.txt -r requirements-optional.txt --ignore-vuln CVE-2026-137940` | Passed with one explicitly ignored advisory; see below. |
| Common secret-pattern scan | Read-only scan of non-binary project files for common API-token and private-key patterns | No matching files. This is not a complete secret scanner. |

## Coverage interpretation

Coverage is scoped to the `ai`, `analytics`, `camera`, `communication`, `hardware` and `simulation` packages plus the root `integration.py` and `config.py` modules. It is not a measure of every dashboard or Modelica execution path. The main uncovered areas are the communication helpers (currently untested), the standalone MPPT script path, training entry points, hardware adapter error/reconnect branches, recommendation branches and some PV model boundary behavior. Coverage is reported to locate those gaps, not as a release threshold.

The suite does not require or claim a physical ESP32, serial device, solar panel, camera target, or OpenModelica installation. Hardware and field validation remain unrun. The separate pre-existing `VERIFICATION_REPORT.md` contains historic local notes; its hardware/real-simulation claims were not independently repeated in this test run.

## Dependency advisory

`pip-audit` found [GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) in Pillow 13.0.0 and no fixed version. The advisory describes a crash in `ImageMath` when processing crafted mode-I TIFF input. Reviewed SolarAI application source does not import Pillow or `ImageMath`. The CI exception names only this CVE; remove it and update the dependency after a patched release is available. The audit still checks all other reported vulnerabilities.

## CI status

The workflow is configured for pushes to `main` and `codex/**`, pull requests targeting `main`, manual dispatch and a weekly scheduled dependency audit. These results are local. No GitHub Actions run has been observed for the proposed branch yet.
