import pandas as pd
import numpy as np
from typing import Dict, Any
from analytics.calculations import calculate_expected_power

def analyze_historical_trends(df: pd.DataFrame) -> Dict[str, Any]:
    """Calculate advanced historical analytics and engineering trends."""
    if df is None or df.empty:
        return _empty_historical()

    # Clean data
    df_clean = df.copy()
    for col in ['irradiance', 'voltage', 'current', 'power', 'temperature', 'mppt_reference_voltage']:
        if col in df_clean:
            df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce').fillna(0.0)
            df_clean[col] = df_clean[col].replace([np.inf, -np.inf], 0.0)
        else:
            df_clean[col] = 0.0

    if 'time' not in df_clean:
        df_clean['time'] = np.arange(len(df_clean))
    else:
        df_clean['time'] = pd.to_numeric(df_clean['time'], errors='coerce').fillna(0.0)

    # 1. Time-window statistics
    stats = {}
    for col in ['irradiance', 'power', 'voltage', 'current', 'mppt_reference_voltage', 'temperature']:
        stats[col] = {
            'min': float(df_clean[col].min()),
            'max': float(df_clean[col].max()),
            'mean': float(df_clean[col].mean()),
            'median': float(df_clean[col].median()),
            'std': float(df_clean[col].std())
        }

    # Time calculations
    time_diff_sec = df_clean['time'].diff().fillna(0)
    time_diff_sec[time_diff_sec < 0] = 1.0 # Handle irregular/resetting timestamps safely
    if time_diff_sec.sum() == 0:
        time_diff_sec = pd.Series([1.0] * len(df_clean))
    time_diff_hours = time_diff_sec / 3600.0

    total_duration_hours = time_diff_hours.sum()

    # 2. Operating condition analysis
    active_mask = (df_clean['irradiance'] > 10)
    day_duration = time_diff_hours[active_mask].sum()
    night_duration = total_duration_hours - day_duration

    low_irr_mask = active_mask & (df_clean['irradiance'] < 200)
    low_irr_duration = time_diff_hours[low_irr_mask].sum()

    # Instantaneous PR
    df_clean['expected_power'] = df_clean.apply(
        lambda row: calculate_expected_power(row['irradiance'], row['temperature']), axis=1
    )
    df_clean['pr'] = np.where(df_clean['expected_power'] > 0, df_clean['power'] / df_clean['expected_power'], 0)
    
    underperf_mask = active_mask & (df_clean['pr'] < 0.7)
    underperf_duration = time_diff_hours[underperf_mask].sum()

    # Voltage instability (high variance in short time)
    vol_diff = df_clean['voltage'].diff().abs()
    instability_mask = active_mask & (vol_diff > 2.0)
    instability_count = instability_mask.sum()

    # 3. Trend Direction (Linear Regression on PR)
    # We want to see if PR is improving or declining over the dataset
    trend_direction = "INSUFFICIENT_DATA"
    if active_mask.sum() > 10:
        active_pr = df_clean.loc[active_mask, 'pr'].values
        x = np.arange(len(active_pr))
        # Fit a simple line y = mx + c
        A = np.vstack([x, np.ones(len(x))]).T
        m, c = np.linalg.lstsq(A, active_pr, rcond=None)[0]
        
        # If PR slope over the dataset is significant (> 0.05 per 1000 samples)
        # We need a normalized slope depending on dataset size
        # slope is change per sample. Total change = m * len
        total_change = m * len(x)
        if total_change > 0.05:
            trend_direction = "IMPROVING"
        elif total_change < -0.05:
            trend_direction = "DECLINING"
        else:
            trend_direction = "STABLE"

    return {
        "statistics": stats,
        "operating_conditions": {
            "total_duration_hours": float(total_duration_hours),
            "day_duration_hours": float(day_duration),
            "night_duration_hours": float(night_duration),
            "low_irradiance_hours": float(low_irr_duration),
            "underperformance_hours": float(underperf_duration),
            "voltage_instability_events": int(instability_count)
        },
        "trend_direction": trend_direction
    }

def _empty_historical() -> Dict[str, Any]:
    stats = {}
    for col in ['irradiance', 'power', 'voltage', 'current', 'mppt_reference_voltage', 'temperature']:
        stats[col] = {'min': 0.0, 'max': 0.0, 'mean': 0.0, 'median': 0.0, 'std': 0.0}
        
    return {
        "statistics": stats,
        "operating_conditions": {
            "total_duration_hours": 0.0,
            "day_duration_hours": 0.0,
            "night_duration_hours": 0.0,
            "low_irradiance_hours": 0.0,
            "underperformance_hours": 0.0,
            "voltage_instability_events": 0
        },
        "trend_direction": "INSUFFICIENT_DATA"
    }
