import pandas as pd
import numpy as np

def prepare_visualization_data(df: pd.DataFrame, max_points: int = 2000) -> pd.DataFrame:
    """
    Prepares a clean plotting dataset from raw telemetry.
    Handles downsampling, missing columns, and NaN/Infinity.
    """
    if df is None or df.empty:
        return pd.DataFrame()
        
    df_clean = df.copy()
    
    # 1. Handle missing core columns with unavailable state (np.nan)
    core_cols = [
        "time", "irradiance", "voltage", "current", "power", 
        "expected_power", "power_loss", "performance_ratio", 
        "mppt_reference_voltage", "temperature", "health_score"
    ]
    
    for col in core_cols:
        if col not in df_clean.columns:
            df_clean[col] = np.nan
        else:
            # Replace infinity with NaN
            df_clean[col] = df_clean[col].replace([np.inf, -np.inf], np.nan)

    # If missing calculated metrics, compute them for visualization layer
    if df_clean["expected_power"].isna().all() and not df_clean["irradiance"].isna().all():
        from analytics.calculations import calculate_expected_power, calculate_performance_ratio
        
        temps = df_clean["temperature"]
        
        # Calculate vectorized expected power
        def safe_exp(irr, t):
            if np.isnan(irr): return np.nan
            return calculate_expected_power(irr, t if not np.isnan(t) else 25.0)
            
        df_clean["expected_power"] = [safe_exp(irr, t) for irr, t in zip(df_clean["irradiance"], temps)]
        
        pr_list = []
        loss_list = []
        for p, ep in zip(df_clean["power"], df_clean["expected_power"]):
            if np.isnan(p) or np.isnan(ep):
                pr_list.append(np.nan)
                loss_list.append(np.nan)
            else:
                res = calculate_performance_ratio(p, ep)
                pr_list.append(res["performance_ratio"])
                loss_list.append(res["power_loss_w"])
                
        df_clean["performance_ratio"] = pr_list
        df_clean["power_loss"] = loss_list
            
    # Sort by time just in case of backwards timestamps
    if not df_clean["time"].isna().all():
        df_clean = df_clean.sort_values(by="time").reset_index(drop=True)
        
    # Downsample if too large
    if len(df_clean) > max_points:
        factor = max(1, len(df_clean) // max_points)
        df_clean = df_clean.iloc[::factor].copy()
        
    return df_clean

def prepare_cumulative_energy(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepare cumulative energy generation data.
    """
    if df is None or df.empty or "time" not in df.columns or "power" not in df.columns:
        return pd.DataFrame()
        
    df_clean = df.copy()
    df_clean = df_clean.sort_values(by="time")
    
    # Calculate time delta in hours
    df_clean["time_diff_hours"] = df_clean["time"].diff().fillna(0) / 3600.0
    # Handle irregular jumps by capping max delta if needed, but for now just use diff
    df_clean.loc[df_clean["time_diff_hours"] < 0, "time_diff_hours"] = 0
    
    df_clean["actual_energy_wh"] = (df_clean["power"].fillna(0) * df_clean["time_diff_hours"]).cumsum()
    
    if "expected_power" in df_clean.columns:
        df_clean["expected_energy_wh"] = (df_clean["expected_power"].fillna(0) * df_clean["time_diff_hours"]).cumsum()
    else:
        df_clean["expected_energy_wh"] = np.nan
        
    return df_clean

def extract_fault_timeline(events: list) -> pd.DataFrame:
    """Prepare a dataframe of fault timeline markers."""
    if not events:
        return pd.DataFrame(columns=["time", "severity", "condition", "duration"])
        
    markers = []
    for ev in events:
        markers.append({
            "time": ev.get("timestamp_start", 0),
            "severity": ev.get("severity", "UNKNOWN"),
            "condition": ev.get("condition", "UNKNOWN"),
            "duration": ev.get("duration", 0)
        })
    return pd.DataFrame(markers)
