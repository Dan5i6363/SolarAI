import pandas as pd
import numpy as np

def _calc_trend(baseline_vals, recent_vals, metric_name, higher_is_better=True):
    if len(baseline_vals) == 0 or len(recent_vals) == 0:
        return {"metric": metric_name, "current": np.nan, "baseline": np.nan, "slope": np.nan, "direction": "STABLE", "confidence": 0, "status": "INSUFFICIENT DATA"}
        
    b_mean = np.nanmean(baseline_vals)
    r_mean = np.nanmean(recent_vals)
    slope = r_mean - b_mean
    
    # Calculate confidence based on variance (simple heuristic)
    b_std = np.nanstd(baseline_vals) if len(baseline_vals) > 1 else 0
    r_std = np.nanstd(recent_vals) if len(recent_vals) > 1 else 0
    pooled_std = (b_std + r_std) / 2
    
    # If standard deviation is 0 and means are same, confidence is 100%
    if np.isnan(slope):
        conf = 0
    elif pooled_std == 0 or np.isnan(pooled_std):
        conf = 100 if slope == 0 else 50
    else:
        # effect size roughly
        effect = abs(slope) / (pooled_std + 1e-9)
        conf = min(100, int(effect * 20 + 30)) if not np.isnan(effect) else 0

    # Determine direction
    threshold = 0.02 * abs(b_mean) if b_mean != 0 else 0.05
    if metric_name in ["Power Loss", "Voltage Deviation"]:
        # for these, positive slope means increasing loss/deviation
        if slope > threshold:
            direction = "INCREASING"
        elif slope < -threshold:
            direction = "DECREASING"
        else:
            direction = "STABLE"
    else:
        if slope > threshold:
            direction = "IMPROVING"
        elif slope < -threshold:
            direction = "DECLINING"
        else:
            direction = "STABLE"
            
    return {
        "metric": metric_name,
        "current": r_mean,
        "baseline": b_mean,
        "slope": slope,
        "direction": direction,
        "confidence": conf,
        "status": "VALID"
    }

