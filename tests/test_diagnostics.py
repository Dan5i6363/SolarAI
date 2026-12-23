from analytics.diagnostics import diagnose_performance

def test_diagnose_insufficient_data():
    res = diagnose_performance(
        irradiance=5.0, voltage=1.0, current=0.1, actual_power=0.1,
        expected_power=0.0, performance_ratio=0.0, power_loss=0.0,
        mppt_reference_voltage=1.0, power_tracking_ratio=0.0
    )
    assert res["state"] == "INSUFFICIENT_DATA"
    assert res["severity"] == "NONE"

def test_diagnose_negative_power_fault():
    res = diagnose_performance(
        irradiance=500.0, voltage=20.0, current=-1.0, actual_power=-20.0,
        expected_power=100.0, performance_ratio=0.0, power_loss=120.0,
        mppt_reference_voltage=20.0, power_tracking_ratio=0.0
    )
    assert res["state"] == "POSSIBLE_FAULT"
    assert res["severity"] == "HIGH"
    assert "Negative power" in res["evidence"][0]

def test_diagnose_short_circuit():
    res = diagnose_performance(
        irradiance=800.0, voltage=0.5, current=5.0, actual_power=2.5,
        expected_power=160.0, performance_ratio=0.015, power_loss=157.5,
        mppt_reference_voltage=18.0, power_tracking_ratio=0.015
    )
    assert res["state"] == "POSSIBLE_FAULT"
    assert res["severity"] == "HIGH"
    assert "short circuit" in res["recommended_action"].lower()

def test_diagnose_open_circuit():
    res = diagnose_performance(
        irradiance=800.0, voltage=22.0, current=0.0, actual_power=0.0,
        expected_power=160.0, performance_ratio=0.0, power_loss=160.0,
        mppt_reference_voltage=22.0, power_tracking_ratio=0.0
    )
    assert res["state"] == "POSSIBLE_FAULT"
    assert res["severity"] == "HIGH"
    assert "open circuit" in res["recommended_action"].lower()

def test_diagnose_low_irradiance():
    res = diagnose_performance(
        irradiance=150.0, voltage=15.0, current=1.0, actual_power=15.0,
        expected_power=30.0, performance_ratio=0.5, power_loss=15.0,
        mppt_reference_voltage=15.0, power_tracking_ratio=0.8
    )
    assert res["state"] == "LOW_IRRADIANCE"
    assert res["severity"] == "LOW"

def test_diagnose_voltage_deviation():
    res = diagnose_performance(
        irradiance=800.0, voltage=15.0, current=5.0, actual_power=75.0,
        expected_power=160.0, performance_ratio=0.46, power_loss=85.0,
        mppt_reference_voltage=20.0, power_tracking_ratio=0.9 # PTR is fine, but voltage is way off
    )
    # PR is 0.46 (severe underperformance) so it actually triggers POSSIBLE_FAULT
    assert res["state"] == "POSSIBLE_FAULT"
    assert res["severity"] == "HIGH"

def test_diagnose_mppt_instability():
    res = diagnose_performance(
        irradiance=800.0, voltage=19.0, current=6.0, actual_power=114.0,
        expected_power=160.0, performance_ratio=0.71, power_loss=46.0,
        mppt_reference_voltage=18.0, power_tracking_ratio=0.75 # Poor tracking
    )
    # PR is 0.71 (underperforming). But MPPT_INSTABILITY triggers first and sets state to MPPT_INSTABILITY. 
    # Wait, in the code:
    # state = "MPPT_INSTABILITY"
    # then if PR < 0.75: state = "UNDERPERFORMING" ONLY IF state not in ["POSSIBLE_FAULT", "MPPT_INSTABILITY"]
    # So it stays MPPT_INSTABILITY
    assert res["state"] == "MPPT_INSTABILITY"

def test_diagnose_normal():
    res = diagnose_performance(
        irradiance=800.0, voltage=18.0, current=8.0, actual_power=144.0,
        expected_power=150.0, performance_ratio=0.96, power_loss=6.0,
        mppt_reference_voltage=18.0, power_tracking_ratio=0.98
    )
    assert res["state"] == "NORMAL"
    assert res["severity"] == "NONE"
