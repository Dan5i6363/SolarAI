"""Fault Event History Subsystem."""
from __future__ import annotations
import uuid
from typing import Any

class EventTracker:
    def __init__(self, debounce_samples: int = 3, max_gap_seconds: float = 3600.0):
        self.events: list[dict[str, Any]] = []
        self.current_event: dict[str, Any] | None = None
        
        self.pending_condition: str | None = None
        self.pending_count: int = 0
        
        self.debounce_samples = debounce_samples
        self.max_gap_seconds = max_gap_seconds
        
        self._severity_map = {
            "Normal": "NORMAL",
            "Low Irradiance": "INFORMATIONAL",
            "Partial Shading": "MEDIUM",
            "Soiling/Dust": "MEDIUM",
            "Possible Fault": "HIGH"
        }
        
    def _create_event(self, timestamp: float, condition: str) -> dict[str, Any]:
        return {
            "event_id": str(uuid.uuid4()),
            "timestamp_start": timestamp,
            "timestamp_end": timestamp,
            "duration": 0.0,
            "condition": condition,
            "severity": self._severity_map.get(condition, "LOW"),
            "confidence_sum": 0.0,
            "irradiance_sum": 0.0,
            "actual_power_sum": 0.0,
            "expected_power_sum": 0.0,
            "power_loss_total_wh": 0.0,
            "health_score_min": 100,
            "mppt_status": "UNKNOWN",
            "visual_status": "UNKNOWN",
            "evidence": set(),
            "recommendation": "",
            "recovered": False,
            "sample_count": 0,
            "last_timestamp": timestamp
        }

    def _update_event_stats(
        self,
        event: dict[str, Any],
        timestamp: float,
        condition: str,
        confidence: float,
        irradiance: float,
        actual_power: float,
        expected_power: float,
        health_score: float,
        mppt_status: str,
        visual_status: str,
        recommendation: str,
        anomalies: list[str]
    ):
        # Handle time gap
        time_diff = max(0.0, timestamp - event["last_timestamp"])
        if time_diff > self.max_gap_seconds:
            # Force close due to missing data gap
            self._close_current_event(recovered=False)
            self.pending_condition = None
            self.pending_count = 0
            return self.process_telemetry(timestamp, condition, confidence, irradiance, actual_power, expected_power, health_score, mppt_status, visual_status, recommendation, anomalies)
            
        event["timestamp_end"] = timestamp
        event["duration"] = event["timestamp_end"] - event["timestamp_start"]
        event["last_timestamp"] = timestamp
        
        # Removed severity escalation from here to do it on debounced condition
            
        # Update running sums
        import math
        if not math.isnan(confidence): event["confidence_sum"] += confidence
        if not math.isnan(irradiance): event["irradiance_sum"] += irradiance
        if not math.isnan(actual_power): event["actual_power_sum"] += actual_power
        if not math.isnan(expected_power): event["expected_power_sum"] += expected_power
        
        # Integrate energy loss (W * hours)
        time_diff_hours = time_diff / 3600.0
        if not math.isnan(expected_power) and not math.isnan(actual_power):
            power_loss_w = max(0.0, expected_power - actual_power)
            event["power_loss_total_wh"] += power_loss_w * time_diff_hours
        
        if health_score < event["health_score_min"]:
            event["health_score_min"] = health_score
            
        if mppt_status and mppt_status != "UNKNOWN":
            event["mppt_status"] = mppt_status
        if visual_status and visual_status != "UNKNOWN":
            event["visual_status"] = visual_status
            
        if recommendation:
            event["recommendation"] = recommendation
            
        for anomaly in anomalies:
            event["evidence"].add(anomaly)
            
        event["sample_count"] += 1

    def _close_current_event(self, recovered: bool = False):
        if self.current_event:
            self.current_event["recovered"] = recovered
            # Compute averages
            count = max(1, self.current_event["sample_count"])
            self.current_event["confidence_avg"] = self.current_event["confidence_sum"] / count
            self.current_event["irradiance_avg"] = self.current_event["irradiance_sum"] / count
            self.current_event["actual_power_avg"] = self.current_event["actual_power_sum"] / count
            self.current_event["expected_power_avg"] = self.current_event["expected_power_sum"] / count
            
            # Convert evidence set to list
            self.current_event["evidence"] = sorted(list(self.current_event["evidence"]))
            
            self.events.append(self.current_event)
            self.current_event = None

    def process_telemetry(
        self,
        timestamp: float,
        condition: str,
        confidence: float,
        irradiance: float,
        actual_power: float,
        expected_power: float,
        health_score: float,
        mppt_status: str,
        visual_status: str,
        recommendation: str,
        anomalies: list[str]
    ):
        # Debounce logic
        if condition == self.pending_condition:
            self.pending_count += 1
        else:
            self.pending_condition = condition
            self.pending_count = 1
            
        confirmed_condition = None
        if self.pending_count >= self.debounce_samples:
            confirmed_condition = self.pending_condition
            
        # Grouping & Transitions
        if confirmed_condition:
            if not self.current_event:
                self.current_event = self._create_event(timestamp, confirmed_condition)
            else:
                # Is it a fundamentally different event?
                # E.g. recovering to Normal, or jumping from Normal to Fault
                current_severity = self.current_event["severity"]
                new_severity = self._severity_map.get(confirmed_condition, "LOW")
                
                is_recovery = (new_severity in ["NORMAL", "INFORMATIONAL"]) and (current_severity in ["MEDIUM", "HIGH"])
                is_new_fault = (current_severity in ["NORMAL", "INFORMATIONAL"]) and (new_severity in ["MEDIUM", "HIGH"])
                
                if is_recovery:
                    self._close_current_event(recovered=True)
                    self.current_event = self._create_event(timestamp, confirmed_condition)
                elif is_new_fault:
                    self._close_current_event(recovered=False)
                    self.current_event = self._create_event(timestamp, confirmed_condition)
                else:
                    # Escalation or condition change within same fault/normal category
                    if new_severity == "HIGH" and current_severity in ["MEDIUM", "LOW", "INFORMATIONAL", "NORMAL"]:
                        self.current_event["severity"] = "HIGH"
                        self.current_event["evidence"].add(f"Escalated to HIGH severity ({confirmed_condition})")
                        self.current_event["condition"] = f"{self.current_event['condition']} -> {confirmed_condition}"
                    elif new_severity == "MEDIUM" and current_severity in ["LOW", "INFORMATIONAL", "NORMAL"]:
                        self.current_event["severity"] = "MEDIUM"
                        self.current_event["evidence"].add(f"Escalated to MEDIUM severity ({confirmed_condition})")
                        self.current_event["condition"] = f"{self.current_event['condition']} -> {confirmed_condition}"
                
        # Always update the active event with the latest raw telemetry, even if it hasn't debounced to a new state yet
        if self.current_event:
            self._update_event_stats(
                self.current_event, timestamp, condition, confidence,
                irradiance, actual_power, expected_power, health_score,
                mppt_status, visual_status, recommendation, anomalies
            )
            
    def get_summary(self) -> dict[str, Any]:
        all_ev = self.events + ([self.current_event] if self.current_event else [])
        if not all_ev:
            return _empty_summary()
            
        fault_events = [e for e in all_ev if e["severity"] in ["MEDIUM", "HIGH"]]
        
        total_events = len(all_ev)
        total_faults = len(fault_events)
        high_severity = len([e for e in fault_events if e["severity"] == "HIGH"])
        medium_severity = len([e for e in fault_events if e["severity"] == "MEDIUM"])
        
        total_fault_duration = sum(e["duration"] for e in fault_events)
        total_power_loss = sum(e.get("power_loss_total_wh", 0.0) for e in fault_events)
        
        conditions = [e["condition"].split(" -> ")[0] for e in fault_events]
        most_frequent = max(set(conditions), key=conditions.count) if conditions else "N/A"
        
        longest_event = max(fault_events, key=lambda x: x["duration"])["duration"] if fault_events else 0.0
        
        recovered_faults = len([e for e in fault_events if e.get("recovered")])
        recovery_rate = recovered_faults / total_faults if total_faults > 0 else 1.0
        
        return {
            "total_events": total_events,
            "total_faults": total_faults,
            "high_severity_events": high_severity,
            "medium_severity_events": medium_severity,
            "total_fault_duration_sec": total_fault_duration,
            "estimated_power_loss_wh": total_power_loss,
            "most_frequent_condition": most_frequent,
            "longest_event_sec": longest_event,
            "recovery_rate": recovery_rate,
            "fault_events": fault_events,
            "all_events": all_ev
        }

def _empty_summary() -> dict[str, Any]:
    return {
        "total_events": 0,
        "total_faults": 0,
        "high_severity_events": 0,
        "medium_severity_events": 0,
        "total_fault_duration_sec": 0.0,
        "estimated_power_loss_wh": 0.0,
        "most_frequent_condition": "N/A",
        "longest_event_sec": 0.0,
        "recovery_rate": 1.0,
        "fault_events": [],
        "all_events": []
    }
