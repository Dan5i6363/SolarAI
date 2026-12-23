import streamlit as st
import pandas as pd
from pathlib import Path
import time

# --- IMPORTS FROM EXISTING PIPELINE ---
from ai.inference import predict
from simulation.cv_demo import run_demo_cv
from analytics.calculations import calculate_expected_power, calculate_performance_ratio, calculate_health_score
from analytics.mppt import analyze_mppt
from analytics.diagnostics import diagnose_performance
from analytics.visualization import prepare_visualization_data, prepare_cumulative_energy, extract_fault_timeline
from analytics.predictive import analyze_predictive_trends
from analytics.root_cause import analyze_root_cause
from analytics.recommendations import generate_recommendations
from analytics.events import EventTracker
from analytics.alerts import generate_alerts
from analytics.comparison import evaluate_scenario, generate_interpretation
from analytics.report import generate_report, export_json, export_csv, export_markdown
from simulation.data_sources import ReplaySource, LiveSource
from hardware.adapter import SerialTelemetryAdapter
from simulation.source import simulate_measurement, SCENARIOS

ROOT = Path(__file__).parent.parent

# --- SESSION STATE INITIALIZATION ---
if "history" not in st.session_state: st.session_state.history = []
if "replay_index" not in st.session_state: st.session_state.replay_index = 0
if "event_tracker" not in st.session_state: st.session_state.event_tracker = EventTracker()
if "playing" not in st.session_state: st.session_state.playing = False
if "op_mode" not in st.session_state: st.session_state.op_mode = "DEMO"

def change_mode():
    st.session_state.replay_index = 0
    st.session_state.history = []
    st.session_state.event_tracker = EventTracker()
    st.session_state.playing = False
    st.session_state.op_mode = st.session_state.new_op_mode

# --- SIDEBAR: OPERATING MODE & CONTROLS ---
with st.sidebar:
    st.header("OPERATING MODE")
    op_mode = st.segmented_control("Mode", ["DEMO", "REPLAY", "LIVE"], default=st.session_state.op_mode, key="new_op_mode", on_change=change_mode)

    st.divider()

    # Store configurations in session state so we can read them outside sidebar
    if op_mode == "DEMO":
        scenario = st.selectbox("Simulated PV condition", SCENARIOS, on_change=change_mode)
        if st.button("Advance Sample"): st.session_state.replay_index += 1
        st.session_state.scenario = scenario

    elif op_mode == "REPLAY":
        replay_source_type = st.selectbox("Replay File", ["OpenModelica CSV", "Uploaded CSV"], on_change=change_mode)
        upload = st.file_uploader("Upload CSV", type="csv") if replay_source_type == "Uploaded CSV" else None

        st.write("Controls")
        cc1, cc2, cc3, cc4 = st.columns(4)
        if cc1.button("◀", help="Previous"): st.session_state.replay_index = max(0, st.session_state.replay_index - 1)
        if cc2.button("⏸" if st.session_state.get("playing") else "▶", help="Play/Pause"): st.session_state.playing = not st.session_state.get("playing", False)
        if cc3.button("▶▶", help="Next"): st.session_state.replay_index += 1
        if cc4.button("⏹", help="Reset"): change_mode()

        speed = st.select_slider("Speed", options=[0.25, 0.5, 1.0, 2.0, 5.0, 10.0], value=1.0)
        st.session_state.replay_speed = speed
        st.session_state.replay_source_type = replay_source_type
        st.session_state.upload = upload

    elif op_mode == "LIVE":
        serial_port = st.text_input("Serial Port (e.g. COM3)", value="")
        if st.button("Connect"):
            adapter = SerialTelemetryAdapter(port=serial_port)
            adapter.connect()
            st.session_state.live_adapter = adapter
        if st.button("Disconnect"):
            if "live_adapter" in st.session_state:
                st.session_state.live_adapter.disconnect()
                del st.session_state.live_adapter

