import json
from datetime import datetime
from typing import Any, Dict
from analytics.alerts import generate_alerts, summarize_alerts

def generate_report(scenario_data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a structured technical report from evaluated scenario data."""
    if not scenario_data or scenario_data.get("df") is None or scenario_data["df"].empty:
        return _empty_report()
        
    daily = scenario_data.get("daily", {})
    events = scenario_data.get("events", {})
    
    all_events = events.get("all_events", [])
    alerts = generate_alerts(all_events)
    alert_summary = summarize_alerts(alerts)
    
    report = {
        "metadata": {
            "generated_timestamp": datetime.now().isoformat(),
            "dataset_source": scenario_data.get("name", "Unknown"),
            "analysis_type": daily.get("analysis_type", "NO GENERATION"),
            "dataset_coverage_hours": daily.get("duration_hours", 0.0),
            "samples": len(scenario_data.get("df", []))
        },
        "solar_system_summary": {
            "average_irradiance": daily.get("avg_active_irradiance", 0.0),
            "peak_irradiance": daily.get("peak_irradiance", 0.0),
            "average_voltage": daily.get("avg_active_voltage", 0.0),
            "average_current": daily.get("avg_active_current", 0.0),
            "average_power": daily.get("avg_active_power", 0.0),
            "peak_power": daily.get("peak_power_w", 0.0),
            "energy_generated_wh": daily.get("energy_wh", 0.0),
            "expected_energy_wh": daily.get("expected_energy_wh", 0.0),
            "power_loss_wh": daily.get("energy_loss_wh", 0.0),
            "performance_ratio": daily.get("performance_ratio", 0.0)
        },
        "mppt_analysis": {
            "power_tracking_ratio": daily.get("mppt", {}).get("power_tracking_ratio", 0.0),
            "stability": daily.get("mppt", {}).get("stability", "UNKNOWN"),
            "voltage_deviation": daily.get("mppt", {}).get("avg_voltage_deviation", 0.0),
            "mppt_grade": daily.get("mppt", {}).get("mppt_grade", "F")
        },
        "ai_diagnostics": {
            "condition_distribution": scenario_data.get("ai_condition_distribution", {}),
            "average_confidence": scenario_data.get("avg_ai_confidence", 0.0)
        },
        "solar_health": {
            "average_health_score": scenario_data.get("avg_health_score", 0.0)
        },
        "fault_event_analysis": {
            "total_events": events.get("total_events", 0),
            "total_faults": events.get("total_faults", 0),
            "high_severity_events": events.get("high_severity_events", 0),
            "medium_severity_events": events.get("medium_severity_events", 0),
            "longest_event_sec": events.get("longest_event_sec", 0.0),
            "most_frequent_condition": events.get("most_frequent_condition", "N/A"),
            "recovery_rate": events.get("recovery_rate", 1.0)
        },
        "alert_summary": alert_summary,
        "engineering_conclusion": _generate_engineering_conclusion(scenario_data, daily, events, alert_summary)
    }
    return report

def _generate_engineering_conclusion(scenario_data, daily, events, alert_summary) -> str:
    conds = scenario_data.get("ai_condition_distribution", {})
    most_common = max(conds, key=conds.get) if conds else "Unknown"
    health = scenario_data.get("avg_health_score", 0.0)
    pr = daily.get("performance_ratio", 0.0)
    
    text = f"The system is primarily operating in a '{most_common}' condition. "
    
    if health >= 90:
        text += "Overall system condition is EXCELLENT. "
    elif health >= 70:
        text += "Overall system condition is DEGRADED. "
    else:
        text += "Overall system condition is CRITICAL. "
        
    text += f"The strongest positive indicator is a Performance Ratio of {pr:.1%}. " if pr >= 0.9 else ""
    
    if alert_summary.get("high", 0) > 0:
        text += f"The strongest negative indicator is the presence of {alert_summary['high']} HIGH severity alerts. "
        text += "Immediate investigation is HIGHLY RECOMMENDED. "
    elif alert_summary.get("medium", 0) > 0:
        text += "Investigation is recommended during the next maintenance cycle. "
    else:
        text += "No immediate investigation is required. "
        
    text += "Important limitations: This analysis relies on the available simulated telemetry and heuristic models. It does not replace a physical certified PV hardware inspection."
    return text

def _empty_report() -> Dict[str, Any]:
    return {
        "metadata": {"analysis_type": "NO GENERATION"},
        "solar_system_summary": {},
        "mppt_analysis": {},
        "ai_diagnostics": {},
        "solar_health": {},
        "fault_event_analysis": {},
        "alert_summary": {},
        "engineering_conclusion": "No data available for analysis."
    }

def export_json(report: Dict[str, Any]) -> str:
    return json.dumps(report, indent=2)

def export_markdown(report: Dict[str, Any]) -> str:
    if "dataset_source" not in report.get("metadata", {}):
        return "No data available."
        
    md = "# SolarAI Technical Report\n\n"
    md += f"**Generated:** {report['metadata']['generated_timestamp']}\n"
    md += f"**Source:** {report['metadata']['dataset_source']}\n"
    md += f"**Analysis Type:** {report['metadata']['analysis_type']}\n\n"
    
    md += "## Engineering Conclusion\n"
    md += f"{report['engineering_conclusion']}\n\n"
    
    md += "## Solar System Summary\n"
    for k, v in report.get("solar_system_summary", {}).items():
        if isinstance(v, float):
            md += f"- **{k.replace('_', ' ').title()}**: {v:.2f}\n"
        else:
            md += f"- **{k.replace('_', ' ').title()}**: {v}\n"
            
    md += "\n## MPPT Analysis\n"
    for k, v in report.get("mppt_analysis", {}).items():
        if isinstance(v, float):
            md += f"- **{k.replace('_', ' ').title()}**: {v:.2f}\n"
        else:
            md += f"- **{k.replace('_', ' ').title()}**: {v}\n"
            
    md += "\n## Alerts & Events\n"
    md += f"- **Health Score:** {report.get('solar_health', {}).get('average_health_score', 0):.1f}/100\n"
    md += f"- **Active Alerts:** {report.get('alert_summary', {}).get('total_active', 0)}\n"
    md += f"- **Total Faults:** {report.get('fault_event_analysis', {}).get('total_faults', 0)}\n"
    
    return md

def export_csv(report: Dict[str, Any]) -> str:
    """Flatten the report into a 3-column CSV: Category, Metric, Value"""
    import io
    import csv
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Category", "Metric", "Value"])
    
    for category, data in report.items():
        if isinstance(data, dict):
            for metric, value in data.items():
                writer.writerow([category.replace('_', ' ').title(), metric.replace('_', ' ').title(), value])
        else:
            writer.writerow(["General", category.replace('_', ' ').title(), data])
            
    return output.getvalue()
