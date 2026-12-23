# SolarAI

SolarAI is a Python demonstration and analysis toolkit for photovoltaic operating data. It combines a simple PV/MPPT model, synthetic condition classification, replay of simulation results, telemetry validation, and a Streamlit dashboard.

**Demo values and classifier training data are synthetic. They are not measurements from a solar installation and must not be used to make field-performance or safety decisions.** Live serial input is software-supported but has not been validated against physical equipment.

## What it does

- Simulates a photovoltaic I-V/P-V curve and a perturb-and-observe MPPT run.
- Generates seeded synthetic examples for five operating labels and trains a small PyTorch classifier.
- Imports OpenModelica CSV results and maps common signal names into a canonical telemetry schema. MAT import is optional and requires SciPy.
- Replays mapped CSV data, or accepts validated newline-delimited serial telemetry when a compatible adapter is attached.
- Uses OpenCV contour and brightness heuristics to locate a panel-like region in an image. This is a visual heuristic, not an AI fault detector.
- Shows telemetry, MPPT and energy summaries, diagnostics, alerts, recommendations, historical views and downloadable reports in Streamlit.
- Includes a CRC-protected telemetry packet implementation and simulator. The repository does not implement or validate a physical LoRa radio link.

## Architecture

```mermaid
flowchart LR
  A[Seeded PV demo] --> D[Canonical telemetry]
  B[OpenModelica CSV or MAT] --> D
  C[Serial adapter] --> D
  D --> E[PV condition classifier]
  D --> F[Analytics and diagnostics]
  G[OpenCV image heuristic] --> F
  E --> H[Streamlit dashboard]
  F --> H
```

`simulation/` contains the PV model, OpenModelica readers and data sources. `ai/` contains synthetic data generation, training and inference. `hardware/` validates telemetry and wraps serial input. `analytics/` contains calculations, diagnostics and report export. `dashboard/app.py` provides the demo, replay and live views.

## Requirements

- Python 3.12
- The packages in `requirements.txt`
- Optional: SciPy for MAT-file import and pySerial for physical serial connections (`requirements-optional.txt`)
- OpenModelica is only needed if you want to run a Modelica model yourself; importing an existing CSV result does not require it.

## Install and run

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
streamlit run dashboard\app.py
```

### Linux or macOS

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
streamlit run dashboard/app.py
```

The default dashboard mode uses the bundled model and seeded synthetic demo data. To train and save a new classifier and metrics, run:

```sh
python -m ai.train --epochs 180 --seed 42
```

To run the PowerShell demo launcher on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_demo.ps1
```

## Quick start from Python

```python
from integration import run_demo

result = run_demo("Partial Shading", seed=42)
print(result["status"])
print(result["confidence"])
print(result["recommended_action"])
```

The returned measurement, visual heuristic and classifier output are still based on a synthetic demo unless you call the lower-level replay or serial source directly.

## Configuration and data

`SOLARAI_MODEL_PATH` overrides the classifier bundle used by inference. It is read from the process environment; SolarAI does not load `.env` files. Paths in the dashboard are selected through its controls.

CSV replay expects columns that can be mapped to irradiance, voltage, current, power and MPPT reference voltage. `simulation/openmodelica_reader.py` normalizes column names and reports unsupported formats or missing required signals. Inspect its mapping before relying on a new Modelica export. For MAT files, install the optional dependencies:

```sh
python -m pip install -r requirements-optional.txt
```

The serial adapter expects newline-delimited JSON or CSV telemetry accepted by `hardware/schema.py`. Configure and test a real device before selecting Live mode. No live device was available during this audit.

## Tests and quality checks

```sh
python -m pip install -r requirements-dev.txt
ruff check .
python -m pytest -q --cov=ai --cov=analytics --cov=camera --cov=communication --cov=hardware --cov=simulation --cov=integration --cov=config --cov-report=term-missing
```

GitHub Actions runs the same lint, test and dependency-audit checks on pushes and pull requests. The suite uses temporary files and mocked serial adapters; it does not require OpenModelica, a camera, a serial device or a cloud account.

## Limitations

- Training examples are generated from the included empirical simulation. Classifier scores describe only this synthetic split and are not field accuracy.
- OpenCV panel detection is a contour/brightness heuristic and can be wrong on real images.
- No real PV sensor, camera calibration, ESP32, radio link or deployment environment was available for hardware validation.
- CSV signal aliases cover common names but cannot infer every OpenModelica model's semantics. Verify the mapping for each new export.
- The serial adapter is optional and has no built-in firmware. The telemetry protocol simulator is not a claim of tested RF performance.
- The project is an engineering demonstration, not a certified monitoring, control or safety system.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for near-term engineering milestones and [OPEN_SOURCE_EVOLUTION/COMMUNITY_ROADMAP.md](OPEN_SOURCE_EVOLUTION/COMMUNITY_ROADMAP.md) for the six-month maintenance and contributor plan.

## Contributing

Bug reports, reproducible test cases and carefully scoped improvements are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Good starter areas include documenting new OpenModelica column aliases, adding fixtures for telemetry edge cases and improving cross-platform examples.

## License and citation

SolarAI is licensed under the MIT License; see [LICENSE](LICENSE). Citation metadata is in [CITATION.cff](CITATION.cff).
