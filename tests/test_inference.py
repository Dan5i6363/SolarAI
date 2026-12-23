import numpy as np
import pytest
import torch

from ai.dataset import CLASSES, FEATURES
from ai.inference import predict
from ai.train import PVConditionNet
from simulation.source import simulate_measurement


def _write_model(path):
    model = PVConditionNet()
    bundle = {
        "state_dict": model.state_dict(),
        "feature_mean": [0.0] * len(FEATURES),
        "feature_std": [1.0] * len(FEATURES),
        "features": FEATURES,
        "classes": CLASSES,
    }
    torch.save(bundle, path)


def test_predict_reads_restricted_model_bundle(tmp_path):
    model_path = tmp_path / "model.pt"
    _write_model(model_path)

    result = predict(simulate_measurement("Normal", seed=7).to_dict(), model_path)

    assert result["condition"] in CLASSES
    assert 0.0 <= result["confidence"] <= 1.0
    assert sum(result["probabilities"].values()) == pytest.approx(1.0)


def test_predict_rejects_non_finite_telemetry(tmp_path):
    model_path = tmp_path / "model.pt"
    _write_model(model_path)
    measurement = simulate_measurement("Normal", seed=7).to_dict()
    measurement["irradiance"] = float("nan")

    with pytest.raises(ValueError, match="irradiance.*finite"):
        predict(measurement, model_path)


def test_predict_rejects_missing_required_feature(tmp_path):
    model_path = tmp_path / "model.pt"
    _write_model(model_path)
    measurement = simulate_measurement("Normal", seed=7).to_dict()
    del measurement["voltage"]

    with pytest.raises(ValueError, match="voltage"):
        predict(measurement, model_path)


def test_inference_uses_model_relative_efficiency(tmp_path, monkeypatch):
    import ai.inference as inference

    model_path = tmp_path / "model.pt"
    _write_model(model_path)
    measurement = simulate_measurement("Normal", seed=7).to_dict()
    captured = {}

    class RecordingModel:
        def __call__(self, values):
            captured["values"] = values.numpy()[0]
            return torch.tensor([[1.0, 0.0, 0.0, 0.0, 0.0]])

    monkeypatch.setattr(
        inference,
        "_load_model",
        lambda *args: (RecordingModel(), tuple(FEATURES), tuple(CLASSES), np.zeros(8), np.ones(8)),
    )
    predict(measurement, model_path)

    expected_voltage, expected_current, expected_power = inference.pv_model(
        measurement["irradiance"], measurement["temperature"]
    )
    _, _, maximum_power = inference.find_mpp(expected_voltage, expected_current, expected_power)
    assert captured["values"][FEATURES.index("efficiency")] == pytest.approx(
        measurement["power"] / maximum_power
    )