# --- DATA SOURCE RESOLUTION ---
source_indicator = ""
measurement = None
connection_status = None
adapter = None

if op_mode == "LIVE":
    adapter = st.session_state.get("live_adapter", None)
    source = LiveSource(adapter)
    try:
        measurement = source.read()
        source_indicator = "DATA SOURCE: LIVE TELEMETRY"
        connection_status = "CONNECTED" if adapter and adapter.connected else ("DISCONNECTED" if adapter else "NOT CONFIGURED")
    except RuntimeError as e:
        source_indicator = "DATA SOURCE: LIVE TELEMETRY"
        connection_status = str(e).replace("LIVE SOURCE ", "")
        measurement = None

elif op_mode == "REPLAY":
    source_indicator = "DATA SOURCE: OPENMODELICA REPLAY" if st.session_state.get("replay_source_type") == "OpenModelica CSV" else "DATA SOURCE: UPLOADED REPLAY"
    try:
        if st.session_state.get("replay_source_type") == "Uploaded CSV" and st.session_state.get("upload"):
            replay_path = ROOT/"data"/"_dashboard_replay.csv"
            replay_path.write_bytes(st.session_state.upload.getvalue())
            source = ReplaySource(replay_path)
        else:
            source = ReplaySource(ROOT/"data"/"SolarAI_MPPT_simulation_res.csv")

        source.index = st.session_state.replay_index
        measurement = source.read()

        # Progress tracking in sidebar
        total_len = source.get_dataset_length()
        progress = min(1.0, source.index / total_len) if total_len > 0 else 0.0
        t_curr = measurement.get('time', source.index)
        t_total = source.frame['time'].iloc[-1] if 'time' in source.frame else total_len
        with st.sidebar:
            st.progress(progress)
            st.caption(f"Time: {t_curr:.1f}s / {t_total:.1f}s | Progress: {progress:.1%}")

    except Exception as e:
        st.error(f"Replay Error: {e}")
        st.stop()

else: # DEMO
    source_indicator = "DATA SOURCE: SYNTHETIC DEMO"
    demo_res = simulate_measurement(st.session_state.get("scenario", "Normal"), seed=42+st.session_state.replay_index)
    measurement = demo_res.to_dict()

# --- TOP HEADER ---
st.markdown("## SOLARAI")
st.markdown("#### AI-Powered Solar PV Monitoring & Diagnostic Platform")
st.write(f"**OPERATING MODE:** {op_mode}")
st.write(f"**{source_indicator}**")
if connection_status:
    st.write(f"**CONNECTION:** {connection_status}")

# Halt if no measurement
if not measurement:
    st.warning("Awaiting telemetry data...")
    st.stop()

# --- PROCESS PIPELINE ---
# 1. AI Diagnosis
cv_status, cv_image = run_demo_cv(measurement["irradiance"]) if op_mode == "DEMO" else ("Camera disabled (Replay/Live mode)", None)
ai_input = {k: measurement.get(k, 0.0) for k in ["irradiance", "voltage", "current", "power", "temperature"]}
result = predict(ai_input)
result["cv"] = {"visual_condition": cv_status, "image": cv_image}

# 2. Analytics & MPPT
expected_p = calculate_expected_power(measurement["irradiance"], measurement.get("temperature", 25.0))
mppt_stats = analyze_mppt(measurement)
pr_stats = calculate_performance_ratio(measurement["power"], expected_p)
health = calculate_health_score(pr_stats["performance_ratio"], mppt_stats.get("power_tracking_ratio", 0.0), result["condition"], result["cv"]["visual_condition"])

diag = diagnose_performance(
    irradiance=measurement["irradiance"],
    voltage=measurement["voltage"],
    current=measurement["current"],
    actual_power=measurement["power"],
    expected_power=expected_p,
    performance_ratio=pr_stats["performance_ratio"],
    power_loss=pr_stats["power_loss_w"],
    mppt_reference_voltage=measurement.get("mppt_reference_voltage", 0.0),
    power_tracking_ratio=mppt_stats.get("power_tracking_ratio", 0.0),
    temperature=measurement.get("temperature", 25.0)
)

