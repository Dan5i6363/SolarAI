from analytics.alerts import generate_alerts, summarize_alerts

def test_alerts_normal_condition():
    events = [{
        "event_id": "1",
        "last_timestamp": 100,
        "duration": 50,
        "condition": "Normal",
        "severity": "NORMAL",
        "expected_power_avg": 50.0,
        "actual_power_avg": 50.0,
        "recovered": False,
        "evidence": []
    }]
    alerts = generate_alerts(events)
    assert len(alerts) == 1
    assert alerts[0]["title"] == "Active Generation"
    assert alerts[0]["severity"] == "LOW"

def test_alerts_low_irradiance():
    events = [{
        "event_id": "2",
        "condition": "Low Irradiance",
        "severity": "INFORMATIONAL",
        "expected_power_avg": 5.0,
        "actual_power_avg": 4.0,
        "recovered": False,
        "evidence": []
    }]
    alerts = generate_alerts(events)
    assert len(alerts) == 1
    assert alerts[0]["severity"] == "LOW"
    assert alerts[0]["category"] == "INFORMATION"

def test_alerts_partial_shading():
    events = [{
        "event_id": "3",
        "condition": "Partial Shading",
        "severity": "MEDIUM",
        "expected_power_avg": 100.0,
        "actual_power_avg": 60.0,
        "recovered": False,
        "evidence": []
    }]
    alerts = generate_alerts(events)
    assert alerts[0]["severity"] == "MEDIUM"

def test_alerts_possible_fault():
    events = [{
        "event_id": "4",
        "condition": "Possible Fault",
        "severity": "HIGH",
        "expected_power_avg": 100.0,
        "actual_power_avg": 10.0,
        "recovered": False,
        "evidence": []
    }]
    alerts = generate_alerts(events)
    assert alerts[0]["severity"] == "HIGH"
    
def test_alerts_severe_power_loss():
    events = [{
        "event_id": "5",
        "condition": "Normal", # AI missed it
        "severity": "NORMAL",
        "expected_power_avg": 100.0,
        "actual_power_avg": 20.0, # PR = 0.2 < 0.50
        "recovered": False,
        "evidence": []
    }]
    alerts = generate_alerts(events)
    assert alerts[0]["severity"] == "HIGH"
    assert "SEVERE POWER LOSS" in alerts[0]["title"]

def test_alerts_recovered():
    events = [{
        "event_id": "6",
        "condition": "Partial Shading",
        "severity": "MEDIUM",
        "expected_power_avg": 100.0,
        "actual_power_avg": 60.0,
        "recovered": True,
        "evidence": []
    }]
    alerts = generate_alerts(events)
    assert alerts[0]["recovered"] is True
    assert alerts[0]["severity"] == "MEDIUM"
    assert "Recovered" in alerts[0]["title"]

def test_summarize_alerts():
    events = [
        {"condition": "Possible Fault", "severity": "HIGH", "expected_power_avg": 100, "actual_power_avg": 10, "recovered": False},
        {"condition": "Partial Shading", "severity": "MEDIUM", "expected_power_avg": 100, "actual_power_avg": 80, "recovered": False},
        {"condition": "Low Irradiance", "severity": "INFORMATIONAL", "expected_power_avg": 5, "actual_power_avg": 4, "recovered": False},
        {"condition": "Partial Shading", "severity": "MEDIUM", "expected_power_avg": 100, "actual_power_avg": 80, "recovered": True}
    ]
    alerts = generate_alerts(events)
    summary = summarize_alerts(alerts)
    assert summary["high"] == 1
    assert summary["medium"] == 1
    assert summary["low"] == 1
    assert summary["recovered"] == 1
    assert summary["total_active"] == 3
