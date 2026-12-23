from analytics.report import generate_report, export_json, export_markdown, export_csv

def test_report_empty():
    res = generate_report({})
    assert res["engineering_conclusion"] == "No data available for analysis."
    assert "metadata" in res
    
def test_report_basic_formats():
    scenario = {
        "name": "Test Scenario",
        "df": __import__("pandas").DataFrame([1]), # Mock so it passes empty check
        "daily": {
            "analysis_type": "FULL DAY",
            "avg_active_irradiance": 500,
            "performance_ratio": 0.85
        },
        "events": {
            "all_events": [],
            "total_events": 0,
            "total_faults": 0
        },
        "avg_health_score": 85.0,
        "ai_condition_distribution": {"Normal": 10},
        "avg_ai_confidence": 0.95
    }
    
    report = generate_report(scenario)
    
    assert report["metadata"]["dataset_source"] == "Test Scenario"
    assert "DEGRADED" in report["engineering_conclusion"]
    
    json_out = export_json(report)
    assert "Test Scenario" in json_out
    
    md_out = export_markdown(report)
    assert "# SolarAI Technical Report" in md_out
    assert "Test Scenario" in md_out
    
    csv_out = export_csv(report)
    assert "Category,Metric,Value" in csv_out
    assert "Test Scenario" in csv_out