diag = diagnose_performance(
    irradiance=measurement["irradiance"],
    voltage=measurement["voltage"],
    current=measurement["current"],
    actual_power=measurement["power"],
    expected_power=expected_p,
    performance_ratio=pr_stats["performance_ratio"],
    power_loss=pr_stats["power_loss_w"],
    mppt_reference_voltage=measurement.get("mppt_reference_voltage", 0.0),
    power_tracking_ratio=mppt_stats.get("power_tracking_ratio", 0.0),
    temperature=measurement.get("temperature", 25.0)
)

# Update history
st.session_state.history.append({
    "sample": len(st.session_state.history)+1,
    "time": measurement.get("time", len(st.session_state.history)+1),
    "power": measurement["power"],
    "expected_power": expected_p,
    "voltage": measurement["voltage"],
    "irradiance": measurement["irradiance"],
    "mppt_reference_voltage": measurement.get("mppt_reference_voltage", 0.0),
    "health_score": health["health_score"],
    "pr": pr_stats["performance_ratio"],
    "ptr": mppt_stats.get("power_tracking_ratio", 0.0)
})
st.session_state.history = st.session_state.history[-100:] # Keep 100 points for charts

# Update Event Tracker
st.session_state.event_tracker.process_telemetry(
    timestamp=measurement.get('time', st.session_state.replay_index),
    condition=result['condition'],
    confidence=result['confidence'],
    irradiance=measurement.get('irradiance', 0.0),
    actual_power=measurement.get('power', 0.0),
    expected_power=expected_p,
    health_score=health['health_score'],
    mppt_status=mppt_stats.get('stability', 'UNKNOWN'),
    visual_status=result['cv']['visual_condition'],
    recommendation=result['recommended_action'],
    anomalies=[]
)

# Prepare Alerts
evt_summary = st.session_state.event_tracker.get_summary()
all_ev = evt_summary["all_events"]
alerts = generate_alerts(all_ev)
active_alerts = [a for a in alerts if not a["recovered"]]

# --- NAVIGATION ---
nav = st.segmented_control("Navigation", ["MONITOR", "ANALYTICS", "COMPARISON", "EVENTS & ALERTS", "REPORTS"], default="MONITOR")

st.divider()

