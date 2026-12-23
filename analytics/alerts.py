from typing import Any, List, Dict

class AlertThresholds:
    SEVERE_POWER_LOSS_PR = 0.50
    SIGNIFICANT_POWER_LOSS_PR = 0.75
    MIN_EXPECTED_POWER_W = 10.0
    EXCESSIVE_VOLTAGE_DEVIATION = 3.0

def generate_alerts(all_events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convert deterministic fault events into actionable engineering alerts."""
    alerts = []
    for event in all_events:
        alert = _create_alert(event)
        if alert:
            alerts.append(alert)
    return alerts

def _create_alert(event: Dict[str, Any]) -> Dict[str, Any]:
    alert_severity = "LOW"
    category = "INFORMATION"
    title = event.get("condition", "Unknown")
    messages = []
    
    cond_severity = event.get("severity", "LOW")
    evidence = event.get("evidence", [])
    
    avg_expected = event.get("expected_power_avg", 0.0)
    avg_actual = event.get("actual_power_avg", 0.0)
    pr = avg_actual / avg_expected if avg_expected > AlertThresholds.MIN_EXPECTED_POWER_W else 1.0
    
    has_unstable = any("Unstable MPPT" in ev for ev in evidence)
    has_sudden_drop = any("Sudden power drop" in ev for ev in evidence)
    has_exc_voltage = any("Excessive MPPT voltage deviation" in ev for ev in evidence) or (event.get("mppt_status") == "UNSTABLE / HIGH OSCILLATION")
    
    is_critical = False
    
    # 1. CRITICAL / HIGH alerts
    if cond_severity == "HIGH":
        is_critical = True
        title = "CRITICAL FAULT DETECTED"
        messages.append(f"AI classified state as {event.get('condition')}")
        
    if avg_expected > AlertThresholds.MIN_EXPECTED_POWER_W and pr < AlertThresholds.SEVERE_POWER_LOSS_PR:
        is_critical = True
        title = "SEVERE POWER LOSS" if not title.startswith("CRITICAL") else title
        messages.append(f"Performance ratio dropped to {pr:.1%} (severe)")
        
    if has_sudden_drop and has_unstable:
        is_critical = True
        messages.append("Persistent abnormal electrical behavior detected")
        
    if is_critical:
        alert_severity = "HIGH"
        category = "CRITICAL"
        
    # 2. WARNING / MEDIUM alerts
    elif cond_severity == "MEDIUM" or (avg_expected > AlertThresholds.MIN_EXPECTED_POWER_W and pr < AlertThresholds.SIGNIFICANT_POWER_LOSS_PR) or has_unstable or has_exc_voltage or has_sudden_drop:
        alert_severity = "MEDIUM"
        category = "WARNING"
        if cond_severity == "MEDIUM":
            title = f"System Warning: {event.get('condition')}"
            messages.append(f"AI identified {event.get('condition')}")
        else:
            title = "Performance Warning"
            
        if avg_expected > AlertThresholds.MIN_EXPECTED_POWER_W and pr < AlertThresholds.SIGNIFICANT_POWER_LOSS_PR:
            messages.append(f"Significant PR degradation ({pr:.1%})")
        if has_unstable or has_exc_voltage:
            messages.append("MPPT tracking instability or excessive deviation")
        if has_sudden_drop:
            messages.append("Sudden unexpected power drop")
            
    # 3. INFORMATION / LOW alerts
    elif cond_severity == "INFORMATIONAL" or "Low Irradiance" in event.get("condition", ""):
        alert_severity = "LOW"
        category = "INFORMATION"
        title = "Low Irradiance"
        messages.append("System is operating in low light conditions")
        
    elif event.get("recovered"):
        pass # Handle recovered below
        
    else:
        # It's a plain NORMAL event that hasn't recovered (e.g. active normal generation)
        if avg_actual > 0 and avg_expected > 0:
            title = "Active Generation"
            messages.append("System is generating power normally")
        else:
            # Filter out generic normal zero-power at night to avoid spam
            return None
            
    if event.get("recovered"):
        title = f"{title} (Recovered)"
        messages.append("System has recovered to normal operation.")

    return {
        "alert_id": event.get("event_id", "unknown"),
        "timestamp": event.get("last_timestamp", 0.0),
        "duration": event.get("duration", 0.0),
        "severity": alert_severity,
        "category": category,
        "title": title,
        "message": " | ".join(messages) if messages else "See evidence log.",
        "evidence": list(evidence),
        "recommended_action": event.get("recommendation", "Continue monitoring."),
        "source": "SolarAI Alert Engine",
        "recovered": event.get("recovered", False)
    }

def summarize_alerts(alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
    active = [a for a in alerts if not a.get("recovered")]
    return {
        "total_active": len(active),
        "high": len([a for a in active if a["severity"] == "HIGH"]),
        "medium": len([a for a in active if a["severity"] == "MEDIUM"]),
        "low": len([a for a in active if a["severity"] == "LOW"]),
        "recovered": len([a for a in alerts if a.get("recovered")])
    }