def analyze_predictive_trends(df: pd.DataFrame, events: list = None) -> dict:
    """
    Generate predictive engineering indicators from historical telemetry.
    """
    if df is None or df.empty:
        return {"prediction_status": "INSUFFICIENT DATA", "degradation_indicator": 0, "trends": {}, "hints": [], "evidence": ["Dataset is empty."]}
        
    # Ensure active generation only
    if "irradiance" not in df.columns:
        return {"prediction_status": "INSUFFICIENT DATA", "degradation_indicator": 0, "trends": {}, "hints": [], "evidence": ["Missing irradiance data."]}
        
    df_active = df[df["irradiance"] > 10.0].copy()
    if len(df_active) < 10:
        return {"prediction_status": "INSUFFICIENT DATA", "degradation_indicator": 0, "trends": {}, "hints": [], "evidence": ["Not enough active generation data (need at least 10 samples)."]}
        
    # Split into baseline (first 70%) and recent (last 30%)
    split_idx = int(len(df_active) * 0.7)
    df_base = df_active.iloc[:split_idx]
    df_recent = df_active.iloc[split_idx:]
    
    trends = {}
    
    # 1. Performance Ratio
    if "performance_ratio" in df_active.columns:
        trends["Performance Ratio"] = _calc_trend(df_base["performance_ratio"], df_recent["performance_ratio"], "Performance Ratio", True)
        
    # 2. Health Score
    if "health_score" in df_active.columns:
        trends["Health Score"] = _calc_trend(df_base["health_score"], df_recent["health_score"], "Health Score", True)
        
    # 3. Power Tracking Ratio (requires mppt_reference_voltage and voltage)
    if "mppt_reference_voltage" in df_active.columns and "voltage" in df_active.columns:
        v_dev_base = np.abs(df_base["voltage"] - df_base["mppt_reference_voltage"])
        v_dev_recent = np.abs(df_recent["voltage"] - df_recent["mppt_reference_voltage"])
        trends["Voltage Deviation"] = _calc_trend(v_dev_base, v_dev_recent, "Voltage Deviation", False)
        
    # 4. Power Loss
    if "power_loss" in df_active.columns:
        trends["Power Loss"] = _calc_trend(df_base["power_loss"], df_recent["power_loss"], "Power Loss", False)
        
    # Fault frequency
    fault_freq_trend = {"metric": "Fault Frequency", "direction": "STABLE", "confidence": 50}
    if events:
        # Split events by time
        if "time" in df_active.columns:
            mid_time = df_active["time"].iloc[split_idx]
            base_events = [e for e in events if e.get("timestamp_start", 0) < mid_time]
            recent_events = [e for e in events if e.get("timestamp_start", 0) >= mid_time]
            b_freq = len(base_events)
            r_freq = len(recent_events)
            # Normalize by length of time window if possible, but for simplicity:
            b_len = split_idx
            r_len = len(df_active) - split_idx
            b_rate = b_freq / b_len if b_len else 0
            r_rate = r_freq / r_len if r_len else 0
            
            if r_rate > b_rate * 1.2 and r_rate > 0:
                fault_freq_trend["direction"] = "INCREASING"
                fault_freq_trend["confidence"] = 80
            elif r_rate < b_rate * 0.8:
                fault_freq_trend["direction"] = "DECREASING"
                fault_freq_trend["confidence"] = 80
    
    trends["Fault Frequency"] = fault_freq_trend

    # Calculate degradation indicator (0-100)
    deg_score = 0
    evidence = []
    hints = []
    
    if trends.get("Performance Ratio", {}).get("direction") == "DECLINING":
        deg_score += 30
        evidence.append(f"Performance Ratio declined by {abs(trends['Performance Ratio']['slope']):.1%}")
        
    if trends.get("Power Loss", {}).get("direction") == "INCREASING":
        deg_score += 20
        evidence.append(f"Power loss increased by {trends['Power Loss']['slope']:.1f} W")
        
    if trends.get("Voltage Deviation", {}).get("direction") == "INCREASING":
        deg_score += 20
        evidence.append(f"Voltage deviation increased by {trends['Voltage Deviation']['slope']:.2f} V")
        
    if trends.get("Health Score", {}).get("direction") == "DECLINING":
        deg_score += 15
        evidence.append(f"Health score declined by {abs(trends['Health Score']['slope']):.1f} points")
        
    if trends.get("Fault Frequency", {}).get("direction") == "INCREASING":
        deg_score += 15
        evidence.append("Fault frequency is increasing in the recent window")
        
    deg_score = min(100, max(0, deg_score))
    
    # Early warning state
    if deg_score >= 70 and trends.get("Fault Frequency", {}).get("direction") == "INCREASING":
        status = "HIGH RISK"
    elif deg_score >= 50:
        status = "EARLY WARNING"
    elif deg_score >= 20:
        status = "WATCH"
    else:
        status = "NORMAL"
        evidence.append("System metrics are stable or improving.")

    # Engineering hints
    irr_trend = _calc_trend(df_base["irradiance"], df_recent["irradiance"], "Irradiance")
    if irr_trend["direction"] == "STABLE" and trends.get("Performance Ratio", {}).get("direction") == "DECLINING":
        hints.append("Power output is declining despite relatively stable solar resource.")
    if trends.get("Performance Ratio", {}).get("direction") == "DECLINING" and trends.get("Voltage Deviation", {}).get("direction") == "INCREASING":
        hints.append("Output degradation coincides with increasing operating-point deviation.")
    if irr_trend["direction"] == "DECLINING" and trends.get("Performance Ratio", {}).get("direction") == "STABLE":
        hints.append("Power reduction is broadly consistent with reduced solar resource (PR is stable).")
    if trends.get("Fault Frequency", {}).get("direction") == "INCREASING":
        hints.append("Repeated abnormal events are becoming more frequent.")

    if not hints:
        hints.append("No specific correlated degradation hints detected.")

    return {
        "prediction_status": status,
        "degradation_indicator": deg_score,
        "trends": trends,
        "hints": hints,
        "evidence": evidence
    }
