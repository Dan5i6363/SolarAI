from analytics.engineering import evaluate_system_health

def test_evaluate_system_health_healthy():
    res = evaluate_system_health(
        health_score=95,
        pr=0.95,
        mppt_stability="STABLE",
        active_alerts=[]
    )
    assert res["is_healthy"] == "YES"
    assert res["is_production_ok"] == "YES"
    assert res["is_mppt_stable"] == "YES"
    assert res["has_active_anomalies"] == "NO"
    assert res["dominant_issue"] == "None"
    assert "normally" in res["inspect_first"].lower()

def test_evaluate_system_health_unhealthy():
    alerts = [
        {"severity": "LOW", "title": "Minor warning", "recommended_action": "Wait"},
        {"severity": "HIGH", "title": "Severe Fault", "recommended_action": "Check wiring"}
    ]
    res = evaluate_system_health(
        health_score=60,
        pr=0.5,
        mppt_stability="UNSTABLE",
        active_alerts=alerts
    )
    assert res["is_healthy"] == "NO"
    assert res["is_production_ok"] == "NO"
    assert res["is_mppt_stable"] == "NO"
    assert res["has_active_anomalies"] == "YES"
    assert res["dominant_issue"] == "Severe Fault"
    assert "Check wiring" in res["inspect_first"]

def test_evaluate_system_health_edge_cases():
    res = evaluate_system_health(
        health_score=80, # exactly 80 is healthy
        pr=0.9, # exactly 0.9 is OK
        mppt_stability="UNKNOWN",
        active_alerts=[{"severity": "MEDIUM", "title": "Shading", "recommended_action": "Check panels"}]
    )
    assert res["is_healthy"] == "YES"
    assert res["is_production_ok"] == "YES"
    assert res["is_mppt_stable"] == "NO"
    assert res["dominant_issue"] == "Shading"
