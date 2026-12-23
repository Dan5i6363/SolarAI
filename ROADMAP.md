# Roadmap

This roadmap is a working plan, not a promise of features or adoption.

## Near term

- Review the first contributor pull request and resolve any CI or review findings.
- Add validated fixtures from additional OpenModelica CSV exports, with the source model and signal meanings documented.
- Improve telemetry and replay error messages based on reproducible user reports.
- Keep generated data and classifier limitations explicit; do not present synthetic metrics as field accuracy.

## Later

- Add an optional, documented schema for third-party telemetry adapters.
- Add a repeatable hardware-in-the-loop test plan before claiming serial or radio support is field-ready.
- Consider a release only after installation and examples have been tested on supported platforms.
- Revisit documentation and contributor priorities using actual user feedback.

## Out of scope until evidence supports it

- Claims of field-grade fault detection or validated energy forecasts.
- Shipping firmware or claiming RF performance without hardware tests.
- Publishing a package solely to create download metrics.
- Adding cloud services that require paid accounts or recurring spend.
