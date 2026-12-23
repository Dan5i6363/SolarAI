from typing import Dict, Any, List

def evaluate_system_health(health_score: int, pr: float, mppt_stability: str, active_alerts: List[Dict[str, Any]]) -> Dict[str, str]:
    """Generate deterministic decision support summary without LLM."""
    
    # 1. Health
    is_healthy = "YES" if health_score >= 80 else "NO"
    
    # 2. Production
    is_prod_ok = "YES" if pr >= 0.9 else "NO"
    
    # 3. MPPT Stability
    is_mppt_ok = "YES" if mppt_stability == "STABLE" else "NO"
    
    # 4. Anomalies
    has_anomalies = "YES" if active_alerts else "NO"
    
    # 5. Dominant Issue & 6. Recommendation
    if active_alerts:
        dom = max(active_alerts, key=lambda x: 3 if x['severity']=="HIGH" else 2 if x['severity']=="MEDIUM" else 1)
        dom_issue = dom['title']
        inspect = dom['recommended_action']
    else:
        dom_issue = "None"
        inspect = "System is operating normally."
        
    return {
        "is_healthy": is_healthy,
        "is_production_ok": is_prod_ok,
        "is_mppt_stable": is_mppt_ok,
        "has_active_anomalies": has_anomalies,
        "dominant_issue": dom_issue,
        "inspect_first": inspect
    }
