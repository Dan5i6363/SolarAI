import pandas as pd
from typing import List
from integration import assess
from analytics.calculations import calculate_expected_power, calculate_performance_ratio, calculate_health_score, calculate_mppt_performance
from analytics.daily import calculate_daily_summary
from analytics.events import EventTracker
import numpy as np

def evaluate_scenario(name: str, measurements: List[dict]) -> dict:
    """Evaluate a sequence of measurements (a scenario) through the entire pipeline."""
    if not measurements:
        return _empty_scenario_result(name)
        
    tracker = EventTracker(debounce_samples=3)
    health_scores = []
    ai_conditions = []
    confidences = []
    
    mapped_rows = []
    
    # Process sequential measurements
    for idx, m in enumerate(measurements):
        timestamp = m.get('time', idx)
        # Assess AI
        m_safe = dict(m)
        for key in ['power', 'irradiance', 'voltage', 'current', 'temperature', 'mppt_reference_voltage']:
            if key not in m_safe:
                m_safe[key] = 0.0
        result = assess(m_safe)
        cond = result['condition']
        conf = result['confidence']
        ai_conditions.append(cond)
        confidences.append(conf)
        
        # Calculate stats
        expected_p = calculate_expected_power(m_safe['irradiance'], m_safe.get('temperature', 25.0))
        pr_stats = calculate_performance_ratio(m_safe['power'], expected_p)
        mppt_stats = calculate_mppt_performance(
            m_safe['voltage'], m_safe['current'], 
            m_safe.get('mppt_reference_voltage', 18.2), expected_p
        )
        
        health = calculate_health_score(
            pr_stats['performance_ratio'], 
            mppt_stats['power_tracking_ratio'], 
            cond, 
            result['cv']['visual_condition']
        )
        health_scores.append(health['health_score'])
        
        # Map for daily summary
        mapped_rows.append({
            'time': timestamp,
            'irradiance': m_safe['irradiance'],
            'voltage': m_safe['voltage'],
            'current': m_safe['current'],
            'power': m_safe['power'],
            'temperature': m_safe.get('temperature', 25.0),
            'mppt_reference_voltage': m_safe.get('mppt_reference_voltage', 0.0)
        })
        
        # We need daily_res anomalies on the fly? daily_res is batch. 
        # For tracker we can pass empty anomalies and just use standard fault logic
        tracker.process_telemetry(
            timestamp=timestamp,
            condition=cond,
            confidence=conf,
            irradiance=m_safe['irradiance'],
            actual_power=m_safe['power'],
            expected_power=expected_p,
            health_score=health['health_score'],
            mppt_status=mppt_stats.get('stability', 'UNKNOWN'),
            visual_status=result['cv']['visual_condition'],
            recommendation=result['recommended_action'],
            anomalies=[]
        )
        
    # Run daily summary
    df_raw = pd.DataFrame(mapped_rows)
    df_mapped = df_raw.copy()
    daily_res = calculate_daily_summary(df_raw, df_mapped)
    evt_summary = tracker.get_summary()
    
    # Calculate aggregate stats
    avg_health = np.mean(health_scores) if health_scores else 0.0
    avg_conf = np.mean(confidences) if confidences else 0.0
    
    from collections import Counter
    cond_counts = Counter(ai_conditions)
    
    return {
        "name": name,
        "daily": daily_res,
        "events": evt_summary,
        "avg_health_score": avg_health,
        "ai_condition_distribution": dict(cond_counts),
        "avg_ai_confidence": avg_conf,
        "df": df_raw,
        "health_history": health_scores
    }
    
def generate_interpretation(res_a: dict, res_b: dict) -> str:
    """Deterministically generate a textual interpretation of the comparison."""
    if not res_a.get("daily") or not res_b.get("daily"):
        return "Insufficient data for comparison."
        
    da, db = res_a["daily"], res_b["daily"]
    
    irr_ratio = db["avg_active_irradiance"] / max(1.0, da["avg_active_irradiance"])
    power_ratio = db["avg_active_power"] / max(1.0, da["avg_active_power"])
    
    text = f"Scenario {res_b['name']} produces "
    
    if power_ratio < 0.9:
        text += "lower average power "
    elif power_ratio > 1.1:
        text += "higher average power "
    else:
        text += "similar average power "
        
    if 0.9 <= irr_ratio <= 1.1:
        text += "despite similar irradiance"
    elif irr_ratio < 0.9:
        text += "due to lower irradiance"
    else:
        text += "despite higher irradiance"
        
    loss_diff = db["energy_loss_wh"] - da["energy_loss_wh"]
    if loss_diff > 5.0:
        text += ", with increased power loss"
    elif loss_diff < -5.0:
        text += ", with reduced power loss"
        
    health_diff = res_b["avg_health_score"] - res_a["avg_health_score"]
    if health_diff < -5:
        text += " and a lower average health score."
    elif health_diff > 5:
        text += " and a higher average health score."
    else:
        text += " and a comparable health score."
        
    return text

def _empty_scenario_result(name: str) -> dict:
    return {
        "name": name,
        "daily": {},
        "events": {},
        "avg_health_score": 0.0,
        "ai_condition_distribution": {},
        "avg_ai_confidence": 0.0,
        "df": pd.DataFrame(),
        "health_history": []
    }
