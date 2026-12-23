import pandas as pd
import numpy as np
from analytics.historical import analyze_historical_trends

def test_historical_empty():
    res = analyze_historical_trends(pd.DataFrame())
    assert res["trend_direction"] == "INSUFFICIENT_DATA"
    assert res["operating_conditions"]["total_duration_hours"] == 0.0

def test_historical_normal():
    data = {
        "time": np.arange(0, 100, 1),
        "irradiance": np.full(100, 1000.0),
        "power": np.full(100, 200.0),
        "voltage": np.full(100, 20.0),
        "current": np.full(100, 10.0),
        "temperature": np.full(100, 25.0)
    }
    df = pd.DataFrame(data)
    res = analyze_historical_trends(df)
    
    assert res["trend_direction"] == "STABLE"
    assert res["statistics"]["power"]["mean"] == 200.0
    assert res["operating_conditions"]["day_duration_hours"] > 0
    assert res["operating_conditions"]["night_duration_hours"] == 0.0
    assert res["operating_conditions"]["underperformance_hours"] == 0.0 # expected is ~209, actual 200... PR = 200/209 = 0.95. Wait, underperf is PR < 0.7. So it should be 0.
    
def test_historical_trend_declining():
    # Simulate declining PR
    # PR goes from 1.0 to 0.5 over 100 samples
    irr = np.full(100, 1000.0)
    exp_p = 1000.0 * 0.20 * 1.05
    powers = np.linspace(exp_p, exp_p * 0.5, 100)
    
    df = pd.DataFrame({
        "time": np.arange(100),
        "irradiance": irr,
        "power": powers,
        "temperature": np.full(100, 25.0)
    })
    res = analyze_historical_trends(df)
    assert res["trend_direction"] == "DECLINING"
    
def test_historical_trend_improving():
    irr = np.full(100, 1000.0)
    exp_p = 1000.0 * 0.20 * 1.05
    powers = np.linspace(exp_p * 0.5, exp_p, 100)
    
    df = pd.DataFrame({
        "time": np.arange(100),
        "irradiance": irr,
        "power": powers,
        "temperature": np.full(100, 25.0)
    })
    res = analyze_historical_trends(df)
    assert res["trend_direction"] == "IMPROVING"

def test_historical_nan_handling():
    df = pd.DataFrame({
        "time": [0, 1, 2],
        "irradiance": [1000.0, np.nan, np.inf],
        "power": [200.0, 200.0, -np.inf]
    })
    res = analyze_historical_trends(df)
    assert not np.isnan(res["statistics"]["irradiance"]["mean"])
    assert not np.isinf(res["statistics"]["power"]["mean"])
    
def test_historical_irregular_timestamps():
    df = pd.DataFrame({
        "time": [0, 10, 5, 20], # jumps backwards at index 2
        "irradiance": [1000]*4,
        "power": [200]*4
    })
    res = analyze_historical_trends(df)
    # diffs: 10, -5, 15
    # negative diff handled by setting to 1.0
    # diffs used: 10, 1.0, 15
    assert res["operating_conditions"]["total_duration_hours"] == (10+1+15)/3600.0
