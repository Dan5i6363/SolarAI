# Security policy

## Supported versions

There is no tagged release yet. Security fixes will be applied to the maintained default branch and documented in the changelog.

## Reporting a vulnerability

Please do not post credentials, private telemetry or an exploitable vulnerability in a public issue. If GitHub private vulnerability reporting is enabled for this repository, use it. Otherwise contact the maintainer privately through the [GitHub profile](https://github.com/Dan5i6363). Include the affected file or version, impact, reproduction steps and a proposed mitigation when available.

The demo is not a certified monitoring or control system. Do not connect it to equipment where an incorrect reading or recommendation could create a safety hazard.

## Dependency advisory under review

As of 2026-12-23, `pip-audit` reports [GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) in Pillow 13.0.0. The advisory has no fixed version yet and describes a crash in `ImageMath` for crafted mode-I TIFF input. SolarAI does not import Pillow or `ImageMath` in the reviewed application code; Pillow arrives through the selected dependency set. CI excludes only this advisory from its audit exit status while upstream has no fix. The scheduled audit continues to check for other findings. Remove the exception and update the dependency once a patched release is available, then verify the affected import paths and dependency resolution again.
