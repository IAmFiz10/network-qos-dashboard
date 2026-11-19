import csv
from datetime import datetime
import os
import subprocess
import sys
import pandas as pd
import streamlit as st

# 1. Page Configuration & Official FYP Title
st.set_page_config(
    page_title=(
        "Comparative Performance Analysis of TCP and UDP Protocols Under"
        " Diverse Network Traffic Conditions in Higher Education Network"
        " Environment"
    ),
    layout="wide",
)
st.title(
    "🌐 Comparative Performance Analysis of TCP and UDP Protocols Under Diverse"
    " Network Traffic Conditions in Higher Education Network Environment"
)
st.markdown(
    "End-to-end pipeline: **PCAP Packet Extraction (`pcap_metrics.py`)** ➔"
    " **Statistical Modeling (`stats_plots.py`)** ➔ **Web Visualization**"
)

# Auto-generate charts on first load if results.csv exists and charts folder is empty
if (
    os.path.exists("results.csv")
    and os.path.exists("stats_plots.py")
    and not os.path.exists(os.path.join("charts", "throughput_mbps.png"))
):
    subprocess.run(
        [sys.executable, "stats_plots.py", "results.csv"],
        capture_output=True,
        text=True,
    )

# ==============================================================================
# SIDEBAR CONTROLS (SEMUA BAHAGIAN DIKEKALKAN)
# ==============================================================================

# --- SECTION 1: LIVE REAL-TIME WI-FI TEST ---
st.sidebar.header("📡 1. Live Campus Wi-Fi Test")
live_loc = st.sidebar.selectbox(
    "Current Campus Location:",
    ["FSKM", "Collage", "Library", "Cafeteria"],
    key="live_loc",
)
live_proto = st.sidebar.selectbox(
    "Log As Protocol:", ["TCP", "UDP"], key="live_proto"
)

