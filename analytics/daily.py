import pandas as pd
import numpy as np
from analytics.calculations import calculate_expected_power
from analytics.mppt import analyze_mppt_performance

def calculate_daily_summary(df_raw: pd.DataFrame, df_mapped: pd.DataFrame) -> dict:
    """Calculate a 24-hour daily solar summary."""
    if df_mapped.empty or df_raw.empty:
        return _empty_daily_result()
        
    time_series = df_raw['time'] if 'time' in df_raw else pd.Series(np.arange(len(df_mapped)))
    
    time_diff_sec = time_series.diff().fillna(0)
    if time_diff_sec.sum() == 0:
        time_diff_sec = pd.Series([1.0] * len(time_series))
        
    time_diff_hours = time_diff_sec / 3600.0
    
    dataset_coverage_sec = time_series.iloc[-1] - time_series.iloc[0] if len(time_series) > 1 else 0.0
    dataset_coverage_hours = dataset_coverage_sec / 3600.0
    
    power = df_mapped.get('power', pd.Series([0.0]*len(df_mapped))).fillna(0)
    irradiance = df_mapped.get('irradiance', pd.Series([0.0]*len(df_mapped))).fillna(0)
    voltage = df_mapped.get('voltage', pd.Series([0.0]*len(df_mapped))).fillna(0)
    current = df_mapped.get('current', pd.Series([0.0]*len(df_mapped))).fillna(0)
    
    energy_wh = (power * time_diff_hours).sum()
    energy_kwh = energy_wh / 1000.0
    
    active_mask = (irradiance > 10) & (power > 0)
    
    active_times = time_series[active_mask]
    if not active_times.empty:
        active_duration_hours = time_diff_hours[active_mask].sum()
    else:
        active_duration_hours = 0.0
        
    if active_duration_hours == 0.0 and power[active_mask].empty:
        analysis_type = "NO GENERATION"
    elif dataset_coverage_hours >= 23.5:
        analysis_type = "FULL DAY"
    else:
        analysis_type = "PARTIAL PERIOD"
        
    report_title = "24-HOUR SOLAR SUMMARY" if analysis_type == "FULL DAY" else "PARTIAL-PERIOD SOLAR SUMMARY"
        
    if not power[active_mask].empty:
        peak_idx = power.idxmax()
        peak_time_sec = time_series.iloc[peak_idx]
    else:
        peak_time_sec = 0
        
    def sec_to_hhmm(sec: float) -> str:
        h = int((sec % 86400) // 3600)
        m = int((sec % 3600) // 60)
        return f"{h:02d}:{m:02d}"
        
    peak_power = power.max()
    avg_active_power = power[active_mask].mean() if not power[active_mask].empty else 0.0
    
    max_irr = irradiance.max()
    avg_active_irr = irradiance[active_mask].mean() if not irradiance[active_mask].empty else 0.0
    
    min_v = voltage.min()
    max_v = voltage.max()
    avg_v = voltage[active_mask].mean() if not voltage[active_mask].empty else 0.0
    
    min_i = current.min()
    max_i = current.max()
    avg_i = current[active_mask].mean() if not current[active_mask].empty else 0.0
    
    temp = df_mapped.get('temperature', pd.Series([25.0]*len(df_mapped))).fillna(25.0)
    
    expected_power = pd.Series([
        calculate_expected_power(irr, t) for irr, t in zip(irradiance, temp)
    ])
    expected_energy_wh = (expected_power * time_diff_hours).sum()
    energy_loss_wh = max(0.0, expected_energy_wh - energy_wh)
    performance_ratio = energy_wh / expected_energy_wh if expected_energy_wh > 0 else 0.0
    
    history_for_mppt = []
    mppt_ref = df_mapped.get('mppt_reference_voltage', pd.Series([0.0]*len(df_mapped))).fillna(0)
    for p, ep, v, vr, irr in zip(power, expected_power, voltage, mppt_ref, irradiance):
        history_for_mppt.append({
            "power": p, "expected_power": ep, "voltage": v, 
            "mppt_reference_voltage": vr, "irradiance": irr
        })
    mppt_res = analyze_mppt_performance(history_for_mppt)
    
    anomalies = []
    if performance_ratio > 0 and performance_ratio < 0.7:
        anomalies.append("Unusually low power for available irradiance")
    if mppt_res.get("voltage_deviation", 0) > 2.0:
        anomalies.append("Excessive MPPT voltage deviation")
    if mppt_res.get("stability") == "UNSTABLE / HIGH OSCILLATION":
        anomalies.append("Unstable MPPT tracking behavior")
    
    power_diff = power.diff().fillna(0)
    irr_diff = irradiance.diff().fillna(0)
    for p_diff, i_diff, p_prev in zip(power_diff, irr_diff, power.shift(1).fillna(0)):
        if p_diff < -5.0 and p_prev > 0 and (p_diff / p_prev) < -0.5 and abs(i_diff) < 50:
            anomalies.append("Sudden power drop detected independent of irradiance")
            break
            
    if not anomalies:
        anomalies.append("None detected")
        
    human_readable = f"""{report_title}

Dataset Coverage       {dataset_coverage_hours:.1f} h
Analysis Type          {analysis_type}

Energy Generated       {energy_kwh:.3f} kWh
Peak Power             {peak_power:.2f} W
Peak Generation        {sec_to_hhmm(peak_time_sec)}
Active Generation      {active_duration_hours:.1f} hours
Peak Irradiance        {max_irr:.0f} W/m²
Average Active Power   {avg_active_power:.2f} W

Performance
Power Tracking Ratio   {mppt_res.get('power_tracking_ratio', 0):.1%}
Performance Ratio      {performance_ratio:.1%}
MPPT Grade             {mppt_res.get('grade', 'N/A')}
MPPT Stability         {mppt_res.get('stability', 'UNKNOWN')}

Anomalies
"""
    for a in anomalies:
        human_readable += f"• {a}\n"
        
    return {
        "energy_wh": energy_wh,
        "energy_kwh": energy_kwh,
        "peak_power_w": peak_power,
        "peak_time_hhmm": sec_to_hhmm(peak_time_sec),
        "active_duration_hours": active_duration_hours,
        "max_irradiance": max_irr,
        "avg_active_irradiance": avg_active_irr,
        "avg_active_power": avg_active_power,
        "min_voltage": min_v,
        "max_voltage": max_v,
        "avg_voltage": avg_v,
        "min_current": min_i,
        "max_current": max_i,
        "avg_current": avg_i,
        "expected_energy_wh": expected_energy_wh,
        "energy_loss_wh": energy_loss_wh,
        "performance_ratio": performance_ratio,
        "mppt": mppt_res,
        "anomalies": anomalies,
        "dataset_coverage_hours": dataset_coverage_hours,
        "analysis_type": analysis_type,
        "report_title": report_title,
        "human_readable": human_readable.strip()
    }

def _empty_daily_result() -> dict:
    return {
        "energy_wh": 0.0,
        "energy_kwh": 0.0,
        "peak_power_w": 0.0,
        "peak_time_hhmm": "00:00",
        "active_duration_hours": 0.0,
        "max_irradiance": 0.0,
        "avg_active_irradiance": 0.0,
        "avg_active_power": 0.0,
        "min_voltage": 0.0,
        "max_voltage": 0.0,
        "avg_voltage": 0.0,
        "min_current": 0.0,
        "max_current": 0.0,
        "avg_current": 0.0,
        "expected_energy_wh": 0.0,
        "energy_loss_wh": 0.0,
        "performance_ratio": 0.0,
        "mppt": {},
        "anomalies": ["No data available"],
        "dataset_coverage_hours": 0.0,
        "analysis_type": "NO GENERATION",
        "report_title": "NO DATA",
        "human_readable": "No data available."
    }
