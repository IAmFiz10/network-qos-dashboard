import base64
import csv
from datetime import datetime, timedelta, timezone
import os
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request
import pandas as pd
import streamlit as st

# Timezone: Streamlit Cloud servers run in UTC, so always use Malaysia time
try:
    from zoneinfo import ZoneInfo

    LOCAL_TZ = ZoneInfo("Asia/Kuala_Lumpur")
except Exception:  # zoneinfo/tzdata unavailable (e.g. Windows without tzdata)
    LOCAL_TZ = timezone(timedelta(hours=8))

# 1. Page Configuration & Official FYP Title
st.set_page_config(
    page_title=(
        "Comparative Performance Analysis of TCP and UDP Protocols Under"
        " Diverse Network Traffic Conditions in Higher Education Network"
        " Environment"
    ),
    layout="wide",
)

# ==============================================================================
# CUSTOM BACKGROUND STYLING (AUTO-DETECTS VIDEO, GIF, IMAGE, OR CYBER GRADIENT)
# ==============================================================================
BG_CANDIDATES = [
    "bg_gif.mp4",
    "bg_gif.gif",
    "bg_gif.webm",
    "bg_gif.jpg",
    "bg_gif.png",
    "bg.mp4",
    "bg.gif",
]

# Glassmorphism & transparent layer CSS shared across all modes.
# Kept on single lines with no indentation/blank lines so the Markdown parser
# never mistakes the injected HTML for a code block.
BASE_CSS = (
    '[data-testid="stHeader"] { background: rgba(0, 0, 0, 0) !important; }'
    '[data-testid="stSidebar"] { background: rgba(11, 19, 43, 0.85) !important;'
    " backdrop-filter: blur(8px);"
    " border-right: 1px solid rgba(255, 255, 255, 0.12); }"
    '[data-testid="stMetric"] { background: rgba(15, 23, 42, 0.75);'
    " backdrop-filter: blur(6px);"
    " border: 1px solid rgba(255, 255, 255, 0.15);"
    " padding: 15px 20px; border-radius: 12px;"
    " box-shadow: 0 4px 15px rgba(0, 0, 0, 0.35); }"
)

MIME_TYPES = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".gif": "image/gif",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


@st.cache_data(show_spinner=False)
def _encode_file(path):
    """Read and base64-encode the background file once (cached across reruns)."""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def find_background():
    """Return (path, is_static). Looks in ./static first, then the app folder."""
    for folder in ("static", "."):
        for name in BG_CANDIDATES:
            path = os.path.join(folder, name)
            if os.path.exists(path):
                return path, folder == "static"
    return None, False


def set_custom_background():
    path, is_static = find_background()

    # No background file found -> cyber gradient
    if not path:
        st.markdown(
            "<style>"
            '[data-testid="stApp"], [data-testid="stAppViewContainer"], .stApp {'
            " background:"
            " radial-gradient(circle at 15% 20%, rgba(0, 229, 255, 0.18), transparent 40%),"
            " radial-gradient(circle at 85% 25%, rgba(124, 77, 255, 0.18), transparent 45%),"
            " radial-gradient(circle at 50% 95%, rgba(0, 255, 170, 0.10), transparent 45%),"
            " linear-gradient(rgba(0, 229, 255, 0.07) 1px, transparent 1px),"
            " linear-gradient(90deg, rgba(0, 229, 255, 0.07) 1px, transparent 1px),"
            " linear-gradient(135deg, #050a18 0%, #0b132b 50%, #0a1022 100%)"
            " !important;"
            " background-size: auto, auto, auto, 44px 44px, 44px 44px, auto !important;"
            " background-attachment: fixed !important; }"
            + BASE_CSS
            + "</style>",
            unsafe_allow_html=True,
        )
        return

    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    mime = MIME_TYPES.get(ext, "application/octet-stream")

    # Preferred: Streamlit static file serving (no base64, fast and reliable).
    # Fallback: embed as base64 (only sensible for small files).
    if is_static:
        src = f"app/static/{name}"
    else:
        if os.path.getsize(path) > 8 * 1024 * 1024:
            st.warning(
                f"Background '{name}' is larger than 8 MB. Move it into a "
                "'static/' folder and enable static serving (see "
                ".streamlit/config.toml) so it can load."
            )
            return
        src = f"data:{mime};base64,{_encode_file(path)}"

    transparent = (
        '[data-testid="stApp"], [data-testid="stAppViewContainer"],'
        ' [data-testid="stMain"], .stApp, .main {'
        " background: transparent !important; }"
    )

    if ext in (".mp4", ".webm"):
        html = (
            "<style>"
            + transparent
            + BASE_CSS
            + "#bg-video { position: fixed; top: 0; left: 0; width: 100vw;"
            " height: 100vh; object-fit: cover; z-index: -2; }"
            "#bg-overlay { position: fixed; top: 0; left: 0; width: 100vw;"
            " height: 100vh; background: rgba(8, 13, 28, 0.55); z-index: -1;"
            " pointer-events: none; }"
            "</style>"
            f'<video autoplay loop muted playsinline id="bg-video" src="{src}"></video>'
            '<div id="bg-overlay"></div>'
        )
    else:
        html = (
            "<style>"
            '[data-testid="stApp"], [data-testid="stAppViewContainer"], .stApp {'
            " background-image: linear-gradient(rgba(8, 13, 28, 0.55),"
            " rgba(8, 13, 28, 0.65)),"
            f' url("{src}") !important;'
            " background-size: cover !important;"
            " background-position: center !important;"
            " background-attachment: fixed !important; }"
            + BASE_CSS
            + "</style>"
        )
    st.markdown(html, unsafe_allow_html=True)


