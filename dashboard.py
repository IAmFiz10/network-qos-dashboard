import csv
from datetime import datetime
import os
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request
import pandas as pd
import streamlit as st

# 1. Page Configuration
st.set_page_config(
    page_title=(
        "Comparative Performance Analysis of TCP and UDP Protocols Under"
        " Diverse Network Traffic Conditions in Higher Education Network"
        " Environment"
    ),
    layout="wide",
)

# ==============================================================================
# MODERN DARK BENTO UI STYLING (INSPIRED BY REFERENCE DESIGN)
# ==============================================================================
st.markdown(
    """
    <style>
    /* Outer Ambient Gradient Frame */
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(135deg, #b8e986 0%, #8b8df2 50%, #6c63ff 100%) !important;
        padding: 1.5rem;
    }

    /* Main Obsidian Dashboard Container */
    [data-testid="stMainBlockContainer"] {
        background-color: #0d0e12 !important;
        border-radius: 28px;
        padding: 2.5rem 3rem !important;
        box-shadow: 0 25px 60px rgba(0, 0, 0, 0.55);
        max-width: 1400px;
        margin: auto;
        color: #f3f4f6;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
    }

    /* Frosted Dark Sidebar */
    [data-testid="stSidebar"] {
        background-color: #121318 !important;
        border-right: 1px solid #22242c;
    }

    /* Pill-Shaped Top Navigation Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #16181f;
        padding: 6px;
        border-radius: 999px;
        border: 1px solid #232631;
        width: fit-content;
        margin-bottom: 1.5rem;
    }

    .stTabs [data-baseweb="tab"] {
        height: 38px;
        border-radius: 999px !important;
        padding: 0 20px !important;
        color: #9ca3af !important;
        font-weight: 500;
        border: none !important;
        background-color: transparent !important;
    }

    .stTabs [aria-selected="true"] {
        background-color: #ffffff !important;
        color: #0d0e12 !important;
        font-weight: 600 !important;
    }

    /* Dark Bento Cards */
    .bento-card {
        background-color: #14161d;
        border: 1px solid #222530;
        border-radius: 20px;
        padding: 22px;
        height: 100%;
    }

    .bento-title {
        font-size: 0.95rem;
        color: #9ca3af;
        margin-bottom: 8px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    .hero-number {
        font-size: 2.8rem;
        font-weight: 700;
        color: #ffffff;
        line-height: 1.1;
        margin: 8px 0;
    }

    .badge-green {
        background-color: rgba(184, 233, 134, 0.15);
        color: #b8e986;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }

    .badge-purple {
        background-color: rgba(139, 141, 242, 0.18);
        color: #a5a6f6;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }

    /* Custom Progress / Distribution Bars */
    .bar-track {
        background-color: #1f222d;
        height: 28px;
        border-radius: 8px;
        overflow: hidden;
        display: flex;
        margin-top: 12px;
    }

    /* Status List Row */
    .status-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 0;
        border-bottom: 1px solid #1f222d;
        font-size: 0.9rem;
    }
    .status-row:last-child {
        border-bottom: none;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Detect if running locally on Windows vs Cloud
IS_LOCAL = shutil.which("tshark") is not None or os.name == "nt"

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

==============================================================================


TOP HEADER & PILL NAVIGATION


==============================================================================

head_left, head_right = st.columns([3, 1])
with head_left:
st.markdown(
"🌐 Campus Network QoS"
""
"Comparative Performance Analysis of TCP and UDP Protocols Under Diverse"
" Network Traffic Conditions",
unsafe_allow_html=True,
)
with head_right:
if os.path.exists("results.csv"):
df_top = pd.read_csv("results.csv")
locs = ["All Locations"] + sorted(
df_top["location"].astype(str).unique().tolist()
)
selected_loc_filter = st.selectbox(
"Filter View", locs, label_visibility="collapsed"
)
else:
selected_loc_filter = "All Locations"

Pill Tabs

tab_overview, tab_timeline, tab_compare, tab_ttest, tab_data, tab_live = (
st.tabs([
"Dashboard",
"Timeline",
"TCP vs UDP",
"T-Test & Summary",
"Datasets",
"Live Capture",
])
)

==============================================================================


TAB 1: DASHBOARD (BENTO GRID MATCHING REFERENCE IMAGE)


==============================================================================

with tab_overview:
if os.path.exists("results.csv"):
df_main = pd.read_csv("results.csv")
if selected_loc_filter != "All Locations":
df_main = df_main[df_main["location"] == selected_loc_filter]
cond_col = (
"detected_condition"
if "detected_condition" in df_main.columns
else "condition"
)
total_runs = len(df_main)
avg_thr = df_main["throughput_mbps"].mean() if total_runs > 0 else 0.0
avg_jit = df_main["jitter_ms"].mean() if total_runs > 0 else 0.0
avg_lat = (
df_main["latency_ms"].dropna().mean()
if "latency_ms" in df_main.columns and not df_main["latency_ms"].dropna().empty
else 0.0
)
low_cnt = (
(df_main[cond_col].astype(str).str.title() == "Low").sum()
if cond_col in df_main.columns
else 0
)
med_cnt = (
(df_main[cond_col].astype(str).str.title() == "Medium").sum()
if cond_col in df_main.columns
else 0
)
high_cnt = (
(df_main[cond_col].astype(str).str.title() == "High").sum()
if cond_col in df_main.columns
else 0
)
low_pct = round((low_cnt / total_runs) * 100) if total_runs > 0 else 0
med_pct = round((med_cnt / total_runs) * 100) if total_runs > 0 else 0
high_pct = round((high_cnt / total_runs) * 100) if total_runs > 0 else 0
# --- HERO SECTION (SPLIT LEFT SUMMARY + RIGHT DISTRIBUTION BARS) ---
hero_left, hero_right = st.columns([1.1, 1.4])
with hero_left:
st.markdown(
f"""

Average Campus Throughput
{avg_thr:.2f} Mbps
{total_runs} Runs


Avg Jitter: {avg_jit:.2f} ms  • 
Avg Latency: {avg_lat:.2f} ms


""",
unsafe_allow_html=True,
)
with hero_right:
st.markdown(
f"""


Traffic Congestion Distribution
Auto-Detected


● Low: {low_cnt} ({low_pct}%)
● Medium: {med_cnt} ({med_pct}%)
● High: {high_cnt} ({high_pct}%)







Optimal (≥ 8.5 Mbps)
Moderate (5.0 - 8.5 Mbps)
Congested (< 5.0 Mbps)


""",
unsafe_allow_html=True,
)
st.markdown("", unsafe_allow_html=True)
# --- BOTTOM 3-COLUMN BENTO GRID ---
b1, b2, b3 = st.columns([1.15, 1.0, 1.05])
# Column 1: Analytics Trend Chart (TCP vs UDP Line)
with b1:
st.markdown(
"📈 Throughput"
" Trend (TCP vs UDP)Mbps",
unsafe_allow_html=True,
)
if "protocol" in df_main.columns and len(df_main) > 0:
pivot_df = (
df_main.reset_index()
.pivot_table(
index="index",
columns="protocol",
values="throughput_mbps",
aggfunc="mean",
)
.ffill()
)
st.line_chart(
pivot_df, color=["#b8e986", "#8b8df2"][: len(pivot_df.columns)], height=220
)
st.markdown("", unsafe_allow_html=True)
# Column 2: Activity by Location / Condition Matrix
with b2:
st.markdown(
"🌐 Activity"
" by LocationMean Mbps",
unsafe_allow_html=True,
)
if "location" in df_main.columns and len(df_main) > 0:
loc_summary = (
df_main.groupby("location")["throughput_mbps"]
.mean()
.sort_values(ascending=False)
)
st.bar_chart(loc_summary, color="#8b8df2", height=220)
st.markdown("", unsafe_allow_html=True)
# Column 3: Recent Test Runs Feed (Matching Right Transaction List)
with b3:
st.markdown(
"🕒 Recent"
" Network CapturesLatest 5",
unsafe_allow_html=True,
)
recent_df = df_main.tail(5).iloc[::-1]
rows_html = ""
for _, r in recent_df.iterrows():
loc_name = r.get("location", "Campus")
proto_name = r.get("protocol", "TCP")
thr_val = r.get("throughput_mbps", 0.0)
cond_val = str(r.get(cond_col, "Low")).title()
badge_cls = "badge-green" if cond_val == "Low" else "badge-purple"
rows_html += f"""


{loc_name}
{r.get('time', '')}

{proto_name} • {cond_val}
{thr_val:.2f} Mbps

"""
st.markdown(rows_html + "", unsafe_allow_html=True)
else:
st.warning("⚠️ results.csv not found. Upload it in the sidebar to populate the dashboard.")

==============================================================================


TAB 2: CONGESTION TIMELINE


==============================================================================

with tab_timeline:
st.subheader("Campus Network Congestion Timeline")
timeline_path = os.path.join("charts", "timeline_congestion_profile.png")
if os.path.exists(timeline_path):
st.image(timeline_path, use_container_width=True)
else:
st.info("Click '🔄 Generate All Charts & T-Tests' in the sidebar to render.")

==============================================================================


TAB 3: TCP VS UDP BAR CHARTS


==============================================================================

with tab_compare:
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
st.markdown(f"{title}")
st.image(img_path, use_container_width=True)
if not found:
st.info("No comparison bar charts generated yet.")

==============================================================================


TAB 4: T-TEST & SUMMARY TABLES


==============================================================================

with tab_ttest:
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

==============================================================================


TAB 5: DATASETS


==============================================================================

with tab_data:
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
st.download_button(
label=f"⬇️ Download {file_name}",
data=df_view.to_csv(index=False).encode("utf-8"),
file_name=file_name,
mime="text/csv",
)

==============================================================================


TAB 6: LIVE NETWORK CAPTURE (TEMPORARY SESSION ONLY + RESET)


==============================================================================

with tab_live:
st.subheader("📡 Live Network Capture (Temporary Session Only)")
st.markdown(
"Real-time test for Throughput, Latency, Jitter & Packet Loss. "
"Session data is temporary and does not modify results.csv or your main charts."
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
with st.spinner("Measuring Latency, Jitter, Packet Loss & Throughput (~10s)..."):
try:
rtts = []
lost = 0
total_probes = 10
probe_url = "google.com"
for _ in range(total_probes):
t0 = time.perf_counter()
try:
req = urllib.request.urlopen(probe_url, timeout=2.0)
req.read()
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
dl_start = time.perf_counter()
dl_req = urllib.request.urlopen(
"cloudflare.com", timeout=10.0
)
dl_data = dl_req.read()
dl_dur = time.perf_counter() - dl_start
thr_mbps = (
round((len(dl_data) * 8) / (dl_dur * 1e6), 2) if dl_dur > 0 else 0.0
)
if thr_mbps < 5.0 or loss_pct > 5.0:
status_label = "High"
elif thr_mbps < 8.5 or loss_pct > 1.0:
status_label = "Medium"
else:
status_label = "Low"
st.session_state["live_capture_logs"].append({
"Capture #": len(st.session_state["live_capture_logs"]) + 1,
"Time": datetime.now().strftime("%H:%M:%S"),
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
m1, m2, m3, m4 = st.columns(4)
m1.metric("Throughput (Mbps)", f"{latest['Throughput (Mbps)']} Mbps")
m2.metric("Latency (ms)", f"{latest['Latency (ms)']} ms")
m3.metric("Jitter (ms)", f"{latest['Jitter (ms)']} ms")
m4.metric("Packet Loss (%)", f"{latest['Packet Loss (%)']} %")
df_live = pd.DataFrame(st.session_state["live_capture_logs"])
if len(df_live) > 1:
c_left, c_right = st.columns(2)
with c_left:
st.caption("Throughput (Mbps)")
st.line_chart(
df_live.set_index("Capture #")["Throughput (Mbps)"], color="#b8e986"
)
with c_right:
st.caption("Latency & Jitter (ms)")
st.line_chart(
df_live.set_index("Capture #")[["Latency (ms)", "Jitter (ms)"]],
color=["#8b8df2", "#f87171"],
)
st.dataframe(df_live, use_container_width=True)
else:
st.info("Click '▶️ Start Live Capture' above to test your current network.")
