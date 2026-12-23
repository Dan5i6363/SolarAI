import pandas as pd
import numpy as np
from analytics.predictive import analyze_predictive_trends

def test_empty_dataset():
    df = pd.DataFrame()
    res = analyze_predictive_trends(df)
    assert res["prediction_status"] == "INSUFFICIENT DATA"

def test_missing_irradiance():
    df = pd.DataFrame({"power": [100]*20})
    res = analyze_predictive_trends(df)
    assert res["prediction_status"] == "INSUFFICIENT DATA"

def test_insufficient_active_data():
    df = pd.DataFrame({"irradiance": [5.0]*20, "power": [0]*20})
    res = analyze_predictive_trends(df)
    assert res["prediction_status"] == "INSUFFICIENT DATA"

def test_stable_system():
    df = pd.DataFrame({
        "irradiance": [1000.0]*20,
        "performance_ratio": [0.9]*20,
        "power_loss": [10.0]*20,
        "health_score": [100.0]*20,
        "voltage": [20.0]*20,
        "mppt_reference_voltage": [20.0]*20,
        "time": np.arange(20)
    })
    res = analyze_predictive_trends(df)
    assert res["prediction_status"] == "NORMAL"
    assert res["degradation_indicator"] == 0

def test_declining_pr_watch():
    df = pd.DataFrame({
        "irradiance": [1000.0]*20,
        "performance_ratio": [0.9]*10 + [0.8]*10,
        "power_loss": [10.0]*20,
        "health_score": [100.0]*20,
        "voltage": [20.0]*20,
        "mppt_reference_voltage": [20.0]*20,
        "time": np.arange(20)
    })
    res = analyze_predictive_trends(df)
    assert res["prediction_status"] == "WATCH"
    assert res["degradation_indicator"] == 30
    assert res["trends"]["Performance Ratio"]["direction"] == "DECLINING"

def test_high_risk():
    df = pd.DataFrame({
        "irradiance": [1000.0]*20,
        "performance_ratio": [0.9]*10 + [0.7]*10,
        "power_loss": [10.0]*10 + [50.0]*10,
        "health_score": [100.0]*10 + [60.0]*10,
        "voltage": [20.0]*10 + [15.0]*10,
        "mppt_reference_voltage": [20.0]*20,
        "time": np.arange(20)
    })
    # Events increasing in the second half
    events = [{"timestamp_start": 15, "severity": "HIGH"}] * 5
    res = analyze_predictive_trends(df, events)
    assert res["prediction_status"] == "HIGH RISK"
    assert res["degradation_indicator"] >= 70

def test_early_warning_no_events():
    df = pd.DataFrame({
        "irradiance": [1000.0]*20,
        "performance_ratio": [0.9]*10 + [0.7]*10,
        "power_loss": [10.0]*10 + [50.0]*10,
        "health_score": [100.0]*10 + [60.0]*10,
        "voltage": [20.0]*10 + [15.0]*10,
        "mppt_reference_voltage": [20.0]*20,
        "time": np.arange(20)
    })
    res = analyze_predictive_trends(df)
    assert res["prediction_status"] == "EARLY WARNING"

def test_hints():
    df = pd.DataFrame({
        "irradiance": [1000.0]*20,
        "performance_ratio": [0.9]*10 + [0.7]*10,
        "power_loss": [10.0]*20,
        "health_score": [100.0]*20,
        "voltage": [20.0]*20,
        "mppt_reference_voltage": [20.0]*20,
        "time": np.arange(20)
    })
    res = analyze_predictive_trends(df)
    assert any("stable solar resource" in hint for hint in res["hints"])
