from typing import List, Dict, Any

def generate_recommendations(root_cause_result: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Generate deterministic, safety-bounded engineering recommendations based on the root-cause diagnosis.
    Never generate commands that alter hardware state.
    """
    recs = []
    
    primary = root_cause_result.get("primary_cause")
    if not primary:
        return recs
        
    cause_name = primary.get("name", "")
    
    if cause_name == "POSSIBLE PARTIAL SHADING":
        recs.append({
            "priority": "MEDIUM",
            "category": "INSPECTION",
            "action": "Inspect physical surroundings for new shading.",
            "reason": "Sudden or localized power loss often correlates with physical obstructions (trees, debris) blocking specific panels.",
            "urgency": "Review during next scheduled maintenance.",
            "requires_human_verification": True
        })
        recs.append({
            "priority": "LOW",
            "category": "ANALYSIS",
            "action": "Compare affected operating periods against historical output.",
            "reason": "Determine if shading is seasonal or a new permanent obstruction.",
            "urgency": "None",
            "requires_human_verification": False
        })
        
    elif cause_name == "POSSIBLE SOILING / DUST":
        recs.append({
            "priority": "LOW",
            "category": "INSPECTION",
            "action": "Visually inspect module surface.",
            "reason": "Gradual decline in PR suggests uniform soiling accumulation.",
            "urgency": "Review during next scheduled maintenance.",
            "requires_human_verification": True
        })
        recs.append({
            "priority": "LOW",
            "category": "MAINTENANCE",
            "action": "Compare performance before/after cleaning. Do not recommend cleaning blindly if evidence is weak.",
            "reason": "Validate the economic benefit of physical cleaning.",
            "urgency": "None",
            "requires_human_verification": True
        })
        
    elif cause_name == "MPPT OPERATING-POINT DEVIATION":
        recs.append({
            "priority": "MEDIUM",
            "category": "DIAGNOSTICS",
            "action": "Inspect controller operating-point behavior and verify MPPT reference vs measured PV voltage.",
            "reason": "The system is consistently missing the optimal power point, leading to direct yield loss.",
            "urgency": "Within 1 week.",
            "requires_human_verification": True
        })
        recs.append({
            "priority": "HIGH",
            "category": "INSPECTION",
            "action": "Check wiring/connectors if deviation persists.",
            "reason": "High series resistance can cause voltage drop between array and controller.",
            "urgency": "High",
            "requires_human_verification": True
        })

    elif cause_name == "MPPT INSTABILITY":
        recs.append({
            "priority": "MEDIUM",
            "category": "DIAGNOSTICS",
            "action": "Review voltage/reference time-series and inspect controller tuning/configuration.",
            "reason": "Oscillation wastes power and can stress switching components.",
            "urgency": "Within 1 week.",
            "requires_human_verification": True
        })
        recs.append({
            "priority": "LOW",
            "category": "SENSOR",
            "action": "Check for unstable sensor measurements.",
            "reason": "Noisy current or voltage sensors can cause the MPPT algorithm to hunt continuously.",
            "urgency": "None",
            "requires_human_verification": True
        })

    elif cause_name == "POSSIBLE OPEN-CIRCUIT CONDITION":
        recs.append({
            "priority": "HIGH",
            "category": "SAFETY",
            "action": "Stop treating the condition as normal generation. Inspect electrical connections using appropriate safety procedures.",
            "reason": "Voltage is present but no current is flowing, indicating a severed string, blown fuse, or open switch.",
            "urgency": "Immediate",
            "requires_human_verification": True
        })
        
    elif cause_name == "POSSIBLE SHORT-CIRCUIT CONDITION":
        recs.append({
            "priority": "CRITICAL",
            "category": "SAFETY",
            "action": "Flag HIGH severity. Recommend appropriate electrical safety inspection. Do NOT attempt to reset remotely.",
            "reason": "Extremely high current with low voltage implies a dangerous short circuit or bypassed load.",
            "urgency": "Immediate",
            "requires_human_verification": True
        })
        
    elif cause_name == "DATA QUALITY ANOMALY":
        recs.append({
            "priority": "MEDIUM",
            "category": "SYSTEM",
            "action": "Check sensor communication, timestamp sequence, and packet validity.",
            "reason": "Data contains NaN, Infinity, or impossible physical relationships.",
            "urgency": "Monitor",
            "requires_human_verification": False
        })
        
    elif cause_name == "LOW SOLAR RESOURCE":
        recs.append({
            "priority": "LOW",
            "category": "INFO",
            "action": "No action required. System is operating normally for current irradiance levels.",
            "reason": "Insufficient solar energy available.",
            "urgency": "None",
            "requires_human_verification": False
        })
        
    elif cause_name == "NORMAL OPERATION":
        recs.append({
            "priority": "LOW",
            "category": "INFO",
            "action": "Continue normal monitoring.",
            "reason": "All parameters are within expected bounds.",
            "urgency": "None",
            "requires_human_verification": False
        })

    return recs
