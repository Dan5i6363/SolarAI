from __future__ import annotations
import pytest
from analytics.calculations import (
    calculate_power_statistics,
    calculate_simulated_energy,
    calculate_signal_statistics,
    calculate_mppt_performance,
)

def test_calculate_power_statistics():
    stats = calculate_power_statistics([10.0, 15.0, 20.0])
    assert stats["instantaneous_power_w"] == 20.0
    assert stats["average_power_w"] == 15.0
    assert stats["peak_power_w"] == 20.0
    
    empty_stats = calculate_power_statistics([])
    assert empty_stats["peak_power_w"] == 0.0

def test_calculate_simulated_energy():
    # 3 hours at 10W, 15W, 20W
    stats = calculate_simulated_energy([10.0, 15.0, 20.0], time_delta_hours=1.0)
    assert stats["simulated_energy_wh"] == 45.0
    assert stats["simulated_daily_energy_wh"] == 45.0
    
    empty_stats = calculate_simulated_energy([])
    assert empty_stats["simulated_energy_wh"] == 0.0

def test_calculate_signal_statistics():
    stats = calculate_signal_statistics([1.0, 2.0, 3.0], "voltage")
    assert stats["voltage_min"] == 1.0
    assert stats["voltage_max"] == 3.0
    assert stats["voltage_avg"] == 2.0
    
    empty_stats = calculate_signal_statistics([], "current")
    assert empty_stats["current_min"] == 0.0

def test_calculate_mppt_performance():
    # 18V * 1A = 18W. Expected = 20W
    stats = calculate_mppt_performance(18.0, 1.0, 18.2, 20.0)
    assert stats["power_tracking_ratio"] == 18.0 / 20.0
    assert stats["operating_voltage_deviation"] == pytest.approx(0.2)
    
    # 0 expected pmp
    stats2 = calculate_mppt_performance(18.0, 1.0, 18.2, 0.0)
    assert stats2["power_tracking_ratio"] == 0.0

from analytics.calculations import calculate_expected_power, calculate_performance_ratio
import math

def test_calculate_expected_power():
    # Normal operation
    assert calculate_expected_power(1000.0, 25.0) == 20.0
    
    # Low irradiance
    assert calculate_expected_power(500.0, 25.0) == 10.0
    
    # High temp (loss)
    assert calculate_expected_power(1000.0, 50.0) < 20.0
    
    # Missing/invalid
    assert calculate_expected_power(-100.0, 25.0) == 0.0

def test_calculate_performance_ratio():
    # Normal
    res = calculate_performance_ratio(19.0, 20.0)
    assert res["performance_ratio"] == 0.95
    assert res["power_loss_w"] == 1.0
    
    # Reduced output
    res2 = calculate_performance_ratio(10.0, 20.0)
    assert res2["performance_ratio"] == 0.5
    
    # Zero expected
    res3 = calculate_performance_ratio(5.0, 0.0)
    assert res3["performance_ratio"] == 1.0

from analytics.calculations import calculate_health_score

def test_calculate_health_score():
    # Perfect score
    res1 = calculate_health_score(1.0, 1.0, "Normal", "PANEL REGION LOCATED")
    assert res1["health_score"] == 100
    assert res1["electrical_score"] == 100
    assert res1["mppt_score"] == 100
    assert res1["ai_score"] == 100
    assert res1["cv_score"] == 100
    assert "System is operating normally" in res1["explanation"][0]
    
    # Reduced PR and shading
    res2 = calculate_health_score(0.8, 0.95, "Partial Shading", "VISUALLY DIM")
    assert res2["health_score"] < 100
    assert res2["electrical_score"] == 80
    assert res2["mppt_score"] == 95
    assert res2["ai_score"] == 60
    assert res2["cv_score"] == 70
    assert any("Partial Shading" in r for r in res2["explanation"])
    
    # Boundary test (negative inputs)
    res3 = calculate_health_score(-0.1, -0.5, "Possible Fault", "PANEL NOT LOCATED")
    assert res3["electrical_score"] == 0
    assert res3["mppt_score"] == 0
    assert res3["health_score"] == round((0 * 0.4) + (0 * 0.2) + (20 * 0.3) + (0 * 0.1))

