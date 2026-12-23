"""Reusable solar analytics calculations for SolarAI."""
from __future__ import annotations
import statistics
import math

def calculate_power_statistics(power_series: list[float]) -> dict[str, float]:
    """Calculate instantaneous, average, and peak power."""
    if not power_series:
        return {"instantaneous_power_w": 0.0, "average_power_w": 0.0, "peak_power_w": 0.0}
    return {
        "instantaneous_power_w": power_series[-1],
        "average_power_w": statistics.mean(power_series),
        "peak_power_w": max(power_series)
    }

def calculate_simulated_energy(power_series: list[float], time_delta_hours: float = 1.0) -> dict[str, float]:
    """Calculate simulated energy in Wh and daily energy estimate.
    
    NOTE: Represents Simulated Energy, not physical generation unless using hardware data.
    """
    if not power_series:
        return {"simulated_energy_wh": 0.0, "simulated_daily_energy_wh": 0.0}
    
    energy_wh = sum(power_series) * time_delta_hours
    
    return {
        "simulated_energy_wh": energy_wh,
        "simulated_daily_energy_wh": energy_wh
    }

def calculate_signal_statistics(series: list[float], name_prefix: str) -> dict[str, float]:
    """Calculate min, max, and avg for a given signal."""
    if not series:
        return {f"{name_prefix}_min": 0.0, f"{name_prefix}_max": 0.0, f"{name_prefix}_avg": 0.0}
    return {
        f"{name_prefix}_min": min(series),
        f"{name_prefix}_max": max(series),
        f"{name_prefix}_avg": statistics.mean(series)
    }

def calculate_mppt_performance(voltage: float, current: float, mppt_v_ref: float, expected_pmp: float = 0.0) -> dict[str, float]:
    """Calculate MPPT tracking efficiency and reference tracking."""
    actual_power = voltage * current
    power_tracking_ratio = (actual_power / expected_pmp) if expected_pmp > 0 else 0.0
    voltage_deviation = abs(voltage - mppt_v_ref)
    
    return {
        "power_tracking_ratio": min(max(power_tracking_ratio, 0.0), 1.0),
        "operating_voltage_deviation": voltage_deviation
    }

def calculate_expected_power(irradiance: float, temperature: float, rated_power: float = 20.0, temp_coeff: float = -0.004) -> float:
    """Calculate expected power using a simplified linear model.
    Does not imply an experimentally calibrated field model.
    """
    if irradiance < 0 or not isinstance(irradiance, (int, float)):
        return 0.0
    if not isinstance(temperature, (int, float)):
        temperature = 25.0
        
    expected = rated_power * (irradiance / 1000.0) * (1 + temp_coeff * (temperature - 25.0))
    return max(0.0, expected)

def calculate_performance_ratio(actual_power: float, expected_power: float) -> dict[str, float]:
    """Calculate Performance Ratio (PR) and Power Loss."""
    if expected_power <= 0:
        return {"expected_power_w": 0.0, "actual_power_w": max(0.0, actual_power), "power_loss_w": 0.0, "performance_ratio": 1.0 if actual_power >= 0 else 0.0}
    
    loss = max(0.0, expected_power - actual_power)
    pr = actual_power / expected_power
    
    return {
        "expected_power_w": expected_power,
        "actual_power_w": actual_power,
        "power_loss_w": loss,
        "performance_ratio": max(0.0, pr)
    }

def calculate_health_score(pr: float, mppt_eff: float, ai_condition: str, cv_status: str) -> dict:
    """Calculate a composite SolarAI Health Score (0-100)."""

    def bounded_percentage(value: float) -> float:
        try:
            numeric = float(value)
        except (TypeError, ValueError, OverflowError):
            return 0.0
        if not math.isfinite(numeric):
            return 0.0
        return max(0.0, min(100.0, numeric * 100.0))

    # 1. Electrical Performance (40% weight)
    electrical_score = bounded_percentage(pr)
    
    # 2. MPPT Performance (20% weight)
    mppt_score = bounded_percentage(mppt_eff)
    
    # 3. AI Condition (30% weight)
    ai_mapping = {
        "Normal": 100.0,
        "Low Irradiance": 100.0,
        "Partial Shading": 60.0,
        "Soiling/Dust": 50.0,
        "Possible Fault": 20.0
    }
    ai_score = ai_mapping.get(ai_condition, 50.0)
    
    # 4. Visual Inspection (10% weight)
    cv_mapping = {
        "PANEL REGION LOCATED": 100.0,
        "VISUALLY DIM": 70.0,
        "PANEL NOT LOCATED": 0.0
    }
    cv_score = cv_mapping.get(cv_status, 50.0)
    
    composite = (electrical_score * 0.40) + (mppt_score * 0.20) + (ai_score * 0.30) + (cv_score * 0.10)
    
    reasons = []
    if electrical_score < 90: reasons.append(f"Electrical performance is low ({electrical_score:.1f}/100)")
    if mppt_score < 90: reasons.append(f"MPPT tracking efficiency is suboptimal ({mppt_score:.1f}/100)")
    if ai_score < 100: reasons.append(f"AI detected anomalous condition: {ai_condition}")
    if cv_score < 100: reasons.append(f"Visual check issue: {cv_status.lower()}")
    
    if not reasons: reasons.append("System is operating normally.")
    
    return {
        "health_score": round(composite),
        "electrical_score": round(electrical_score),
        "mppt_score": round(mppt_score),
        "ai_score": round(ai_score),
        "cv_score": round(cv_score),
        "explanation": reasons
    }
