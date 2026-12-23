from analytics.events import EventTracker

def test_event_grouping():
    tracker = EventTracker(debounce_samples=3)
    for i in range(10):
        tracker.process_telemetry(i, "Partial Shading", 0.9, 1000, 10, 20, 80, "STABLE", "DIM", "Fix it", [])
        
    summary = tracker.get_summary()
    assert summary["total_events"] == 1
    assert summary["total_faults"] == 1
    assert summary["medium_severity_events"] == 1
    
def test_debounce_transient():
    tracker = EventTracker(debounce_samples=3)
    # 2 samples of normal
    tracker.process_telemetry(-1, "Normal", 0.9, 1000, 20, 20, 100, "STABLE", "OK", "None", [])
    tracker.process_telemetry(0, "Normal", 0.9, 1000, 20, 20, 100, "STABLE", "OK", "None", [])
    tracker.process_telemetry(1, "Normal", 0.9, 1000, 20, 20, 100, "STABLE", "OK", "None", [])
    # 1 sample of fault (transient)
    tracker.process_telemetry(2, "Possible Fault", 0.9, 1000, 0, 20, 20, "UNSTABLE", "ERR", "Fix", [])
    # back to normal
    tracker.process_telemetry(3, "Normal", 0.9, 1000, 20, 20, 100, "STABLE", "OK", "None", [])
    tracker.process_telemetry(4, "Normal", 0.9, 1000, 20, 20, 100, "STABLE", "OK", "None", [])
    
    summary = tracker.get_summary()
    assert summary["total_faults"] == 0
    assert summary["total_events"] == 1
    assert summary["all_events"][0]["condition"] == "Normal"

def test_event_recovery():
    tracker = EventTracker(debounce_samples=2)
    # Start with fault
    tracker.process_telemetry(0, "Possible Fault", 0.9, 1000, 0, 20, 20, "UNSTABLE", "ERR", "Fix", [])
    tracker.process_telemetry(1, "Possible Fault", 0.9, 1000, 0, 20, 20, "UNSTABLE", "ERR", "Fix", [])
    # Recover to normal
    tracker.process_telemetry(2, "Normal", 0.9, 1000, 20, 20, 100, "STABLE", "OK", "None", [])
    tracker.process_telemetry(3, "Normal", 0.9, 1000, 20, 20, 100, "STABLE", "OK", "None", [])
    
    summary = tracker.get_summary()
    assert summary["total_faults"] == 1
    assert summary["all_events"][0]["recovered"] is True
    assert summary["recovery_rate"] == 1.0

def test_severity_escalation():
    tracker = EventTracker(debounce_samples=2)
    tracker.process_telemetry(0, "Partial Shading", 0.9, 1000, 10, 20, 80, "STABLE", "DIM", "Fix", [])
    tracker.process_telemetry(1, "Partial Shading", 0.9, 1000, 10, 20, 80, "STABLE", "DIM", "Fix", [])
    # Escalate
    tracker.process_telemetry(2, "Possible Fault", 0.9, 1000, 0, 20, 20, "UNSTABLE", "ERR", "Fix", [])
    tracker.process_telemetry(3, "Possible Fault", 0.9, 1000, 0, 20, 20, "UNSTABLE", "ERR", "Fix", [])
    
    summary = tracker.get_summary()
    assert summary["total_faults"] == 1
    fault = summary["fault_events"][0]
    assert fault["severity"] == "HIGH"
    assert "Escalated to HIGH severity (Possible Fault)" in fault["evidence"]

def test_missing_data_handling():
    tracker = EventTracker(debounce_samples=2)
    tracker.process_telemetry(0, "Normal", float('nan'), float('nan'), float('nan'), float('nan'), 100, "UNKNOWN", "UNKNOWN", "", [])
    tracker.process_telemetry(1, "Normal", 0.9, 1000, 20, 20, 100, "STABLE", "OK", "", [])
    
    summary = tracker.get_summary()
    assert summary["total_events"] == 1