def test_health_score_missing_data():
    res = calculate_health_score(float('nan'), float('nan'), "Unknown", "Unknown")
    assert res["electrical_score"] == 0
    assert res["mppt_score"] == 0
    assert res["health_score"] == 20
    assert all(isinstance(res[key], int) for key in ("health_score", "electrical_score", "mppt_score"))


def test_health_score_infinite_data_is_bounded():
    res = calculate_health_score(float("inf"), float("-inf"), "Normal", "PANEL REGION LOCATED")
    assert res["electrical_score"] == 0
    assert res["mppt_score"] == 0
    assert res["health_score"] == 40

from analytics.explanations import generate_explanation

def test_generate_explanation():
    health = {"health_score": 76, "explanation": ["Reduced PR"]}
    pr_stats = {"performance_ratio": 0.82, "power_loss_w": 3.6}
    mppt_stats = {"power_tracking_ratio": 0.98, "operating_voltage_deviation": 0.2}
    
    expl = generate_explanation(
        "Partial Shading", 0.84, "MEDIUM", "Inspect the panel for nearby shadows or obstructions.",
        pr_stats, mppt_stats, "PANEL REGION LOCATED", health
    )
    
    hr = expl["human_readable"]
    assert "SolarAI detected Partial Shading with 84% confidence." in hr
    assert "MPPT tracking remains stable" in hr
    assert "76/100" in hr
    assert "reduced power production consistent with partial shading" in hr
    assert "Inspect the panel" in hr
    assert expl["structured"]["condition"] == "Partial Shading"

def test_generate_explanation_low_irradiance():
    expl = generate_explanation(
        "Low Irradiance", 0.99, "LOW", "Confirm weather.",
        {"performance_ratio": 0.99}, {"power_tracking_ratio": 0.99, "operating_voltage_deviation": 0.1},
        "VISUALLY DIM", {"health_score": 100}
    )
    assert "visually dim" in expl["human_readable"]
    assert "low ambient light" in expl["human_readable"]

from analytics.mppt import analyze_mppt_performance

def test_mppt_ideal():
    history = [
        {"power": 19.5, "expected_power": 20.0, "voltage": 18.0, "mppt_reference_voltage": 18.0, "irradiance": 1000},
        {"power": 19.6, "expected_power": 20.0, "voltage": 18.1, "mppt_reference_voltage": 18.1, "irradiance": 1000}
    ]
    res = analyze_mppt_performance(history)
    assert res["status"] == "OK"
    assert res["grade"] in ["A", "B"]
    assert res["stability"] == "STABLE"

def test_mppt_oscillating():
    history = [
        {"power": 19.5, "expected_power": 20.0, "voltage": 18.0, "mppt_reference_voltage": 18.0, "irradiance": 1000},
        {"power": 15.0, "expected_power": 20.0, "voltage": 14.0, "mppt_reference_voltage": 18.0, "irradiance": 1000},
        {"power": 19.0, "expected_power": 20.0, "voltage": 19.0, "mppt_reference_voltage": 18.0, "irradiance": 1000}
    ]
    res = analyze_mppt_performance(history)
    assert "OSCILLATION" in res["stability"]

def test_mppt_zero_irradiance():
    history = [
        {"power": 0.0, "expected_power": 0.0, "voltage": 0.0, "mppt_reference_voltage": 0.0, "irradiance": 5.0}
    ]
    res = analyze_mppt_performance(history)
    assert res["status"] == "ZERO_IRRADIANCE"

def test_mppt_missing_data():
    res = analyze_mppt_performance([])
    assert res["status"] == "MISSING_DATA"
    
    # Missing reference
    history2 = [
        {"power": 19.5, "expected_power": 20.0, "voltage": 18.0, "irradiance": 1000}
    ]
    res2 = analyze_mppt_performance(history2)
    assert res2["status"] == "OK" # Uses default 0.0 for mppt_reference_voltage, which makes deviation 18, so maybe grade will just calculate but not crash. Let's make sure it doesn't crash.
    
    # NaN data
    history3 = [
        {"power": math.nan, "expected_power": 20.0, "voltage": 18.0, "irradiance": 1000}
    ]
    assert analyze_mppt_performance(history3)["status"] == "MISSING_DATA"

