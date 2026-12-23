# Contributing

Thanks for considering a contribution. Please keep changes focused, reproducible and honest about what has and has not been tested.

## Setup

Use Python 3.12 and follow the install steps in the README. For linting and coverage tools, install `requirements-dev.txt`. Optional MAT and serial support is in `requirements-optional.txt`.

## Before opening a pull request

1. Open or update an issue when a change affects behavior or adds a substantial feature.
2. Add or update tests that exercise the behavior, including relevant invalid input or failure cases.
3. Run `ruff check .` and `python -m pytest -q`.
4. Explain tests that require physical hardware or OpenModelica and report them as unrun when those systems are unavailable.
5. Update docs when commands, supported formats or limitations change.

## Project conventions

- Keep demo and synthetic results clearly labeled.
- Do not claim physical, safety or field validation from synthetic tests.
- Keep hardware integrations optional and injectable so the suite can run without a device.
- Prefer small changes that preserve the existing PV and MPPT model behavior.
- Do not commit `.env` files, credentials, local captures, generated exports or virtual environments.

## Pull requests

Include the problem, approach, user-visible effects, tests run and any known limitation. Keep unrelated formatting changes out of functional PRs. A maintainer may ask for a narrower patch or additional evidence before merging.

## Useful starter areas

- Add a test fixture for a documented OpenModelica signal naming variant.
- Improve validation tests for malformed or out-of-range telemetry.
- Add cross-platform troubleshooting for an existing installation step.
- Improve explanation text for an analytics result, with a test for its inputs and output.
