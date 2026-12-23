import pandas as pd
import numpy as np
from analytics.visualization import prepare_visualization_data, prepare_cumulative_energy, extract_fault_timeline

def test_prepare_empty():
    assert prepare_visualization_data(pd.DataFrame()).empty
    assert prepare_cumulative_energy(pd.DataFrame()).empty

def test_prepare_missing_columns():
    df = pd.DataFrame({"irradiance": [1000.0]})
    res = prepare_visualization_data(df)
    assert "power" in res.columns
    assert np.isnan(res["power"].iloc[0])

def test_prepare_downsampling():
    df = pd.DataFrame({
        "time": np.arange(5000),
        "power": np.random.rand(5000)
    })
    res = prepare_visualization_data(df, max_points=1000)
    assert len(res) <= 1001

def test_prepare_nan_infinity():
    df = pd.DataFrame({
        "time": [1, 2],
        "power": [np.inf, -np.inf],
        "voltage": [10.0, np.nan]
    })
    res = prepare_visualization_data(df)
    assert np.isnan(res["power"].iloc[0])
    assert np.isnan(res["power"].iloc[1])

def test_prepare_cumulative_energy():
    df = pd.DataFrame({
        "time": [0, 3600, 7200], # 1 hour intervals
        "power": [100.0, 100.0, 100.0],
        "expected_power": [120.0, 120.0, 120.0]
    })
    res = prepare_cumulative_energy(df)
    assert res["actual_energy_wh"].iloc[2] == 200.0
    assert res["expected_energy_wh"].iloc[2] == 240.0

def test_extract_fault_timeline():
    events = [
        {"timestamp_start": 100, "severity": "HIGH", "condition": "Fault", "duration": 50},
        {"timestamp_start": 200, "severity": "LOW", "condition": "Shading", "duration": 20}
    ]
    df = extract_fault_timeline(events)
    assert len(df) == 2
    assert df["severity"].iloc[0] == "HIGH"
