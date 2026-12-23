"""Deterministic AI Explanation Engine for SolarAI."""
from __future__ import annotations

def generate_explanation(
    condition: str,
    confidence: float,
    severity: str,
    recommended_action: str,
    pr_stats: dict,
    mppt_stats: dict,
    cv_status: str,
    health: dict
) -> dict:
    """Generate a structured and human-readable explanation based on runtime evidence."""
    
    # 1 & 2: Condition and Confidence
    intro = f"SolarAI detected {condition} with {confidence:.0%} confidence. "
    
    # 3: Electrical Evidence
    pr = pr_stats.get("performance_ratio", 1.0)
    loss = pr_stats.get("power_loss_w", 0.0)
    
    electrical_str = ""
    if pr >= 0.95:
        electrical_str = "Power output is operating near expected levels for the current irradiance. "
    elif pr >= 0.80:
        electrical_str = f"Power output is slightly below expected levels (estimated {loss:.1f} W loss). "
    else:
        electrical_str = f"Power output is significantly below expected levels (estimated {loss:.1f} W loss). "
        
    # 4: MPPT Evidence
    eff = mppt_stats.get("power_tracking_ratio", 0.0)
    dev = mppt_stats.get("operating_voltage_deviation", 0.0)
    
    mppt_str = ""
    if eff >= 0.95 and dev < 1.0:
        mppt_str = "MPPT tracking remains stable and optimal. "
    elif eff < 0.95:
        mppt_str = f"MPPT power tracking ratio is reduced ({eff:.0%}). "
    else:
        mppt_str = f"MPPT voltage deviation observed ({dev:.1f} V). "
        
    # 5: Visual Evidence
    cv_str = ""
    if cv_status == "PANEL REGION LOCATED":
        cv_str = "The visual monitor located the panel region but found no strong visual brightness anomaly. "
    elif cv_status == "VISUALLY DIM":
        cv_str = "The visual monitor detected a visually dim panel region, which may correlate with shading or severe soiling. "
    elif cv_status == "PANEL NOT LOCATED":
        cv_str = "The visual monitor could not confidently locate the panel region, limiting visual corroboration. "
    else:
        cv_str = f"The visual monitor reported: {cv_status}. "

    # 8: Health Score
    health_score = health.get("health_score", 0)
    health_str = f"Overall system health is {health_score}/100. "
    
    # Primary Concern
    concern_str = ""
    if condition == "Normal":
        concern_str = "The system is functioning nominally. "
    elif condition == "Low Irradiance":
        concern_str = "The primary factor is low ambient light, not a systemic fault. "
    elif condition == "Partial Shading":
        concern_str = "The primary concern is reduced power production consistent with partial shading. "
    elif condition == "Soiling/Dust":
        concern_str = "The primary concern is uniform power reduction typical of soiling or dust accumulation. "
    else:
        concern_str = "The primary concern is severe power loss or anomalous electrical behavior indicative of a possible fault. "

    # 7: Action
    action_str = recommended_action

    # Compose human readable
    human_readable = intro + electrical_str + mppt_str + cv_str + health_str + concern_str + action_str

    return {
        "human_readable": human_readable,
        "structured": {
            "condition": condition,
            "confidence": confidence,
            "severity": severity,
            "electrical_evidence": electrical_str.strip(),
            "mppt_evidence": mppt_str.strip(),
            "visual_evidence": cv_str.strip(),
            "health_score": health_score,
            "health_reasons": health.get("explanation", []),
            "primary_concern": concern_str.strip(),
            "recommended_action": recommended_action
        }
    }
