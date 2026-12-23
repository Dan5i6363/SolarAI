from analytics.root_cause import analyze_root_cause
from analytics.recommendations import generate_recommendations

def test_data_quality_anomaly():
    res = analyze_root_cause(
        irradiance=float('nan'), voltage=20.0, current=5.0, power=100.0, expected_power=100.0,
        performance_ratio=1.0, power_loss=0, mppt_reference_voltage=20.0, power_tracking_ratio=1.0,
        temperature=25.0, ai_condition="Normal", diagnostic_state="Normal", health_score=100.0,
        events=[], predictive_trends={}, data_source="LIVE"
    )
    assert res["primary_cause"]["name"] == "DATA QUALITY ANOMALY"
    assert res["primary_cause"]["score"] == 100
    
    recs = generate_recommendations(res)
    assert len(recs) > 0
    assert "DATA QUALITY" in recs[0]["reason"] or "NaN" in recs[0]["reason"]

def test_low_irradiance():
    res = analyze_root_cause(
        irradiance=5.0, voltage=0.0, current=0.0, power=0.0, expected_power=0.0,
        performance_ratio=0.0, power_loss=0.0, mppt_reference_voltage=0.0, power_tracking_ratio=0.0,
        temperature=25.0, ai_condition="Normal", diagnostic_state="Normal", health_score=100.0,
        events=[], predictive_trends={}, data_source="LIVE"
    )
    assert res["primary_cause"]["name"] == "LOW SOLAR RESOURCE"
    
def test_partial_shading():
    res = analyze_root_cause(
        irradiance=800.0, voltage=20.0, current=2.0, power=40.0, expected_power=160.0,
        performance_ratio=0.25, power_loss=120.0, mppt_reference_voltage=20.0, power_tracking_ratio=0.95,
        temperature=25.0, ai_condition="Shading", diagnostic_state="Underperformance", health_score=50.0,
        events=[], predictive_trends={}, data_source="LIVE"
    )
    assert res["primary_cause"]["name"] == "POSSIBLE PARTIAL SHADING"
    recs = generate_recommendations(res)
    assert "shading" in recs[0]["action"].lower()
    
def test_soiling_gradual_decline():
    pred_trends = {
        "trends": {
            "Performance Ratio": {"direction": "DECLINING"}
        }
    }
    # To avoid shading winning over soiling, let's just make PR 0.8 so it is a moderate decline
    res = analyze_root_cause(
        irradiance=800.0, voltage=20.0, current=6.0, power=120.0, expected_power=150.0,
        performance_ratio=0.8, power_loss=30.0, mppt_reference_voltage=20.0, power_tracking_ratio=0.95,
        temperature=25.0, ai_condition="Normal", diagnostic_state="Underperformance", health_score=80.0,
        events=[], predictive_trends=pred_trends, data_source="LIVE"
    )
    assert res["primary_cause"]["name"] == "POSSIBLE SOILING / DUST"
    
def test_mppt_deviation():
    res = analyze_root_cause(
        irradiance=800.0, voltage=15.0, current=6.0, power=90.0, expected_power=160.0,
        performance_ratio=0.56, power_loss=70.0, mppt_reference_voltage=25.0, power_tracking_ratio=0.9,
        temperature=25.0, ai_condition="Normal", diagnostic_state="Fault", health_score=60.0,
        events=[], predictive_trends={}, data_source="LIVE"
    )
    assert res["primary_cause"]["name"] == "MPPT OPERATING-POINT DEVIATION"

def test_open_circuit():
    res = analyze_root_cause(
        irradiance=800.0, voltage=45.0, current=0.01, power=0.45, expected_power=160.0,
        performance_ratio=0.0, power_loss=160.0, mppt_reference_voltage=45.0, power_tracking_ratio=1.0,
        temperature=25.0, ai_condition="Normal", diagnostic_state="Fault", health_score=0.0,
        events=[], predictive_trends={}, data_source="LIVE"
    )
    assert res["primary_cause"]["name"] == "POSSIBLE OPEN-CIRCUIT CONDITION"

def test_short_circuit():
    res = analyze_root_cause(
        irradiance=800.0, voltage=1.0, current=8.0, power=8.0, expected_power=160.0,
        performance_ratio=0.05, power_loss=152.0, mppt_reference_voltage=20.0, power_tracking_ratio=0.0,
        temperature=25.0, ai_condition="Normal", diagnostic_state="Fault", health_score=0.0,
        events=[], predictive_trends={}, data_source="LIVE"
    )
    assert res["primary_cause"]["name"] == "POSSIBLE SHORT-CIRCUIT CONDITION"

def test_normal_operation():
    res = analyze_root_cause(
        irradiance=800.0, voltage=20.0, current=8.0, power=160.0, expected_power=160.0,
        performance_ratio=1.0, power_loss=0.0, mppt_reference_voltage=20.0, power_tracking_ratio=1.0,
        temperature=25.0, ai_condition="Normal", diagnostic_state="Normal", health_score=100.0,
        events=[], predictive_trends={}, data_source="LIVE"
    )
    assert res["primary_cause"]["name"] == "NORMAL OPERATION"

def test_exclusion_logic():
    res = analyze_root_cause(
        irradiance=800.0, voltage=20.0, current=8.0, power=160.0, expected_power=160.0,
        performance_ratio=1.0, power_loss=0.0, mppt_reference_voltage=20.0, power_tracking_ratio=1.0,
        temperature=25.0, ai_condition="Normal", diagnostic_state="Normal", health_score=100.0,
        events=[], predictive_trends={}, data_source="LIVE"
    )
    # Check that low solar resource is excluded
    lsr = [h for h in res["dismissed_causes"] if h["name"] == "LOW SOLAR RESOURCE"][0]
    assert "Not supported because irradiance" in lsr["excluded_reason"]
