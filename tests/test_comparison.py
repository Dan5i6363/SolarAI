from analytics.comparison import evaluate_scenario, generate_interpretation

def test_evaluate_scenario_empty():
    res = evaluate_scenario("Empty", [])
    assert res["name"] == "Empty"
    assert res["avg_health_score"] == 0.0
    
def test_evaluate_scenario_identical():
    m1 = {'time': 0, 'irradiance': 1000, 'voltage': 18, 'current': 1, 'power': 18, 'temperature': 25, 'mppt_reference_voltage': 18}
    m2 = {'time': 3600, 'irradiance': 1000, 'voltage': 18, 'current': 1, 'power': 18, 'temperature': 25, 'mppt_reference_voltage': 18}
    
    resA = evaluate_scenario("A", [m1, m2])
    resB = evaluate_scenario("B", [m1, m2])
    
    assert resA["avg_health_score"] == resB["avg_health_score"]
    assert resA["daily"]["energy_wh"] == resB["daily"]["energy_wh"]
    
def test_generate_interpretation():
    m_high = {'time': 0, 'irradiance': 1000, 'voltage': 18, 'current': 1, 'power': 18, 'temperature': 25, 'mppt_reference_voltage': 18}
    m_low = {'time': 0, 'irradiance': 1000, 'voltage': 18, 'current': 0.5, 'power': 9, 'temperature': 25, 'mppt_reference_voltage': 18}
    
    m_high2 = {'time': 3600, 'irradiance': 1000, 'voltage': 18, 'current': 1, 'power': 18, 'temperature': 25, 'mppt_reference_voltage': 18}
    m_low2 = {'time': 3600, 'irradiance': 1000, 'voltage': 18, 'current': 0.5, 'power': 9, 'temperature': 25, 'mppt_reference_voltage': 18}
    
    resA = evaluate_scenario("A", [m_high, m_high2])
    resB = evaluate_scenario("B", [m_low, m_low2])
    
    text = generate_interpretation(resA, resB)
    assert "lower average power" in text
    assert "despite similar irradiance" in text
    assert "lower average health score" in text

def test_missing_values():
    m_miss = {'time': 0, 'irradiance': 1000} # missing power, etc.
    res = evaluate_scenario("Miss", [m_miss, m_miss])
    assert res["daily"]["energy_wh"] == 0.0