set_custom_background()

st.title(
    "🌐 Comparative Performance Analysis of TCP and UDP Protocols Under Diverse"
    " Network Traffic Conditions in Higher Education Network Environment"
)
st.markdown(
    "End-to-end pipeline: **PCAP Packet Extraction (`pcap_metrics.py`)** ➔"
    " **Statistical Modeling (`stats_plots.py`)** ➔ **Web Visualization**"
)

# Detect if running locally on Windows (where Wireshark/tshark is installed) vs Cloud
IS_LOCAL = shutil.which("tshark") is not None or os.name == "nt"

# Endpoints used by the Live Network Capture tab (full URLs with scheme are required)
LATENCY_PROBE_URL = "https://www.google.com/generate_204"
DOWNLOAD_TEST_URL = "https://speed.cloudflare.com/__down?bytes=10000000"
HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (FYP-Network-Dashboard)"}


def http_get(url, timeout):
    """Fetch a URL with a browser-like User-Agent and return the body bytes."""
    req = urllib.request.Request(url, headers=HTTP_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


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

# --- SECTION A: LIVE REAL-TIME WI-FI TEST (Visible on Local Laptop Only) ---
if IS_LOCAL:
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
        with st.spinner("Testing current campus Wi-Fi (~15 seconds)..."):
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

                now = datetime.now(LOCAL_TZ)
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
                    "note": "Real-time campus Wi-Fi test",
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

    # --- SECTION B: PROCESS NEW PCAP CAPTURE (Visible on Local Laptop Only) ---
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
    run_num = st.sidebar.number_input(
        "Run Number", min_value=1, max_value=20, value=1
    )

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

# --- SECTION C: UPLOAD CSV & UPDATE CHARTS (Visible Both Locally & Online) ---
st.sidebar.header("📊 Update Statistical Graphs")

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

# 5. Main Dashboard Tabs (All 4 Original Tabs + Tab 5 Live Network Capture)
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Congestion Timeline",
    "📊 TCP vs UDP Comparisons",
    "🧪 Statistical T-Test & Summary",
    "📋 Master & Split Datasets",
    "📡 Live Network Capture",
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
                st.image(img_path, use_container_width=True)
    if not found:
        st.info("No comparison bar charts generated yet.")

# --- TAB 3: T-TEST & SUMMARY TABLES ---
with tab3:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📑 Descriptive Summary (Mean, Std, 95% CI)")
        if os.path.exists("summary.csv"):
            st.dataframe(pd.read_csv("summary.csv"), use_container_width=True)
        else:
            st.warning("'summary.csv' not generated yet.")
    with col2:
        st.subheader("🔬 Welch's T-Test Results (TCP vs UDP)")
        if os.path.exists("ttest.csv"):
            st.dataframe(pd.read_csv("ttest.csv"), use_container_width=True)
        else:
            st.warning("'ttest.csv' not generated yet.")

# --- TAB 4: RAW & AUTO-SPLIT DATASETS ---
with tab4:
    st.subheader("📋 Dataset Explorer")
    dataset_choice = st.selectbox(
        "Choose dataset view:",
        [
            "Master Dataset (results.csv)",
            "Low Congestion (Auto-Filtered)",
            "Medium Congestion (Auto-Filtered)",
            "High Congestion (Auto-Filtered)",
        ],
    )
    if os.path.exists("results.csv"):
        df_view = pd.read_csv("results.csv")
        cond_col = (
            "detected_condition"
            if "detected_condition" in df_view.columns
            else "condition"
        )
        if "Low" in dataset_choice and cond_col in df_view.columns:
            df_view = df_view[df_view[cond_col].astype(str).str.title() == "Low"]
            file_name = "results_Low.csv"
        elif "Medium" in dataset_choice and cond_col in df_view.columns:
            df_view = df_view[df_view[cond_col].astype(str).str.title() == "Medium"]
            file_name = "results_Medium.csv"
        elif "High" in dataset_choice and cond_col in df_view.columns:
            df_view = df_view[df_view[cond_col].astype(str).str.title() == "High"]
            file_name = "results_High.csv"
        else:
            file_name = "results.csv"
        st.dataframe(df_view, use_container_width=True)
        csv_bytes = df_view.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"⬇️ Download {file_name}",
            data=csv_bytes,
            file_name=file_name,
            mime="text/csv",
        )
    else:
        st.info("'results.csv' not found yet.")

