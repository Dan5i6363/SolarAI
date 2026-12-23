# SolarAI engineering audit

**Audit date:** 2026-12-23 UTC
**Scope:** local `C:\SolarAI` checkout and the current, not-yet-merged readiness changes.

## Existing architecture

SolarAI combines an empirical PV/MPPT model, preserved Modelica/OpenModelica assets and result readers, synthetic demo telemetry, CSV replay, a PyTorch condition classifier, heuristic camera observations, optional serial telemetry adapters, deterministic analytics, and a Streamlit dashboard. The core paths are Python modules under `simulation/`, `ai/`, `analytics/`, `hardware/`, `camera/` and `dashboard/`, plus the root `integration.py` and `config.py` modules. The current dashboard can work with demo and replay sources; physical hardware use is not validated by this audit.

## Findings and changes

| Area | Finding | Change in this branch | Remaining limitation |
| --- | --- | --- | --- |
| Model loading | The inference path needed a restricted checkpoint load and predictable cache invalidation. | Inference now uses PyTorch `weights_only=True`, validates the model bundle and preprocessing arrays, and caches by resolved path, modification time and size. The first-party checkpoint stores preprocessing statistics as basic lists so restricted loading works. | Model provenance is first-party project history; no external model registry or signed artifact process exists. |
| Prediction inputs | Missing, nonnumeric or nonfinite values could flow into classifier features. | Required values and model features are checked before inference; errors identify the missing or invalid field. | Broader domain bounds for every sensor remain a task for the telemetry schema. |
| Feature parity | Inference derived efficiency using a fixed denominator while training used the PV operating-point model. | Inference now derives expected maximum power through the same empirical PV model and `find_mpp` path as training. Regression coverage checks this value. | The empirical model and classifier are not validated against field measurements. |
| Replay caching | Reusing a replay path could retain stale cached data after the file changed. | Replay cache keys now include resolved path, modification time and file size; a regression test rewrites a file and confirms the next source reads new values. | Concurrent writes during a read are not coordinated; replay files should be complete before selection. |
| Analytics robustness | Nonfinite health-score inputs could propagate through the score. | Health-score percentages are converted, checked for finiteness and bounded before scoring. Tests cover `NaN` and infinity. | Other analytics outputs still need broader property and boundary testing. |
| Dependency setup | Required, optional and development tools were mixed and unbounded. | Added base, optional and development requirement files with supported version ranges and Python 3.12 setup guidance. | These are ranges, not a lock file; resolution may change over time. CI currently checks Python 3.12 only. |
| Test and style tooling | Existing project state did not provide a standard CI path. | Added pytest settings, Ruff undefined/unused-name checks, coverage reporting, weekly dependency auditing, and Dependabot configuration. | Ruff selects the `F` rule family; formatting, static typing, and a multi-version/platform matrix are not configured. The GitHub Actions workflow has not yet run on GitHub. |
| Contributor experience | New contributors lacked a reliable setup and contribution path. | Added an accurate README, contribution and security policies, project metadata, issue forms and a PR template. | Discussions, a release, a hosted demo and additional contributors are not established. |

The local working tree already contained substantial user-authored dashboard, telemetry, analytics, hardware-adapter and test work before this mission. Those changes were preserved and reviewed as part of the combined branch. Ruff's safe unused-import cleanup was applied to project and test files, and unused local variables were removed or made meaningful.

## Security and hygiene

- The automated dependency audit found one advisory: [GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) for Pillow 13.0.0. No fixed version was listed at audit time. The advisory concerns a crash path in Pillow `ImageMath`; reviewed application source does not import Pillow or `ImageMath`. CI ignores only this identifier so the rest of the audit can run, and `SECURITY.md` records the reason and recheck condition.
- A read-only scan for common cloud/API token and private-key patterns returned no matching source files. This is a narrow pattern scan, not a guarantee that all secrets are absent. The ignored `.env` and generated/local-data rules were reviewed.
- GitHub Actions has `contents: read` permissions. No deploy credential, package publishing workflow, or paid external service was added.
- The project uses `opencv-python-headless` to avoid a GUI OpenCV installation in the server-side dashboard environment. SciPy and pyserial are optional.
- Git history reviewed for this checkout showed project commits under the account names `Dan5i6363` and `Daniel`; no bundled third-party source tree or third-party asset attribution was found in the reviewed file set. MIT was selected for this project-owned repository content. The owner should still confirm provenance for any separately supplied data, model weights or future contributions before release; this audit does not grant rights to third-party material.

## Open engineering work

1. Add tests for `communication/packet.py`, `communication/protocol.py` and `communication/simulator.py`.
2. Add deterministic tests for the `simulation/mppt.py` script path and more OpenModelica export variants.
3. Exercise hardware adapter connection, timeout, reconnect and malformed-packet branches with injected fakes; no physical device was available.
4. Test installation and dashboard startup on a clean Linux environment and another supported Python version before expanding the CI matrix.
5. Consider a pinned environment or generated lock only if maintainers can maintain it without confusing the supported dependency ranges.
6. Use field data with documented provenance before describing classifier accuracy or analytics as validated operational performance.

## Decision

The changes make the code easier to install, validate and contribute to, while keeping simulated, heuristic and hardware-backed behavior distinct. The project is suitable for a reviewed development PR, not yet for claims of field readiness or a stable tagged release.
