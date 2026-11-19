import os
import subprocess
import sys
import statistics
import time
import urllib.request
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
# SIDEBAR CONTROLS
# ==============================================================================

# --- SECTION 1: LIVE NETWORK CHECK ONLY (TIDAK DISIMPAN KE CSV / GRAF) ---
st.sidebar.header("📡 1. Live Wi-Fi Check (View Only)")
st.sidebar.caption("Ujian pantas rangkaian semasa (tidak disimpan ke dalam dataset/graf).")

if st.sidebar.button("📶 Check Live Network Now", type="primary"):
    with st.spinner("Mengukur Latency, Jitter, Packet Loss & Throughput (~10 saat)..."):
        try:
            # A. Ukur Latency, Jitter & Packet Loss melalui 10 ujian sambungan TCP/HTTP pantas
            rtts = []
            lost = 0
            total_probes = 10
            test_url = "https://google.com"

            for _ in range(total_probes):
                t0 = time.perf_counter()
                try:
                    req = urllib.request.urlopen(test_url, timeout=2.0)
                    req.read()
                    t1 = time.perf_counter()
                    rtts.append((t1 - t0) * 1000.0)
                except Exception:
                    lost += 1
                time.sleep(0.1)

            packet_loss_pct = round((lost / total_probes) * 100.0, 2)
            latency_ms = round(statistics.mean(rtts), 2) if rtts else 0.0
            if len(rtts) > 1:
                diffs = [abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))]
                jitter_ms = round(statistics.mean(diffs), 2)
            else:
                jitter_ms = 0.0

            # B. Ukur Throughput (Mbps) melalui muat turun sampel 5MB
            dl_start = time.perf_counter()
            dl_req = urllib.request.urlopen("https://cloudflare.com", timeout=10.0)
            dl_data = dl_req.read()
            dl_duration = time.perf_counter() - dl_start
            throughput_mbps = round((len(dl_data) * 8) / (dl_duration * 1e6), 2) if dl_duration > 0 else 0.0

            # C. Klasifikasi Status Kesesakan (Sama seperti pcap_metrics.py)
            if throughput_mbps < 5.0 or packet_loss_pct > 5.0:
                cond_status = "🔴 High Congestion"
            elif throughput_mbps < 8.5 or packet_loss_pct > 1.0:
                cond_status = "🟠 Medium Congestion"
            else:
                cond_status = "🟢 Low Congestion"

            # Simpan keputusan sementara dalam session_state (hilang bila refresh, tidak usik CSV)
            st.session_state["live_check_result"] = {
                "throughput": throughput_mbps,
                "latency": latency_ms,
                "jitter": jitter_ms,
                "loss": packet_loss_pct,
                "status": cond_status,
            }
            st.sidebar.success("✅ Ujian selesai!")
        except Exception as e:
            st.sidebar.error(f"❌ Gagal menguji rangkaian: {e}")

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

# Paparan Keputusan Live Check (Hanya muncul apabila butang ditekan, tidak simpan ke CSV)
if "live_check_result" in st.session_state:
    res = st.session_state["live_check_result"]
    st.info(f"📡 **Live Wi-Fi Diagnostic Result (View Only — Not Saved):** {res['status']}")
    lc1, lc2, lc3, lc4 = st.columns(4)
    lc1.metric("Live Throughput", f"{res['throughput']} Mbps")
    lc2.metric("Live Latency", f"{res['latency']} ms")
    lc3.metric("Live Jitter", f"{res['jitter']} ms")
    lc4.metric("Live Packet Loss", f"{res['loss']} %")
    st.divider()

# 4. Top Summary KPI Cards (Live from results.csv)
if os.path.exists("results.csv"):
    df_main = pd.read_csv("results.csv")
    st.subheader("📌 Saved Dataset Overview (`results.csv`)")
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