if st.sidebar.button("📶 Test Current Wi-Fi Now", type="primary"):
    with st.spinner("Testing current Wi-Fi connection (~15 seconds)..."):
        try:
            import speedtest

            st_net = speedtest.Speedtest(secure=True)
            st_net.get_best_server()
            dl_mbps = round(st_net.download() / 1e6, 3)
            ping_ms = round(st_net.results.ping, 3)

            if dl_mbps < 5.0:
                cond = "High"
            elif dl_mbps < 8.5:
                cond = "Medium"
            else:
                cond = "Low"

            now = datetime.now()
            new_row = {
                "date": now.strftime("%Y-%m-%d"),
                "time": now.strftime("%H:%M"),
                "location": live_loc,
                "scheduled_condition": "Live_Test",
                "detected_condition": cond,
                "protocol": live_proto,
                "run": "Live",
                "throughput_mbps": dl_mbps,
                "latency_ms": ping_ms,
                "jitter_ms": 0.0,
                "packet_loss_pct": 0.0,
                "retransmissions": 0,
                "packets": 0,
                "duration_s": 15.0,
                "file": "Live_WiFi_Test",
                "note": "Real-time Wi-Fi test",
            }

            file_exists = os.path.exists("results.csv")
            with open("results.csv", "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(new_row.keys()))
                if not file_exists:
                    writer.writeheader()
                writer.writerow(new_row)

            if os.path.exists("stats_plots.py"):
                subprocess.run(
                    [sys.executable, "stats_plots.py", "results.csv"],
                    capture_output=True,
                    text=True,
                )

            st.sidebar.success(
                f"✅ Speed: {dl_mbps} Mbps | Ping: {ping_ms} ms | Congestion: {cond}"
            )
            st.rerun()

        except Exception as e:
            st.sidebar.error(f"❌ Wi-Fi test error: {e}")

st.sidebar.divider()

# --- SECTION 2: PROCESS NEW PCAP FILE ---
st.sidebar.header("📥 2. Process New PCAP Capture")

uploaded_pcap = st.sidebar.file_uploader(
    "Upload .pcap / .pcapng file", type=["pcap", "pcapng"]
)
protocol = st.sidebar.selectbox("Protocol", ["tcp", "udp"])
location = st.sidebar.selectbox(
    "Campus Location", ["FSKM", "Collage", "Library", "Cafeteria"]
)
scheduled = st.sidebar.selectbox(
    "Scheduled Condition", ["Low", "Medium", "High", "Unknown"]
)
run_num = st.sidebar.number_input("Run Number", min_value=1, max_value=20, value=1)

with st.sidebar.expander("Optional: Manual iPerf3 Screen Overrides"):
    use_manual = st.checkbox("Override with manual iPerf3 values")
    manual_jitter = st.number_input("Jitter (ms)", min_value=0.0, value=0.0)
    manual_loss = st.number_input(
        "Packet Loss (%)", min_value=0.0, max_value=100.0, value=0.0
    )
    manual_latency = st.number_input("Latency (ms)", min_value=0.0, value=0.0)
    note = st.text_input("Note (optional)", "")

if st.sidebar.button("⚡ Extract Metrics & Append to CSV"):
    if uploaded_pcap is None:
        st.sidebar.error("⚠️ Please upload a .pcap file first!")
    elif not os.path.exists("pcap_metrics.py"):
        st.sidebar.error("❌ 'pcap_metrics.py' not found in folder!")
    else:
        pcap_filename = uploaded_pcap.name
        with open(pcap_filename, "wb") as f:
            f.write(uploaded_pcap.getbuffer())

        cmd = [
            sys.executable,
            "pcap_metrics.py",
            pcap_filename,
            "--protocol",
            protocol,
            "--location",
            location,
            "--scheduled",
            scheduled,
            "--run",
            str(run_num),
            "--out",
            "results.csv",
        ]
        if note:
            cmd += ["--note", note]
        if use_manual:
            cmd += [
                "--jitter",
                str(manual_jitter),
                "--loss",
                str(manual_loss),
                "--latency-ms",
                str(manual_latency),
            ]

        with st.spinner("Running tshark & extracting packet metrics..."):
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0:
                st.sidebar.success("✅ Metrics extracted & saved to results.csv!")
                with st.sidebar.expander("View Extraction Log"):
                    st.text(res.stdout)
            else:
                st.sidebar.error(f"❌ Error:\n{res.stderr}")

st.sidebar.divider()

# --- SECTION 3: UPLOAD CSV & UPDATE CHARTS ---
st.sidebar.header("📊 3. Update Statistical Graphs")

uploaded_csv = st.sidebar.file_uploader(
    "Upload updated results.csv (Optional)", type=["csv"]
)
if uploaded_csv is not None:
    with open("results.csv", "wb") as f:
        f.write(uploaded_csv.getbuffer())
    st.sidebar.success("✅ 'results.csv' updated!")

if st.sidebar.button("🔄 Generate All Charts & T-Tests"):
    if not os.path.exists("results.csv"):
        st.sidebar.error("⚠️ 'results.csv' not found! Extract or upload a CSV first.")
    elif not os.path.exists("stats_plots.py"):
        st.sidebar.error("❌ 'stats_plots.py' not found in folder!")
    else:
        with st.spinner("Running statistical analysis (stats_plots.py)..."):
            res_plot = subprocess.run(
                [sys.executable, "stats_plots.py", "results.csv"],
                capture_output=True,
                text=True,
            )
            if res_plot.returncode == 0:
                st.sidebar.success("✅ All charts & T-Tests updated!")
                st.rerun()
            else:
                st.sidebar.error(f"❌ Plot Error:\n{res_plot.stderr}")

# ==============================================================================
# MAIN DASHBOARD DISPLAY
# ==============================================================================

# 4. Top Summary KPI Cards (Live from results.csv)
if os.path.exists("results.csv"):
    df_main = pd.read_csv("results.csv")
    st.subheader("📌 Live Campus Network Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Test Runs", len(df_main))
    c2.metric(
        "Avg Throughput (Mbps)", f"{df_main['throughput_mbps'].mean():.2f}"
    )
    c3.metric("Avg Jitter (ms)", f"{df_main['jitter_ms'].mean():.2f}")

    cond_col = (
        "detected_condition"
        if "detected_condition" in df_main.columns
        else "condition"
    )
    high_count = (
        (df_main[cond_col].astype(str).str.title() == "High").sum()
        if cond_col in df_main.columns
        else 0
    )
    c4.metric("High Congestion Events", int(high_count))
    st.divider()
else:
    st.warning("⚠️ Fail `results.csv` tidak dijumpai. Sila muat naik `results.csv` di sebelah kiri atau pastikan fail tersebut ada di dalam GitHub.")

# 5. Main Dashboard Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Congestion Timeline",
    "📊 TCP vs UDP Comparisons",
    "🧪 Statistical T-Test & Summary",
    "📋 Master & Split Datasets",
])

# --- TAB 1: CONGESTION TIMELINE ---
with tab1:
    st.subheader("Campus Network Congestion Timeline")
    timeline_path = os.path.join("charts", "timeline_congestion_profile.png")
    if os.path.exists(timeline_path):
        st.image(timeline_path, use_container_width=True)
    else:
        st.info(
            "No timeline chart yet. Click **'Generate All Charts & T-Tests'** on"
            " the left sidebar."
        )

# --- TAB 2: TCP VS UDP BAR CHARTS ---
with tab2:
    st.subheader("TCP vs UDP Performance Across Auto-Detected Congestion Levels")
    metric_charts = {
        "Throughput (Mbps)": "throughput_mbps.png",
        "Latency (ms)": "latency_ms.png",
        "Jitter (ms)": "jitter_ms.png",
        "Packet Loss (%)": "packet_loss_pct.png",
        "Retransmissions (Count)": "retransmissions.png",
    }

    cols = st.columns(2)
    found = False
    for idx, (title, filename) in enumerate(metric_charts.items()):
        img_path = os.path.join("charts", filename)
        if os.path.exists(img_path):
            found = True
            with cols[idx % 2]:
                st.markdown(f"**{title}**")
