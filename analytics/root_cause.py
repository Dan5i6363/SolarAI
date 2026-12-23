import math
from typing import Dict, Any

def analyze_root_cause(
    irradiance: float,
    voltage: float,
    current: float,
    power: float,
    expected_power: float,
    performance_ratio: float,
    power_loss: float,
    mppt_reference_voltage: float,
    power_tracking_ratio: float,
    temperature: float,
    ai_condition: str,
    diagnostic_state: str,
    health_score: float,
    events: list,
    predictive_trends: dict,
    data_source: str
) -> Dict[str, Any]:
    
    hypotheses = []
    
    # Check Data Quality first
    dq_score = 0
    dq_evidence = []
    if math.isnan(irradiance) or math.isnan(voltage) or math.isnan(current) or math.isnan(power):
        dq_score = 100
        dq_evidence.append("NaN values detected in critical telemetry.")
    elif irradiance < 0 or power < -10:
        dq_score = 90
        dq_evidence.append("Physically impossible values (negative irradiance or extreme negative power).")
        
    if dq_score > 0:
        hypotheses.append({
            "name": "DATA QUALITY ANOMALY",
            "score": dq_score,
            "evidence": dq_evidence,
            "reasoning": "Telemetry contains invalid, NaN, or impossible physical readings.",
            "excluded_reason": None
        })
    else:
        hypotheses.append({
            "name": "DATA QUALITY ANOMALY",
            "score": 0,
            "evidence": [],
            "reasoning": None,
            "excluded_reason": "Not supported because telemetry contains valid numerical readings."
        })
        
    # 1. LOW SOLAR RESOURCE
    lsr_score = 0
    lsr_evidence = []
    lsr_exclusion = None
    if irradiance < 200:
        if irradiance < 10:
            lsr_score = 100
            lsr_evidence.append("Irradiance is near zero (night or completely blocked).")
        else:
            lsr_score = 80
            lsr_evidence.append(f"Irradiance is low ({irradiance:.0f} W/m²).")
            if power_loss < max(5.0, 0.1 * expected_power):
                lsr_evidence.append("Power reduction is broadly proportional to irradiance.")
                lsr_score = 90
    else:
        lsr_exclusion = f"Not supported because irradiance ({irradiance:.0f} W/m²) is above the active generation threshold."
    
    hypotheses.append({
        "name": "LOW SOLAR RESOURCE", "score": lsr_score, "evidence": lsr_evidence,
        "reasoning": "Solar resource is insufficient for normal power generation." if lsr_score > 0 else None,
        "excluded_reason": lsr_exclusion
    })

    # 2. POSSIBLE PARTIAL SHADING
    ps_score = 0
    ps_evidence = []
    ps_exclusion = None
    if irradiance >= 200:
        ps_evidence.append(f"Irradiance is adequate ({irradiance:.0f} W/m²).")
        if performance_ratio < 0.85:
            ps_score = 60
            ps_evidence.append(f"Performance Ratio is reduced ({performance_ratio:.2f}).")
            if power_tracking_ratio > 0.85: # Good tracking, but bad power = generation side
                ps_score = 85
                ps_evidence.append("MPPT tracking ratio remains adequate, implying generation-side loss rather than controller error.")
        else:
            ps_exclusion = "Not strongly supported because Performance Ratio is healthy (> 0.85)."
    else:
        ps_exclusion = "Not evaluated due to low solar resource masking potential shading."

    hypotheses.append({
        "name": "POSSIBLE PARTIAL SHADING", "score": ps_score, "evidence": ps_evidence,
        "reasoning": "Adequate solar resource but substantial power loss consistent with non-uniform illumination or localized obstruction." if ps_score > 0 else None,
        "excluded_reason": ps_exclusion
    })

    # 3. POSSIBLE SOILING / DUST
    soil_score = 0
    soil_evidence = []
    soil_exclusion = None
    if irradiance >= 200 and performance_ratio >= 0.6 and performance_ratio < 0.9:
        if predictive_trends.get("trends", {}).get("Performance Ratio", {}).get("direction") == "DECLINING":
            soil_score = 75
            soil_evidence.append("Persistent, gradual decline in Performance Ratio detected over recent history.")
            soil_evidence.append(f"Current PR ({performance_ratio:.2f}) indicates moderate loss.")
            if power_tracking_ratio > 0.9:
                soil_score = 90
                soil_evidence.append("MPPT stability is high, consistent with a slow-varying physical loss rather than electrical instability.")
        else:
            soil_exclusion = "Not strongly supported because there is no persistent declining PR trend indicating gradual accumulation."
    else:
        soil_exclusion = "Not strongly supported; PR is either normal or severely degraded (inconsistent with typical dust)."

    hypotheses.append({
        "name": "POSSIBLE SOILING / DUST", "score": soil_score, "evidence": soil_evidence,
        "reasoning": "Persistent output reduction consistent with slow-varying surface contamination." if soil_score > 0 else None,
        "excluded_reason": soil_exclusion
    })

    # 4. MPPT OPERATING-POINT DEVIATION
    mppt_dev_score = 0
    mppt_dev_evidence = []
    mppt_dev_exclusion = None
    v_dev = abs(voltage - mppt_reference_voltage)
    if irradiance >= 50:
        if v_dev > 3.0:
            mppt_dev_score = 90
            mppt_dev_evidence.append(f"PV voltage ({voltage:.1f} V) significantly deviates from MPPT reference ({mppt_reference_voltage:.1f} V).")
        else:
            mppt_dev_exclusion = f"Not strongly supported because voltage deviation ({v_dev:.1f} V) is within normal bounds."
    else:
        mppt_dev_exclusion = "Not evaluated due to insufficient irradiance for stable tracking."
        
    hypotheses.append({
        "name": "MPPT OPERATING-POINT DEVIATION", "score": mppt_dev_score, "evidence": mppt_dev_evidence,
        "reasoning": "PV operating voltage is deviating from the MPPT reference." if mppt_dev_score > 0 else None,
        "excluded_reason": mppt_dev_exclusion
    })

    # 5. MPPT INSTABILITY
    mppt_inst_score = 0
    mppt_inst_evidence = []
    mppt_inst_exclusion = None
    if irradiance >= 100:
        if power_tracking_ratio < 0.8:
            mppt_inst_score = 85
            mppt_inst_evidence.append(f"Power tracking ratio is very poor ({power_tracking_ratio:.2f}).")
            if predictive_trends.get("trends", {}).get("Voltage Deviation", {}).get("direction") == "INCREASING":
                mppt_inst_score = 95
                mppt_inst_evidence.append("Historical trend shows worsening voltage deviation instability.")
        else:
            mppt_inst_exclusion = "Not strongly supported because Power Tracking Ratio is adequate."
    else:
        mppt_inst_exclusion = "Not evaluated at low irradiance."

    hypotheses.append({
        "name": "MPPT INSTABILITY", "score": mppt_inst_score, "evidence": mppt_inst_evidence,
        "reasoning": "Operating point appears unstable around the MPPT reference." if mppt_inst_score > 0 else None,
        "excluded_reason": mppt_inst_exclusion
    })

    # 6. POSSIBLE OPEN-CIRCUIT CONDITION
    oc_score = 0
    oc_evidence = []
    oc_exclusion = None
    if irradiance > 200:
        if voltage > 5.0 and current < 0.2:
            oc_score = 95
            oc_evidence.append(f"High voltage ({voltage:.1f} V) but near-zero current ({current:.2f} A) despite good irradiance.")
        else:
            oc_exclusion = f"Not supported; current flow ({current:.2f} A) indicates circuit is closed."
    else:
        oc_exclusion = "Not evaluated; irradiance too low to distinguish true open circuit from nighttime."
        
    hypotheses.append({
        "name": "POSSIBLE OPEN-CIRCUIT CONDITION", "score": oc_score, "evidence": oc_evidence,
        "reasoning": "Voltage is present but no current flows, implying a broken circuit or disconnected load." if oc_score > 0 else None,
        "excluded_reason": oc_exclusion
    })

    # 7. POSSIBLE SHORT-CIRCUIT CONDITION
    sc_score = 0
    sc_evidence = []
    sc_exclusion = None
    if irradiance > 200:
        if voltage < 2.0 and current > 1.0:
            sc_score = 95
            sc_evidence.append(f"Abnormally high current ({current:.2f} A) coupled with near-zero voltage ({voltage:.1f} V).")
        else:
            sc_exclusion = "Not supported; voltage and current relationship does not fit short-circuit profile."
    else:
        sc_exclusion = "Not evaluated; irradiance too low."

    hypotheses.append({
        "name": "POSSIBLE SHORT-CIRCUIT CONDITION", "score": sc_score, "evidence": sc_evidence,
        "reasoning": "High current at zero voltage implies a shorted array or failed bypass diode." if sc_score > 0 else None,
        "excluded_reason": sc_exclusion
    })

    # 8. POSSIBLE THERMAL DERATING
    td_score = 0
    td_evidence = []
    td_exclusion = None
    # 25.0 is the fallback. We must be strictly different from 25.0.
    if abs(temperature - 25.0) > 0.01:
        if temperature > 45.0 and performance_ratio < 0.9:
            td_score = 70
            td_evidence.append(f"High panel temperature ({temperature:.1f} °C).")
            td_evidence.append("Performance Ratio is reduced, which is consistent with thermal derating.")
        else:
            td_exclusion = f"Not supported because temperature ({temperature:.1f} °C) is not extremely high or PR is not impacted."
    else:
        td_exclusion = "Not evaluated because temperature is unavailable or using the 25°C fallback."

    hypotheses.append({
        "name": "POSSIBLE THERMAL DERATING", "score": td_score, "evidence": td_evidence,
        "reasoning": "High operating temperature is causing predictable power output derating." if td_score > 0 else None,
        "excluded_reason": td_exclusion
    })
    
    # Sort hypotheses by score
    hypotheses.sort(key=lambda x: x["score"], reverse=True)
    
    # Distinguish primary, secondary, and dismissed
    primary = None
    secondary = []
    dismissed = []
    
    for hyp in hypotheses:
        if hyp["score"] >= 60 and not primary:
            primary = hyp
        elif hyp["score"] >= 40:
            secondary.append(hyp)
        else:
            dismissed.append(hyp)

    # Determine Temporal Confirmation (using Events & Predictive Trends)
    temporal_conf = "Normal"
    if primary:
        # Check event recurrence
        rec_events = [e for e in events if e.get("condition") == diagnostic_state]
        if len(rec_events) > 3 or predictive_trends.get("prediction_status") in ["EARLY WARNING", "HIGH RISK"]:
            temporal_conf = "HIGH PRIORITY INSPECTION (Persistent abnormality + worsening trend)"
        elif len(rec_events) > 1:
            temporal_conf = "INVESTIGATE (Repeated abnormal points)"
        else:
            temporal_conf = "MONITOR (Single or rare abnormal point)"
            
    # If no primary cause found but PR is good, mark as NORMAL
    if not primary and performance_ratio >= 0.9 and irradiance >= 50:
        primary = {
            "name": "NORMAL OPERATION",
            "score": 100,
            "evidence": ["Performance Ratio is excellent.", "No anomalies detected in voltage, current, or MPPT tracking."],
            "reasoning": "System is operating optimally within expected electrical boundaries.",
            "excluded_reason": None
        }
        temporal_conf = "Normal"

    return {
        "primary_cause": primary,
        "secondary_causes": secondary,
        "dismissed_causes": dismissed,
        "temporal_confirmation": temporal_conf,
        "data_source": data_source,
        "timestamp": predictive_trends.get("timestamp", 0)  # just a placeholder
    }