if nav == "MONITOR":
    # 1. System Overview
    st.subheader("SYSTEM OVERVIEW")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("SOLAR HEALTH", f"{health['health_score']:.0f} / 100")
    c2.metric("SYSTEM STATUS", "NORMAL" if not active_alerts else ("FAULT" if any(a["severity"]=="HIGH" for a in active_alerts) else "WARNING"))
    c3.metric("AI CONDITION", result["condition"])
    c4.metric("AI CONFIDENCE", f"{result['confidence']:.1f}%")
    c5.metric("ACTIVE ALERTS", len(active_alerts))
    c6.metric("POWER", f"{measurement['power']:.1f} W")

    with st.expander("PV PERFORMANCE DIAGNOSTICS", expanded=True):
        st.markdown(f"**Diagnostic State:** `{diag['state']}` (Severity: {diag['severity']})")
        st.write(f"**Confidence:** {diag['confidence']:.0%}")
        st.write("**Evidence:**")
        for ev in diag['evidence']:
            st.write(f"- {ev}")
        st.write(f"**Recommended Action:** {diag['recommended_action']}")

    # 2. Telemetry KPI Row
    st.subheader("TELEMETRY")
    tc1, tc2, tc3, tc4, tc5 = st.columns(5)
    tc1.metric("Irradiance", f"{measurement['irradiance']:.0f} W/m²")
    tc2.metric("Voltage", f"{measurement['voltage']:.2f} V")
    tc3.metric("Current", f"{measurement['current']:.2f} A")
    tc4.metric("Power", f"{measurement['power']:.2f} W")
    tc5.metric("MPPT Reference", f"{measurement.get('mppt_reference_voltage', 0.0):.2f} V")

    # 3. Active Alerts (prominent)
    if active_alerts:
        st.subheader("ACTIVE ALERTS")
        # Show top 3 alerts
        for al in reversed(active_alerts[-3:]):
            color = "red" if al["severity"] == "HIGH" else "orange" if al["severity"] == "MEDIUM" else "blue"
            with st.container(border=True):
                st.markdown(f"**<span style='color:{color}'>{al['severity']} | {al['title']}</span>**", unsafe_allow_html=True)
                st.write(f"**Duration:** {al['duration']:.0f}s | **Action:** {al['recommended_action']}")
    else:
        st.info("NO ACTIVE ALERTS")

    # 4. Main Power Analysis
    st.subheader("POWER ANALYSIS")
    df_hist = pd.DataFrame(st.session_state.history).set_index("time" if "time" in st.session_state.history[0] else "sample")
    st.line_chart(df_hist, y=["power", "expected_power"])

    pc1, pc2 = st.columns(2)
    pc1.metric("Performance Ratio", f"{pr_stats['performance_ratio']:.1%}")
    pc2.metric("Power Loss", f"{pr_stats['power_loss_w']:.1f} W")

    # Optional Live Hardware Panel if in LIVE mode
    if op_mode == "LIVE":
        st.subheader("LIVE TELEMETRY PANEL")
        with st.container(border=True):
            if not adapter:
                st.write("**Connection:** NOT CONFIGURED")
            elif not adapter.connected:
                st.write("**Connection:** DISCONNECTED")
            else:
                st.write("**Connection:** CONNECTED")
                st.write(f"**Device:** {measurement.get('device_id', 'Unavailable')}")
                st.write(f"**Last Update:** {adapter.last_update}")
                color = "green" if adapter.last_quality == "VALID" else "orange" if adapter.last_quality == "WARNING" else "red"
                st.markdown(f"**Data Quality:** <span style='color:{color}'>{adapter.last_quality}</span>", unsafe_allow_html=True)
                st.write(f"**Packets Received:** {adapter.packets_received}")