from analytics.daily import calculate_daily_summary
import pandas as pd

def test_daily_summary_ideal():
    df_raw = pd.DataFrame({'time': [0, 3600, 7200]})
    df_mapped = pd.DataFrame({
        'power': [0.0, 19.5, 0.0],
        'irradiance': [0.0, 1000.0, 0.0],
        'voltage': [0.0, 18.0, 0.0],
        'current': [0.0, 1.08, 0.0],
        'mppt_reference_voltage': [0.0, 18.0, 0.0]
    })
    res = calculate_daily_summary(df_raw, df_mapped)
    assert res['energy_wh'] == 19.5
    assert res['energy_kwh'] == 0.0195
    assert res['peak_power_w'] == 19.5
    assert res['active_duration_hours'] == 1.0
    assert "None detected" in res['anomalies']
    
def test_daily_summary_irregular_intervals():
    df_raw = pd.DataFrame({'time': [0, 1800, 2700]}) # intervals: 0, 1800s (0.5h), 900s (0.25h)
    df_mapped = pd.DataFrame({
        'power': [0.0, 20.0, 20.0],
        'irradiance': [0.0, 1000.0, 1000.0]
    })
    res = calculate_daily_summary(df_raw, df_mapped)
    # Energy = 0*0 + 20*0.5 + 20*0.25 = 15.0 Wh
    assert res['energy_wh'] == 15.0
    
def test_daily_summary_empty():
    res = calculate_daily_summary(pd.DataFrame(), pd.DataFrame())
    assert res['energy_wh'] == 0.0

def test_daily_summary_anomalies():
    df_raw = pd.DataFrame({'time': [0, 3600, 7200]})
    df_mapped = pd.DataFrame({
        'power': [20.0, 2.0, 20.0],
        'irradiance': [1000.0, 1000.0, 1000.0],
        'voltage': [18.0, 18.0, 18.0],
        'mppt_reference_voltage': [18.0, 18.0, 18.0]
    })
    res = calculate_daily_summary(df_raw, df_mapped)
    assert any("Sudden power drop" in a for a in res['anomalies']) or any("Unusually low power" in a for a in res['anomalies'])

def test_daily_summary_coverage():
    import pandas as pd
    from analytics.daily import calculate_daily_summary
    
    # 24-hour full day
    df_raw = pd.DataFrame({'time': [0, 86400]})
    df_mapped = pd.DataFrame({'power': [10.0, 10.0], 'irradiance': [100.0, 100.0]})
    res = calculate_daily_summary(df_raw, df_mapped)
    assert res['analysis_type'] == 'FULL DAY'
    assert res['dataset_coverage_hours'] == 24.0
    
    # 12-hour partial
    df_raw2 = pd.DataFrame({'time': [0, 43200]})
    df_mapped2 = pd.DataFrame({'power': [10.0, 10.0], 'irradiance': [100.0, 100.0]})
    res2 = calculate_daily_summary(df_raw2, df_mapped2)
    assert res2['analysis_type'] == 'PARTIAL PERIOD'
    assert res2['dataset_coverage_hours'] == 12.0
    
    # 1-hour partial
    df_raw3 = pd.DataFrame({'time': [0, 3600]})
    df_mapped3 = pd.DataFrame({'power': [10.0, 10.0], 'irradiance': [100.0, 100.0]})
    res3 = calculate_daily_summary(df_raw3, df_mapped3)
    assert res3['analysis_type'] == 'PARTIAL PERIOD'
    assert res3['dataset_coverage_hours'] == 1.0
    
    # zero-generation
    df_raw4 = pd.DataFrame({'time': [0, 3600]})
    df_mapped4 = pd.DataFrame({'power': [0.0, 0.0], 'irradiance': [0.0, 0.0]})
    res4 = calculate_daily_summary(df_raw4, df_mapped4)
    assert res4['analysis_type'] == 'NO GENERATION'
