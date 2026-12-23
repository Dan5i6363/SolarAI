import math
import statistics

def analyze_mppt_performance(history: list[dict]) -> dict:
    if not history:
        return _empty_mppt_result()
    
    valid_data = []
    for row in history:
        p = row.get("power")
        exp_p = row.get("expected_power", 0.0)
        v = row.get("voltage")
        v_ref = row.get("mppt_reference_voltage", 0.0)
        irr = row.get("irradiance")
        
        if all(x is not None and not math.isnan(x) for x in (p, v, v_ref, irr, exp_p)):
            valid_data.append((p, exp_p, v, v_ref, irr))
            
    if not valid_data:
        return _empty_mppt_result()
        
    actual_power = [x[0] for x in valid_data]
    expected_power = [x[1] for x in valid_data]
    actual_voltage = [x[2] for x in valid_data]
    ref_voltage = [x[3] for x in valid_data]
    irradiance = [x[4] for x in valid_data]
    
    # Exclude night/zero irradiance for performance calculations
    active_mask = [irr > 10 for irr in irradiance]
    active_power = [p for p, act in zip(actual_power, active_mask) if act]
    active_expected = [ep for ep, act in zip(expected_power, active_mask) if act]
    active_voltage = [v for v, act in zip(actual_voltage, active_mask) if act]
    active_ref = [vr for vr, act in zip(ref_voltage, active_mask) if act]
    
    if not active_power:
        return _zero_irradiance_result()
        
    avg_power = statistics.mean(active_power)
    max_power = max(active_power)
    
    # Performance
    sum_expected = sum(active_expected)
    tracking_ratio = sum(active_power) / sum_expected if sum_expected > 0 else 0.0
    tracking_ratio = max(0.0, min(1.0, tracking_ratio))
    
    # Deviations
    deviations = [abs(v - vr) for v, vr in zip(active_voltage, active_ref)]
    avg_dev = statistics.mean(deviations)
    
    # Time spent near MPP (voltage within 0.5V of reference)
    near_mpp_count = sum(1 for d in deviations if d < 0.5)
    time_near_mpp = near_mpp_count / len(deviations)
    
    # Stability / Oscillation
    if len(deviations) > 1:
        dev_std = statistics.stdev(deviations)
        if dev_std > 1.5:
            stability = "UNSTABLE / HIGH OSCILLATION"
        elif dev_std > 0.5:
            stability = "MODERATE OSCILLATION"
        else:
            stability = "STABLE"
    else:
        stability = "STABLE"
        
    # Grade
    if tracking_ratio >= 0.95: grade = "A"
    elif tracking_ratio >= 0.90: grade = "B"
    elif tracking_ratio >= 0.80: grade = "C"
    elif tracking_ratio >= 0.60: grade = "D"
    else: grade = "F"
    
    summary = f"MPPT operates with {tracking_ratio:.1%} power tracking ratio. Average deviation is {avg_dev:.2f} V. Tracking is {stability}."
    
    return {
        "status": "OK",
        "power_tracking_ratio": tracking_ratio,
        "mppt_reference_voltage": active_ref[-1],
        "actual_voltage": active_voltage[-1],
        "voltage_deviation": avg_dev,
        "actual_power": active_power[-1],
        "expected_power": active_expected[-1],
        "time_near_mpp": time_near_mpp,
        "max_power": max_power,
        "avg_power": avg_power,
        "stability": stability,
        "grade": grade,
        "human_readable": summary
    }

def _empty_mppt_result() -> dict:
    return {
        "status": "MISSING_DATA",
        "power_tracking_ratio": 0.0,
        "mppt_reference_voltage": 0.0,
        "actual_voltage": 0.0,
        "voltage_deviation": 0.0,
        "actual_power": 0.0,
        "expected_power": 0.0,
        "time_near_mpp": 0.0,
        "max_power": 0.0,
        "avg_power": 0.0,
        "stability": "UNKNOWN",
        "grade": "N/A",
        "human_readable": "Insufficient data for MPPT analysis."
    }

def _zero_irradiance_result() -> dict:
    return {
        "status": "ZERO_IRRADIANCE",
        "power_tracking_ratio": 1.0,
        "mppt_reference_voltage": 0.0,
        "actual_voltage": 0.0,
        "voltage_deviation": 0.0,
        "actual_power": 0.0,
        "expected_power": 0.0,
        "time_near_mpp": 1.0,
        "max_power": 0.0,
        "avg_power": 0.0,
        "stability": "STABLE",
        "grade": "N/A",
        "human_readable": "System is offline due to zero irradiance."
    }
