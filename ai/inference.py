"""Inference wrapper for the trained PV condition classifier."""
from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

import numpy as np
import torch

from ai.train import PVConditionNet
from config import settings
from simulation.pv_model import find_mpp, pv_model


@lru_cache(maxsize=4)
def _load_model(path: str, modified_ns: int, size: int):
    """Load a trusted project model once, using PyTorch's restricted loader."""
    del modified_ns, size  # These values are part of the cache key for file changes.
    bundle = torch.load(Path(path), map_location="cpu", weights_only=True)
    if not isinstance(bundle, dict):
        raise ValueError("Model file must contain a mapping of weights and metadata.")

    features = tuple(bundle["features"])
    classes = tuple(bundle["classes"])
    feature_mean = np.asarray(bundle["feature_mean"], dtype=np.float32)
    feature_std = np.asarray(bundle["feature_std"], dtype=np.float32)
    if feature_mean.shape != (len(features),) or feature_std.shape != (len(features),):
        raise ValueError("Model preprocessing statistics do not match the feature list.")
    if not np.isfinite(feature_mean).all() or not np.isfinite(feature_std).all() or (feature_std <= 0).any():
        raise ValueError("Model preprocessing statistics must be finite and standard deviations positive.")
    if not features or not classes:
        raise ValueError("Model file must declare at least one feature and class.")

    model = PVConditionNet(len(features), len(classes))
    model.load_state_dict(bundle["state_dict"])
    model.eval()
    return model, features, classes, feature_mean, feature_std


def _number(data: Mapping, field: str) -> float:
    try:
        value = float(data[field])
    except KeyError as error:
        raise ValueError(f"Measurement is missing required field {field!r}.") from error
    except (TypeError, ValueError) as error:
        raise ValueError(f"Measurement field {field!r} must be numeric.") from error
    if not np.isfinite(value):
        raise ValueError(f"Measurement field {field!r} must be finite.")
    return value


def predict(measurement: Mapping, model_path: str | Path | None = None) -> dict:
    """Return a classifier result after checking the telemetry and model bundle.

    Derived efficiency values use the same empirical PV model and operating
    point calculation used by training. This keeps inference features aligned
    with the synthetic training data instead of dividing by a fixed panel size.
    """
    if not isinstance(measurement, Mapping):
        raise TypeError("measurement must be a mapping of telemetry fields to values.")

    path = Path(model_path) if model_path is not None else settings.model_path
    path = path.expanduser().resolve()
    stat = path.stat()
    model, features, classes, feature_mean, feature_std = _load_model(
        str(path), stat.st_mtime_ns, stat.st_size
    )

    data = dict(measurement)
    if "efficiency" not in data:
        irradiance = _number(data, "irradiance")
        temperature = _number(data, "temperature")
        power = _number(data, "power")
        expected_voltage, expected_current, expected_power = pv_model(irradiance, temperature)
        _, _, maximum_power = find_mpp(expected_voltage, expected_current, expected_power)
        data["efficiency"] = power / max(float(maximum_power), 0.01)
    if "power_deviation" not in data:
        data["power_deviation"] = 1.0 - _number(data, "efficiency")

    missing = [name for name in features if name not in data]
    if missing:
        names = ", ".join(repr(name) for name in missing)
        raise ValueError(f"Measurement is missing required model feature(s): {names}.")
    values = np.asarray([_number(data, name) for name in features], dtype=np.float32)
    vector = (values - feature_mean) / feature_std
    with torch.inference_mode():
        logits = model(torch.from_numpy(vector).unsqueeze(0))
        probabilities = torch.softmax(logits, dim=1)[0].numpy()
    index = int(probabilities.argmax())
    return {
        "condition": classes[index],
        "confidence": float(probabilities[index]),
        "probabilities": dict(zip(classes, map(float, probabilities))),
    }
