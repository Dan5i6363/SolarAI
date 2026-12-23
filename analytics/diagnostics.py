from typing import Dict, Any

def diagnose_performance(
    irradiance: float,
    voltage: float,
    current: float,
    actual_power: float,
    expected_power: float,
    performance_ratio: float,
    power_loss: float,
    mppt_reference_voltage: float,
    power_tracking_ratio: float,
    temperature: float = 25.0
) -> Dict[str, Any]:
    """
    Deterministic PV performance diagnostic engine.
    Evaluates telemetry against engineering thresholds to determine system state.
    """
    evidence = []
    state = "NORMAL"
    severity = "NONE"
    confidence = 1.0
    recommended_action = "System is operating normally."
    
    # Thresholds
    MIN_IRRADIANCE = 10.0
    LOW_IRRADIANCE_THRESH = 200.0
    UNDERPERFORMANCE_PR_THRESH = 0.75
    SEVERE_UNDERPERFORMANCE_PR_THRESH = 0.50
    VOLTAGE_DEVIATION_THRESH = 3.0
    MPPT_PTR_THRESH = 0.85

    # 1. Check for insufficient data or night time
    if irradiance < MIN_IRRADIANCE:
        return {
            "state": "INSUFFICIENT_DATA",
            "severity": "NONE",
            "confidence": 1.0,
            "evidence": ["Irradiance below active generation threshold (< 10 W/m²)."],
            "recommended_action": "Awaiting sufficient sunlight."
        }

    # 2. Evaluate physical constraints and severe faults
    if actual_power < 0:
        return {
            "state": "POSSIBLE_FAULT",
            "severity": "HIGH",
            "confidence": 1.0,
            "evidence": [f"Negative power measured: {actual_power:.2f} W."],
            "recommended_action": "Check sensor calibration and reverse current protection."
        }
        
    if current > 0 and voltage < 1.0:
        # Short circuit indication
        return {
            "state": "POSSIBLE_FAULT",
            "severity": "HIGH",
            "confidence": 0.9,
            "evidence": [f"High current ({current:.2f} A) with near-zero voltage ({voltage:.2f} V)."],
            "recommended_action": "Inspect for short circuits or bypass diode failures."
        }
        
    if voltage > 0 and current == 0 and irradiance > LOW_IRRADIANCE_THRESH:
        # Open circuit indication
        return {
            "state": "POSSIBLE_FAULT",
            "severity": "HIGH",
            "confidence": 0.9,
            "evidence": [f"Zero current despite high irradiance ({irradiance:.0f} W/m²) and valid voltage ({voltage:.2f} V)."],
            "recommended_action": "Inspect for open circuits or blown fuses."
        }

    # 3. Low Irradiance State
    if irradiance < LOW_IRRADIANCE_THRESH:
        evidence.append(f"Irradiance is low ({irradiance:.0f} W/m²).")
        state = "LOW_IRRADIANCE"
        severity = "LOW"
        recommended_action = "Monitor. Normal for early morning, late evening, or heavy cloud cover."
        confidence = 0.95
        # If PR is also terrible, we don't escalate to underperforming because low irradiance naturally drops PR accuracy.
        return {
            "state": state,
            "severity": severity,
            "confidence": confidence,
            "evidence": evidence,
            "recommended_action": recommended_action
        }

    # 4. MPPT and Voltage Deviation
    v_deviation = abs(voltage - mppt_reference_voltage)
    mppt_instability = False
    vol_dev_flag = False
    
    if v_deviation > VOLTAGE_DEVIATION_THRESH:
        evidence.append(f"High voltage deviation from MPPT reference ({v_deviation:.2f} V).")
        vol_dev_flag = True
        
    if power_tracking_ratio < MPPT_PTR_THRESH:
        evidence.append(f"Poor MPPT tracking ratio ({power_tracking_ratio:.1%}).")
        mppt_instability = True
        
    if mppt_instability or vol_dev_flag:
        state = "MPPT_INSTABILITY" if mppt_instability else "VOLTAGE_DEVIATION"
        severity = "MEDIUM"
        confidence = 0.85
        recommended_action = "Check MPPT controller tracking algorithm and stability."
        
    # 5. Underperformance (Performance Ratio drops)
    if performance_ratio < SEVERE_UNDERPERFORMANCE_PR_THRESH:
        evidence.append(f"Severe underperformance (PR: {performance_ratio:.1%}). Expected {expected_power:.1f}W, Actual {actual_power:.1f}W.")
        state = "POSSIBLE_FAULT"
        severity = "HIGH"
        confidence = 0.9
        recommended_action = "Immediate inspection required. Check for severe shading, panel damage, or wiring faults."
    elif performance_ratio < UNDERPERFORMANCE_PR_THRESH:
        evidence.append(f"System is underperforming (PR: {performance_ratio:.1%}).")
        if state not in ["POSSIBLE_FAULT", "MPPT_INSTABILITY"]:
            state = "UNDERPERFORMING"
            severity = "MEDIUM"
            confidence = 0.85
            recommended_action = "Check for partial shading, soiling, or temperature degradation."

    if state == "NORMAL":
        evidence.append(f"PR is healthy ({performance_ratio:.1%}).")
        evidence.append(f"MPPT tracking well ({power_tracking_ratio:.1%}).")

    return {
        "state": state,
        "severity": severity,
        "confidence": confidence,
        "evidence": evidence,
        "recommended_action": recommended_action
    }