elif nav == "ANALYTICS":
    st.subheader("ENGINEERING VISUALIZATION & DIAGNOSTICS")

    # 1. Source visibility
    source_label = "LIVE HARDWARE" if op_mode == "LIVE" else ("SYNTHETIC DEMO" if op_mode == "DEMO" else "OPENMODELICA REPLAY")
    st.info(f"DATA SOURCE: {source_label}")

    # 2. Obtain df
    if op_mode == "REPLAY":
        try:
            daily_csv_path = ROOT / "data" / "_dashboard_replay.csv" if (st.session_state.get("replay_source_type")=="Uploaded CSV" and st.session_state.get("upload")) else ROOT / "data" / "SolarAI_MPPT_simulation_res.csv"
            from simulation.openmodelica_reader import load_result, map_features
            df_raw = load_result(daily_csv_path)
            df_mapped, _, _ = map_features(df_raw)
            if 'time' in df_raw:
                df_mapped['time'] = df_raw['time']
        except Exception as e:
            st.error(f"Failed to load replay data: {e}")
            df_mapped = pd.DataFrame()
    else:
        df_mapped = pd.DataFrame(st.session_state.history)

    df_vis = prepare_visualization_data(df_mapped)
    df_energy = prepare_cumulative_energy(df_vis)

    # --- PREDICTIVE ENGINEERING ---
    st.subheader("PREDICTIVE ENGINEERING")

    if df_mapped.empty:
        st.warning("No data available for predictive analysis.")
    else:
        pred_res = analyze_predictive_trends(df_mapped, alerts)

        c1, c2, c3 = st.columns(3)
        status_color = "green" if pred_res['prediction_status'] == "NORMAL" else "orange" if pred_res['prediction_status'] in ["WATCH", "EARLY WARNING"] else "red"
        c1.markdown(f"**Prediction Status:** <span style='color:{status_color}'>{pred_res['prediction_status']}</span>", unsafe_allow_html=True)
        c2.markdown(f"**Degradation Indicator:** {pred_res['degradation_indicator']} / 100")

        confidences = [t.get('confidence', 0) for t in pred_res.get('trends', {}).values()]
        avg_conf = sum(confidences)/len(confidences) if confidences else 0
        c3.markdown(f"**Trend Confidence:** {avg_conf:.0f}%")

        st.markdown("##### TREND SUMMARY")
        for metric, tdata in pred_res.get('trends', {}).items():
            icon = "↑" if tdata['direction'] in ["INCREASING", "IMPROVING"] else "↓" if tdata['direction'] == "DECLINING" else "→"
            st.write(f"- **{metric}:** {icon} {tdata['direction']} (Baseline: {tdata['baseline']:.3f}, Recent: {tdata['current']:.3f})")

        st.markdown("##### EARLY WARNING EVIDENCE")
        for ev in pred_res.get('evidence', []):
            st.write(f"• {ev}")

        st.markdown("##### ENGINEERING INTERPRETATION")
        for hint in pred_res.get('hints', []):
            st.info(hint)

    st.divider()

    # Visualization layout


    if df_vis.empty:
        st.warning("No data available for visualization.")
    else:
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "Solar Resource & Generation",
            "Electrical Operating Point",
            "Performance",
            "Energy",
            "Diagnostics"
        ])

        with tab1:
            st.markdown("##### Irradiance vs Power")
            if "performance_ratio" in df_vis.columns and not df_vis["performance_ratio"].isna().all():
                st.scatter_chart(df_vis, x="irradiance", y="power", color="performance_ratio")
            else:
                st.scatter_chart(df_vis, x="irradiance", y="power")

            st.markdown("##### Expected vs Actual Power")
            st.caption("MODEL-ESTIMATED EXPECTED POWER")
            if "expected_power" in df_vis.columns:
                st.line_chart(df_vis.set_index("time"), y=["power", "expected_power"])
            else:
                st.line_chart(df_vis.set_index("time"), y=["power"])

        with tab2:
            st.markdown("##### Voltage vs Current")
            st.scatter_chart(df_vis, x="voltage", y="current")

            st.markdown("##### PV Voltage vs MPPT Reference")
            st.line_chart(df_vis.set_index("time"), y=["voltage", "mppt_reference_voltage"])

        with tab3:
            st.markdown("##### Performance Ratio Over Time")
            # Filter night
            df_active = df_vis[df_vis["irradiance"] > 10.0]
            if not df_active.empty:
                st.line_chart(df_active.set_index("time"), y=["performance_ratio"])
            else:
                st.info("NO SOLAR RESOURCE (Night or Insufficient Irradiance)")

            st.markdown("##### Power Loss Over Time")
            st.line_chart(df_vis.set_index("time"), y=["power_loss"])

            st.markdown("##### Solar Health Score Over Time")
            if not df_vis["health_score"].isna().all():
                st.line_chart(df_vis.set_index("time"), y=["health_score"])
                st.caption("Scale: 0-100 (100 = Optimal)")
            else:
                st.info("Health score history unavailable for this dataset.")

        with tab4:
            st.markdown("##### Cumulative Actual vs Expected Energy")
            if not df_energy.empty:
                st.line_chart(df_energy.set_index("time"), y=["actual_energy_wh", "expected_energy_wh"])
                if df_energy['time_diff_hours'].sum() >= 23.5:
                    st.caption("FULL DAY COVERAGE")
                else:
                    st.caption(f"PARTIAL PERIOD COVERAGE: {df_energy['time_diff_hours'].sum():.1f} hours")

        with tab5:
            st.markdown("##### Temperature vs Power")
            if "temperature" in df_vis.columns and not df_vis["temperature"].isna().all():
                # Don't plot if it's perfectly constant fallback 25.0
                if df_vis["temperature"].nunique() > 1:
                    st.scatter_chart(df_vis, x="temperature", y="power")
                else:
                    st.info("Temperature data is static fallback (25°C). Visualization skipped.")
            else:
                st.info("Temperature data unavailable.")

            st.markdown("##### Fault / Alert Timeline")
            df_timeline = extract_fault_timeline(alerts)
            if not df_timeline.empty:
                st.scatter_chart(df_timeline.set_index("time"), y=["duration"], color="severity")
            else:
                st.info("No anomalies detected.")