# --- TAB 5: LIVE NETWORK CAPTURE (TEMPORARY SESSION ONLY + RESET) ---
with tab5:
    st.subheader("📡 Live Network Capture (Temporary Session Only)")
    st.markdown(
        "Real-time test for Throughput, Latency, Jitter & Packet Loss. "
        "Session data here is temporary and does not modify results.csv or your main study charts."
    )

    if "live_capture_logs" not in st.session_state:
        st.session_state["live_capture_logs"] = []

    btn_col1, btn_col2, _ = st.columns([1.5, 1.5, 4])
    with btn_col1:
        start_live = st.button(
            "▶️ Start Live Capture", type="primary", use_container_width=True
        )
    with btn_col2:
        reset_live = st.button("🗑️ Reset Live Capture", use_container_width=True)

    if reset_live:
        st.session_state["live_capture_logs"] = []
        st.success("✅ Live Capture session data has been reset.")
        st.rerun()

    if start_live:
        with st.spinner(
            "Measuring Latency, Jitter, Packet Loss & Throughput (~10 seconds)..."
        ):
            try:
                rtts = []
                lost = 0
                total_probes = 10

                # Latency / jitter / packet-loss probes
                for _ in range(total_probes):
                    t0 = time.perf_counter()
                    try:
                        http_get(LATENCY_PROBE_URL, timeout=2.0)
                        t1 = time.perf_counter()
                        rtts.append((t1 - t0) * 1000.0)
                    except Exception:
                        lost += 1
                    time.sleep(0.1)

                loss_pct = round((lost / total_probes) * 100.0, 2)
                lat_ms = round(statistics.mean(rtts), 2) if rtts else 0.0
                if len(rtts) > 1:
                    diffs = [abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))]
                    jit_ms = round(statistics.mean(diffs), 2)
                else:
                    jit_ms = 0.0

                # Throughput test (download ~10 MB)
                dl_start = time.perf_counter()
                dl_data = http_get(DOWNLOAD_TEST_URL, timeout=15.0)
                dl_dur = time.perf_counter() - dl_start
                thr_mbps = (
                    round((len(dl_data) * 8) / (dl_dur * 1e6), 2)
                    if dl_dur > 0
                    else 0.0
                )

                if thr_mbps < 5.0 or loss_pct > 5.0:
                    status_label = "High"
                elif thr_mbps < 8.5 or loss_pct > 1.0:
                    status_label = "Medium"
                else:
                    status_label = "Low"

                st.session_state["live_capture_logs"].append({
                    "Capture #": len(st.session_state["live_capture_logs"]) + 1,
                    "Time": datetime.now(LOCAL_TZ).strftime("%H:%M:%S"),
                    "Throughput (Mbps)": thr_mbps,
                    "Latency (ms)": lat_ms,
                    "Jitter (ms)": jit_ms,
                    "Packet Loss (%)": loss_pct,
                    "Congestion Status": status_label,
                })
                st.rerun()
            except Exception as e:
                st.error(f"❌ Network test error: {e}")

    if len(st.session_state["live_capture_logs"]) > 0:
        latest = st.session_state["live_capture_logs"][-1]
        st.divider()
        st.markdown(
            f"**Latest Reading (Capture #{latest['Capture #']} — "
            f"Status: {latest['Congestion Status']})**"
        )
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Throughput (Mbps)", f"{latest['Throughput (Mbps)']} Mbps")
        m2.metric("Latency (ms)", f"{latest['Latency (ms)']} ms")
        m3.metric("Jitter (ms)", f"{latest['Jitter (ms)']} ms")
        m4.metric("Packet Loss (%)", f"{latest['Packet Loss (%)']} %")

        df_live = pd.DataFrame(st.session_state["live_capture_logs"])
        if len(df_live) > 1:
            st.subheader("📈 Session Live Capture Trend")
            c_left, c_right = st.columns(2)
            with c_left:
                st.caption("Throughput (Mbps)")
                st.line_chart(df_live.set_index("Capture #")["Throughput (Mbps)"])
            with c_right:
                st.caption("Latency & Jitter (ms)")
                st.line_chart(
                    df_live.set_index("Capture #")[["Latency (ms)", "Jitter (ms)"]]
                )

        st.subheader("📋 Session Live Capture Log (Temporary)")
        st.dataframe(df_live, use_container_width=True)
    else:
        st.info(
            "Click '▶️ Start Live Capture' above to test your current network."
        )