elif nav == "EVENTS & ALERTS":
    st.subheader("ENGINEERING DIAGNOSIS")

    source_label = "LIVE HARDWARE" if op_mode == "LIVE" else ("SYNTHETIC DEMO" if op_mode == "DEMO" else "OPENMODELICA REPLAY")
    st.info(f"DATA SOURCE: {source_label}")

    if st.session_state.history:
        # Get latest telemetry
        latest = st.session_state.history[-1]
        df_hist = pd.DataFrame(st.session_state.history)

        # We need expected_power, performance_ratio, etc. from latest.
        # If they aren't directly in latest, compute them or use df_vis which we can get by calling prepare_visualization_data.
        df_vis = prepare_visualization_data(df_hist)
        latest_vis = df_vis.iloc[-1].to_dict() if not df_vis.empty else latest

        pred_res = analyze_predictive_trends(df_vis, alerts)

        rc_res = analyze_root_cause(
            irradiance=latest_vis.get("irradiance", float('nan')),
            voltage=latest_vis.get("voltage", float('nan')),
            current=latest_vis.get("current", float('nan')),
            power=latest_vis.get("power", float('nan')),
            expected_power=latest_vis.get("expected_power", float('nan')),
            performance_ratio=latest_vis.get("performance_ratio", float('nan')),
            power_loss=latest_vis.get("power_loss", float('nan')),
            mppt_reference_voltage=latest_vis.get("mppt_reference_voltage", float('nan')),
            power_tracking_ratio=latest_vis.get("power_tracking_ratio", 1.0),
            temperature=latest_vis.get("temperature", 25.0),
            ai_condition=latest.get("ai_condition", "UNKNOWN"),
            diagnostic_state=latest.get("diagnostic_state", "UNKNOWN"),
            health_score=latest_vis.get("health_score", 100.0),
            events=alerts,
            predictive_trends=pred_res,
            data_source=source_label
        )

        primary = rc_res.get("primary_cause")
        if primary:
            with st.container(border=True):
                st.markdown(f"#### CURRENT STATE: {primary['name']}")
                score = primary['score']
                conf_str = "HIGH" if score >= 80 else "MEDIUM" if score >= 60 else "LOW"
                st.write(f"**Evidence Score:** {score} / 100 | **Diagnostic Confidence:** {conf_str}")

                with st.expander("WHY SOLARAI THINKS THIS", expanded=True):
                    for ev in primary.get('evidence', []):
                        st.write(f"• {ev}")
                    st.write(f"*{primary.get('reasoning')}*")

                with st.expander("ALTERNATIVE EXPLANATIONS"):
                    for sec in rc_res.get("secondary_causes", []):
                        st.write(f"**{sec['name']}** — {sec['score']}/100 Evidence")
                    if not rc_res.get("secondary_causes"):
                        st.write("No strong secondary candidates.")

                with st.expander("EXCLUDED CAUSES"):
                    for dis in rc_res.get("dismissed_causes", []):
                        st.write(f"**{dis['name']}** — {dis.get('excluded_reason')}")

                with st.expander("RECOMMENDED NEXT ACTION", expanded=True):
                    recs = generate_recommendations(rc_res)
                    for r in recs:
                        st.write(f"**Priority: {r['priority']}**")
                        st.write(r['action'])
                        st.caption(f"Reason: {r['reason']}")
                        if r.get('requires_human_verification'):
                            st.warning("REQUIRES HUMAN VERIFICATION")
                        st.divider()
    else:
        st.info("No telemetry history available for diagnosis.")

    st.divider()
    st.subheader("DIAGNOSTIC TIMELINE")
    if alerts:
        for al in alerts:
            st.write(f"{al.get('timestamp_start', 0)}s — {al['severity']} — {al['title']}")
    else:
        st.write("No diagnostic events recorded.")

    st.divider()
    st.subheader("FAULT EVENT HISTORY & ALERTS")

    # Filters
    alert_filter = st.selectbox("Filter", ["All", "Active", "High", "Medium", "Low", "Recovered"])

    filtered_alerts = alerts
    if alert_filter == "Active":
        filtered_alerts = [a for a in alerts if not a["recovered"]]
    elif alert_filter == "High":
        filtered_alerts = [a for a in alerts if a["severity"] == "HIGH"]
    elif alert_filter == "Medium":
        filtered_alerts = [a for a in alerts if a["severity"] == "MEDIUM"]
    elif alert_filter == "Low":
        filtered_alerts = [a for a in alerts if a["severity"] == "LOW"]
    elif alert_filter == "Recovered":
        filtered_alerts = [a for a in alerts if a["recovered"]]

    for al in reversed(filtered_alerts):
        color = "red" if al["severity"] == "HIGH" else "orange" if al["severity"] == "MEDIUM" else "green" if al["recovered"] else "blue"
        with st.container(border=True):
            st.markdown(f"**<span style='color:{color}'>{al['severity']} | {al['title']}</span>**", unsafe_allow_html=True)
            col_info1, col_info2 = st.columns([3, 1])
            with col_info1:
                st.write(f"**Condition:** {al['message']}")
                st.write(f"**Recommended Action:** {al['recommended_action']}")
                with st.expander("Evidence"):
                    for ev in al['evidence']:
                        st.write(f"- {ev}")
            with col_info2:
                st.caption(f"Duration: {al['duration']:.0f}s")
                st.caption(f"State: {'RECOVERED' if al['recovered'] else 'ACTIVE'}")

elif nav == "COMPARISON":
    st.subheader("SCENARIO COMPARISON")
    with st.container(border=True):
        st.write("Compare different PV operating conditions or datasets.")
        comp_sources = SCENARIOS + ["OpenModelica CSV", "Uploaded CSV"]
        colA, colB = st.columns(2)
        with colA: scen_A = st.selectbox("Scenario A", comp_sources, index=0)
        with colB: scen_B = st.selectbox("Scenario B", comp_sources, index=1)

        if st.button("Run Comparison"):
            with st.spinner("Evaluating scenarios..."):
                def load_scen(src):
                    if src == "OpenModelica CSV":
                        from simulation.openmodelica_reader import load_result, map_features
                        df_r = load_result(ROOT/"data"/"SolarAI_MPPT_simulation_res.csv")
                        df_m, _, _ = map_features(df_r)
                        m_list = df_m.to_dict('records')
                        if 'time' in df_r:
                            for i, mr in enumerate(m_list): mr['time'] = df_r['time'].iloc[i]
                        return m_list
                    elif src == "Uploaded CSV":
                        return [] # Fallback for now if no upload configured in comparison tab
                    else:
                        from simulation.source import simulate_measurement
                        return [simulate_measurement(src, seed=42+i).to_dict() for i in range(100)]

                data_a = load_scen(scen_A)
                data_b = load_scen(scen_B)

                if data_a and data_b:
                    res_a = evaluate_scenario(scen_A, data_a)
                    res_b = evaluate_scenario(scen_B, data_b)

                    st.markdown("### Comparison Results")
                    metrics = ["Average Power", "Energy Generated", "Performance Ratio", "Power Tracking Ratio", "Health Score", "Total Faults"]

                    def get_met(res):
                        return {
                            "Average Power": f"{res['daily']['avg_active_power']:.1f} W",
                            "Energy Generated": f"{res['daily']['energy_wh']:.1f} Wh",
                            "Performance Ratio": f"{res['daily']['performance_ratio']:.1%}",
                            "Power Tracking Ratio": f"{res['daily']['mppt'].get('power_tracking_ratio',0):.1%}",
                            "Health Score": f"{res['avg_health_score']:.0f} / 100",
                            "Total Faults": str(res['events']['total_faults'])
                        }

                    ma = get_met(res_a)
                    mb = get_met(res_b)

                    df_comp = pd.DataFrame({"Metric": metrics, f"Scenario A: {scen_A}": [ma[m] for m in metrics], f"Scenario B: {scen_B}": [mb[m] for m in metrics]})
                    st.dataframe(df_comp, hide_index=True, use_container_width=True)

                    st.markdown(f"**Interpretation:** {generate_interpretation(res_a, res_b)}")

elif nav == "REPORTS":
    st.subheader("TECHNICAL REPORT GENERATOR")
    rep_source = st.selectbox("Select Data Source for Report", SCENARIOS + ["OpenModelica CSV"])

    if st.button("Generate Report"):
        with st.spinner("Analyzing dataset and generating report..."):
            try:
                if rep_source == "OpenModelica CSV":
                    from simulation.openmodelica_reader import load_result, map_features
                    df_r = load_result(ROOT/"data"/"SolarAI_MPPT_simulation_res.csv")
                    df_m, _, _ = map_features(df_r)
                    m_list = df_m.to_dict('records')
                    if 'time' in df_r:
                        for i, mr in enumerate(m_list): mr['time'] = df_r['time'].iloc[i]
                    data = m_list
                else:
                    from simulation.source import simulate_measurement
                    data = [simulate_measurement(rep_source, seed=42+i).to_dict() for i in range(100)]

                eval_res = evaluate_scenario(rep_source, data)
                report = generate_report(eval_res)
                st.session_state.current_report = report
            except Exception as e:
                st.error(f"Error generating report: {e}")

    if "current_report" in st.session_state:
        report = st.session_state.current_report
        st.markdown("### TECHNICAL REPORT PREVIEW")
        st.markdown(f"""
        **System Status:** {report['engineering_conclusion'].split('.')[0].replace('The system is primarily operating in a ', '')}
        **Health Score:** {report.get('solar_health', {}).get('average_health_score', 0):.1f} / 100
        **Power Tracking Ratio:** {report.get('mppt_analysis', {}).get('power_tracking_ratio', 0):.1%}
        **Performance Ratio:** {report.get('solar_system_summary', {}).get('performance_ratio', 0):.1%}
        **Daily Energy:** {report.get('solar_system_summary', {}).get('energy_generated_wh', 0):.1f} Wh
        **Fault Events:** {report.get('fault_event_analysis', {}).get('total_faults', 0)}
        **Active Alerts:** {report.get('alert_summary', {}).get('total_active', 0)}
        """)

        st.divider()
        dcol1, dcol2, dcol3 = st.columns(3)
        with dcol1:
            st.download_button("Download JSON", export_json(report), "solarai_report.json", "application/json")
        with dcol2:
            st.download_button("Download CSV", export_csv(report), "solarai_report.csv", "text/csv")
        with dcol3:
            st.download_button("Download Markdown", export_markdown(report), "solarai_report.md", "text/markdown")

# Auto-play loop
if st.session_state.get("op_mode") == "REPLAY" and st.session_state.get("playing", False):
    speed = st.session_state.get("replay_speed", 1.0)
    time.sleep(1.0 / speed)
    st.session_state.replay_index += 1
    st.rerun()
