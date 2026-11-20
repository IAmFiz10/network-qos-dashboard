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

TITLE = (
    "Comparative Performance Analysis of TCP and UDP Protocols Under Diverse"
    " Network Traffic Conditions in Higher Education Network Environment"
)
st.set_page_config(page_title=TITLE, page_icon="🌐", layout="wide")

# ==============================================================================
# ADMINATOR-STYLE DARK THEME
# ==============================================================================
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
:root{
  --bg:#0a0f1f; --panel:#0f172a; --card:rgba(255,255,255,.035);
  --line:rgba(255,255,255,.09); --text:#e8ecf5; --muted:#8793ab;
  --blue:#4f9cff; --green:#34d399; --red:#f87171; --purple:#a78bfa;
  --amber:#fbbf24; --cyan:#38bdf8;
}
html, body, [class*="css"], .stApp { font-family:'Inter',sans-serif !important; }
[data-testid="stAppViewContainer"], .stApp { background:var(--bg) !important; color:var(--text); }
[data-testid="stHeader"] { background:rgba(0,0,0,0) !important; }
.block-container { padding-top:1.4rem; max-width:1400px; }

/* Sidebar */
[data-testid="stSidebar"] { background:var(--panel) !important; border-right:1px solid var(--line); }
[data-testid="stSidebar"] .block-container, [data-testid="stSidebarUserContent"] { padding-top:1rem; }
.brand { display:flex; gap:12px; align-items:center; padding:4px 0 16px; border-bottom:1px solid var(--line); margin-bottom:8px; }
.brand .logo { width:32px; height:32px; border-radius:9px; background:var(--blue); color:#fff; font-weight:800; display:flex; align-items:center; justify-content:center; box-shadow:0 4px 14px rgba(79,156,255,.4); }
.brand b { font-size:15px; display:block; line-height:1.1; }
.brand span { font:400 10px 'JetBrains Mono',monospace; color:var(--muted); }
.sec { font:500 10px 'JetBrains Mono',monospace; letter-spacing:.2em; text-transform:uppercase; color:var(--muted); margin:18px 0 6px; }
[data-testid="stSidebar"] hr { border-color:var(--line); }

/* Buttons */
.stButton > button, .stDownloadButton > button { border-radius:8px; border:1px solid var(--line); background:rgba(255,255,255,.04); color:var(--text); font-weight:600; }
.stButton > button:hover { border-color:var(--blue); color:var(--blue); }
.stButton > button[kind="primary"] { background:var(--blue); border-color:var(--blue); color:#fff; box-shadow:0 4px 14px rgba(79,156,255,.35); }
.stButton > button[kind="primary"]:hover { background:#6aacff; color:#fff; }

/* Topbar & hero */
.topbar { display:flex; justify-content:space-between; align-items:center; padding-bottom:14px; border-bottom:1px solid var(--line); margin-bottom:22px; font-size:14px; color:var(--muted); }
.topbar b { color:var(--text); font-weight:500; }
.topbar .sep { margin:0 10px; opacity:.5; }
.chip { font:400 11px 'JetBrains Mono',monospace; border:1px solid var(--line); border-radius:8px; padding:6px 12px; background:rgba(255,255,255,.03); }
.eyebrow { font:400 10px 'JetBrains Mono',monospace; letter-spacing:.2em; color:var(--muted); text-transform:uppercase; }
.hero h1 { font-size:38px; font-weight:800; letter-spacing:-.02em; margin:8px 0 12px; line-height:1.1; color:#fff; }
.hero h1 em { font-style:normal; color:var(--blue); }
.hero p { color:var(--muted); font-size:15px; line-height:1.6; max-width:680px; margin:0 0 22px; }
.hero p b.up { color:var(--green); }

/* KPI cards */
.kpis { display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin-bottom:20px; }
.kpi, .panel { background:linear-gradient(160deg,rgba(255,255,255,.05),rgba(255,255,255,.02)); border:1px solid var(--line); border-radius:14px; padding:20px; }
.kpi .top { display:flex; align-items:center; gap:12px; }
.kpi .ico { width:34px; height:34px; border-radius:9px; display:flex; align-items:center; justify-content:center; font-size:16px; }
.kpi .lbl { font-size:14px; color:#c3cbdc; flex:1; }
.pill { font:500 10px 'JetBrains Mono',monospace; padding:4px 9px; border-radius:20px; }
.pill.g { background:rgba(52,211,153,.14); color:var(--green); }
.pill.r { background:rgba(248,113,113,.16); color:var(--red); }
.pill.p { background:rgba(167,139,250,.14); color:var(--purple); }
.pill.c { background:rgba(56,189,248,.14); color:var(--cyan); }
.kpi .val { font-size:44px; font-weight:700; letter-spacing:-.02em; margin:14px 0 12px; color:#fff; }
.kpi .val small { font-size:17px; font-weight:400; color:var(--muted); margin-left:4px; }
.kpi .foot { border-top:1px solid var(--line); padding-top:12px; font-size:13px; color:var(--muted); }
.kpi .foot code, .panel code { font:500 11px 'JetBrains Mono',monospace; color:var(--text); background:none; padding:0 4px; }

/* Panels */
.panel { margin-bottom:20px; padding:22px 24px; }
.panel .head { display:flex; justify-content:space-between; align-items:flex-end; border-bottom:1px solid var(--line); padding-bottom:14px; margin-bottom:20px; }
.panel .head h3 { margin:4px 0 0; font-size:17px; font-weight:600; color:#fff; }
.panel .head a { color:var(--blue); font-size:13px; text-decoration:none; }
.locs { display:grid; grid-template-columns:repeat(4,1fr); gap:28px; margin-bottom:24px; }
.loc .n { font-size:14px; color:#c3cbdc; display:flex; align-items:center; gap:8px; }
.dot { width:8px; height:8px; border-radius:50%; display:inline-block; }
.loc .v { font-size:26px; font-weight:700; margin:8px 0 10px; color:#fff; }
.loc .v small { font:400 11px 'JetBrains Mono',monospace; color:var(--muted); margin-left:6px; }
.bar { height:3px; background:rgba(255,255,255,.08); border-radius:3px; overflow:hidden; }
.bar i { display:block; height:100%; border-radius:3px; }
.rings { display:grid; grid-template-columns:repeat(3,1fr); gap:28px; border-top:1px solid var(--line); padding-top:24px; }
.ringwrap { display:flex; align-items:center; gap:16px; }
.ring { width:64px; height:64px; border-radius:50%; display:flex; align-items:center; justify-content:center; position:relative; flex:none; }
.ring::before { content:""; position:absolute; inset:6px; border-radius:50%; background:var(--panel); }
.ring span { position:relative; font-weight:700; font-size:13px; }
.ringwrap b { font-size:14px; display:block; color:#fff; }
.ringwrap small { font-size:12px; color:var(--muted); }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap:4px; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { color:var(--muted); font-weight:500; border-radius:8px 8px 0 0; }
.stTabs [aria-selected="true"] { color:var(--blue) !important; }
.stTabs [data-baseweb="tab-highlight"] { background:var(--blue); }
[data-testid="stMetric"] { background:linear-gradient(160deg,rgba(255,255,255,.05),rgba(255,255,255,.02)); border:1px solid var(--line); border-radius:14px; padding:16px 20px; }
[data-testid="stMetricLabel"] { color:var(--muted); }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
h2, h3 { color:#fff; letter-spacing:-.01em; }

@media (max-width:1000px){ .kpis,.locs{grid-template-columns:repeat(2,1fr);} .rings{grid-template-columns:1fr;} }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# Streamlit renamed use_container_width -> width="stretch" (old one removed in newer versions)
_v = tuple(int(x) for x in st.__version__.split(".")[:2] if x.isdigit())
FULL = {"width": "stretch"} if _v >= (1, 50) else {"use_container_width": True}

# Local = tshark available (Wireshark installed). Cloud deployments hide capture tools.
IS_LOCAL = shutil.which("tshark") is not None

COLORS = {"FSKM": "#a78bfa", "Collage": "#34d399", "Library": "#38bdf8", "Cafeteria": "#9aa3b5"}
LOCATIONS = ["FSKM", "Collage", "Library", "Cafeteria"]


def run_stats():
  return subprocess.run(
      [sys.executable, "stats_plots.py", "results.csv"],
      capture_output=True,
      text=True,
  )


def sec(label):
  st.sidebar.markdown(f'<div class="sec">{label}</div>', unsafe_allow_html=True)


# Auto-generate charts on first load
if (
    os.path.exists("results.csv")
    and os.path.exists("stats_plots.py")
    and not os.path.exists(os.path.join("charts", "throughput_mbps.png"))
):
  run_stats()

# ==============================================================================
# SIDEBAR
# ==============================================================================
st.sidebar.markdown(
    '<div class="brand"><div class="logo">N</div><div><b>NetLab</b>'
    "<span>TCP / UDP study · FYP</span></div></div>",
    unsafe_allow_html=True,
)

if IS_LOCAL:
  sec("Live campus Wi-Fi test")
  live_loc = st.sidebar.selectbox("Current location", LOCATIONS, key="live_loc")
  live_proto = st.sidebar.selectbox("Log as protocol", ["TCP", "UDP"], key="live_proto")

  if st.sidebar.button("Test current Wi-Fi", type="primary"):
    ok = False
    with st.spinner("Testing current campus Wi-Fi (~15 seconds)..."):
      try:
        import speedtest

        st_net = speedtest.Speedtest(secure=True)
        st_net.get_best_server()
        dl_mbps = round(st_net.download() / 1e6, 3)
        ping_ms = round(st_net.results.ping, 3)
        cond = "High" if dl_mbps < 5.0 else "Medium" if dl_mbps < 8.5 else "Low"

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
          run_stats()
        ok = True
      except Exception as e:
        st.sidebar.error(f"Wi-Fi test failed: {e}")
    if ok:
      st.rerun()  # outside try so it is never swallowed

  st.sidebar.divider()

  sec("Process new PCAP capture")
  uploaded_pcap = st.sidebar.file_uploader("Upload .pcap / .pcapng", type=["pcap", "pcapng"])
  protocol = st.sidebar.selectbox("Protocol", ["tcp", "udp"])
  location = st.sidebar.selectbox("Campus location", LOCATIONS)
  scheduled = st.sidebar.selectbox("Scheduled condition", ["Low", "Medium", "High", "Unknown"])
  run_num = st.sidebar.number_input("Run number", min_value=1, max_value=20, value=1)

  with st.sidebar.expander("Manual iPerf3 overrides"):
    use_manual = st.checkbox("Override with manual iPerf3 values")
    manual_jitter = st.number_input("Jitter (ms)", min_value=0.0, value=0.0)
    manual_loss = st.number_input("Packet loss (%)", min_value=0.0, max_value=100.0, value=0.0)
    manual_latency = st.number_input("Latency (ms)", min_value=0.0, value=0.0)
    note = st.text_input("Note (optional)", "")

  if st.sidebar.button("Extract metrics & append to CSV"):
    if uploaded_pcap is None:
      st.sidebar.error("Upload a .pcap file first.")
    elif not os.path.exists("pcap_metrics.py"):
      st.sidebar.error("'pcap_metrics.py' not found in folder.")
    else:
      pcap_filename = uploaded_pcap.name
      with open(pcap_filename, "wb") as f:
        f.write(uploaded_pcap.getbuffer())
      cmd = [
          sys.executable, "pcap_metrics.py", pcap_filename,
          "--protocol", protocol, "--location", location,
          "--scheduled", scheduled, "--run", str(run_num), "--out", "results.csv",
      ]
      if note:
        cmd += ["--note", note]
      if use_manual:
        cmd += ["--jitter", str(manual_jitter), "--loss", str(manual_loss),
                "--latency-ms", str(manual_latency)]
      with st.spinner("Running tshark & extracting packet metrics..."):
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
          st.sidebar.success("Metrics saved to results.csv")
          with st.sidebar.expander("Extraction log"):
            st.text(res.stdout)
        else:
          st.sidebar.error(f"Error:\n{res.stderr}")

  st.sidebar.divider()

sec("Update statistical graphs")
uploaded_csv = st.sidebar.file_uploader("Upload updated results.csv", type=["csv"])
if uploaded_csv is not None:
  with open("results.csv", "wb") as f:
    f.write(uploaded_csv.getbuffer())
  st.sidebar.success("results.csv updated")

if st.sidebar.button("Generate all charts & t-tests"):
  if not os.path.exists("results.csv"):
    st.sidebar.error("'results.csv' not found. Extract or upload a CSV first.")
  elif not os.path.exists("stats_plots.py"):
    st.sidebar.error("'stats_plots.py' not found in folder.")
  else:
    with st.spinner("Running statistical analysis..."):
      res_plot = run_stats()
    if res_plot.returncode == 0:
      st.rerun()
    else:
      st.sidebar.error(f"Plot error:\n{res_plot.stderr}")

# ==============================================================================
# TOPBAR + HERO
# ==============================================================================
st.markdown(
    '<div class="topbar"><div>Workspace<span class="sep">›</span><b>Dashboard</b></div>'
    '<div class="chip">results.csv · live</div></div>',
    unsafe_allow_html=True,
)

df_main = pd.read_csv("results.csv") if os.path.exists("results.csv") else None
cond_col = None
if df_main is not None:
  cond_col = "detected_condition" if "detected_condition" in df_main.columns else "condition"
  if "protocol" in df_main.columns:
    df_main["protocol"] = df_main["protocol"].astype(str).str.upper()

n_runs = len(df_main) if df_main is not None else 0
thr = df_main["throughput_mbps"].mean() if n_runs else 0.0
jit = df_main["jitter_ms"].mean() if n_runs else 0.0
high_n = (
    int((df_main[cond_col].astype(str).str.title() == "High").sum())
    if n_runs and cond_col in df_main.columns else 0
)
high_pct = round(100 * high_n / n_runs) if n_runs else 0


def proto_mean(col, proto):
  if not n_runs or "protocol" not in df_main.columns:
    return 0.0
  s = df_main.loc[df_main["protocol"] == proto, col]
  return float(s.mean()) if len(s) else 0.0


tcp_thr, udp_thr = proto_mean("throughput_mbps", "TCP"), proto_mean("throughput_mbps", "UDP")
tcp_jit, udp_jit = proto_mean("jitter_ms", "TCP"), proto_mean("jitter_ms", "UDP")
n_locs = df_main["location"].nunique() if n_runs and "location" in df_main.columns else 0
tcp_n = int((df_main["protocol"] == "TCP").sum()) if n_runs else 0
udp_n = int((df_main["protocol"] == "UDP").sum()) if n_runs else 0

st.markdown(
    '<div class="hero">'
    f'<div class="eyebrow">{datetime.now().strftime("%A · %B %d · %Y")}</div>'
    "<h1>TCP vs UDP, <em>campus network</em></h1>"
    f"<p>{n_runs} test runs across {n_locs} campus locations. Average throughput is "
    f'<b class="up">{thr:.2f} Mbps</b> with {jit:.2f} ms jitter, and '
    f"{high_n} runs were flagged as high congestion.</p></div>",
    unsafe_allow_html=True,
)


def kpi(icon, bg, label, pill, pill_cls, value, unit, foot):
  return (
      '<div class="kpi"><div class="top">'
      f'<div class="ico" style="background:{bg}">{icon}</div>'
      f'<div class="lbl">{label}</div><span class="pill {pill_cls}">{pill}</span></div>'
      f'<div class="val">{value}<small>{unit}</small></div>'
      f'<div class="foot">{foot}</div></div>'
  )


st.markdown(
    '<div class="kpis">'
    + kpi("👁", "rgba(52,211,153,.14)", "Total test runs", f"{n_locs} sites", "g",
          n_runs, "", f"<code>{tcp_n}</code> TCP · <code>{udp_n}</code> UDP")
    + kpi("⚡", "rgba(248,113,113,.14)", "Avg throughput", "mbps", "c",
          f"{thr:.2f}", "Mbps", f"TCP <code>{tcp_thr:.2f}</code> · UDP <code>{udp_thr:.2f}</code>")
    + kpi("〰", "rgba(167,139,250,.14)", "Avg jitter", "ms", "p",
          f"{jit:.2f}", "ms", f"TCP <code>{tcp_jit:.2f}</code> · UDP <code>{udp_jit:.2f}</code>")
    + kpi("🔥", "rgba(56,189,248,.14)", "High congestion", f"{high_pct}%", "r" if high_pct > 33 else "g",
          high_n, "events", f"<code>{high_pct}%</code> of all runs")
    + "</div>",
    unsafe_allow_html=True,
)

# --- Site breakdown panel (per-location throughput + ring gauges) ---
if n_runs and "location" in df_main.columns:
  by_loc = df_main.groupby("location")["throughput_mbps"].mean()
  top = max(by_loc.max(), 0.0001)
  items = ""
  for loc, val in by_loc.items():
    c = COLORS.get(loc, "#9aa3b5")
    items += (
        f'<div class="loc"><div class="n"><span class="dot" style="background:{c}"></span>{loc}</div>'
        f'<div class="v">{val:.1f}<small>Mbps</small></div>'
        f'<div class="bar"><i style="width:{val / top * 100:.0f}%;background:{c}"></i></div></div>'
    )
  tcp_share = round(100 * tcp_n / n_runs)
  loss = df_main["packet_loss_pct"].mean() if "packet_loss_pct" in df_main.columns else 0.0

  def ring(pct, color, title, sub):
    return (
        '<div class="ringwrap">'
        f'<div class="ring" style="background:conic-gradient({color} {pct}%, rgba(255,255,255,.08) 0)">'
        f"<span>{pct}%</span></div><div><b>{title}</b><small>{sub}</small></div></div>"
    )

  st.markdown(
      '<div class="panel"><div class="head"><div><div class="eyebrow">Geography</div>'
      "<h3>Average throughput by location</h3></div></div>"
      f'<div class="locs">{items}</div>'
      '<div class="rings">'
      + ring(tcp_share, "#f87171", "TCP share", "of all test runs")
      + ring(100 - tcp_share, "#38bdf8", "UDP share", "of all test runs")
      + ring(high_pct, "#fbbf24", "High congestion", f"avg loss {loss:.2f}%")
      + "</div></div>",
      unsafe_allow_html=True,
  )

# ==============================================================================
# TABS
# ==============================================================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Congestion timeline",
    "TCP vs UDP comparisons",
    "Statistical t-test & summary",
    "Master & split datasets",
    "Live network capture",
])

with tab1:
  st.subheader("Campus network congestion timeline")
  timeline_path = os.path.join("charts", "timeline_congestion_profile.png")
  if os.path.exists(timeline_path):
    st.image(timeline_path, **FULL)
  else:
    st.info("No timeline chart yet. Click 'Generate all charts & t-tests' in the sidebar.")

with tab2:
  st.subheader("TCP vs UDP performance across detected congestion levels")
  metric_charts = {
      "Throughput (Mbps)": "throughput_mbps.png",
      "Latency (ms)": "latency_ms.png",
      "Jitter (ms)": "jitter_ms.png",
      "Packet loss (%)": "packet_loss_pct.png",
      "Retransmissions (count)": "retransmissions.png",
  }
  cols = st.columns(2)
  found = False
  for idx, (title, filename) in enumerate(metric_charts.items()):
    img_path = os.path.join("charts", filename)
    if os.path.exists(img_path):
      found = True
      with cols[idx % 2]:
        st.markdown(f"**{title}**")
        st.image(img_path, **FULL)
  if not found:
    st.info("No comparison charts generated yet.")

with tab3:
  col1, col2 = st.columns(2)
  with col1:
    st.subheader("Descriptive summary (mean, std, 95% CI)")
    if os.path.exists("summary.csv"):
      st.dataframe(pd.read_csv("summary.csv"), **FULL)
    else:
      st.warning("'summary.csv' not generated yet.")
  with col2:
    st.subheader("Welch's t-test results (TCP vs UDP)")
    if os.path.exists("ttest.csv"):
      st.dataframe(pd.read_csv("ttest.csv"), **FULL)
    else:
      st.warning("'ttest.csv' not generated yet.")

with tab4:
  st.subheader("Dataset explorer")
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
    cc = "detected_condition" if "detected_condition" in df_view.columns else "condition"
    file_name = "results.csv"
    for level in ("Low", "Medium", "High"):
      if level in dataset_choice and cc in df_view.columns:
        df_view = df_view[df_view[cc].astype(str).str.title() == level]
        file_name = f"results_{level}.csv"
        break
    st.dataframe(df_view, **FULL)
    st.download_button(
        label=f"Download {file_name}",
        data=df_view.to_csv(index=False).encode("utf-8"),
        file_name=file_name,
        mime="text/csv",
    )
  else:
    st.info("'results.csv' not found yet.")

with tab5:
  st.subheader("Live network capture (temporary session only)")
  st.markdown(
      "Real-time test for throughput, latency, jitter & packet loss. Session data"
      " here is temporary and does not modify results.csv or your study charts."
  )
  if "live_capture_logs" not in st.session_state:
    st.session_state["live_capture_logs"] = []

  b1, b2, _ = st.columns([1.5, 1.5, 4])
  with b1:
    start_live = st.button("Start live capture", type="primary", **FULL)
  with b2:
    reset_live = st.button("Reset live capture", **FULL)

  if reset_live:
    st.session_state["live_capture_logs"] = []
    st.rerun()

  if start_live:
    done = False
    with st.spinner("Measuring latency, jitter, packet loss & throughput (~10 seconds)..."):
      try:
        rtts, lost, total_probes = [], 0, 10
        probe_url = "https://www.google.com/generate_204"  # full URL required
        for _ in range(total_probes):
          t0 = time.perf_counter()
          try:
            urllib.request.urlopen(probe_url, timeout=2.0).read()
            rtts.append((time.perf_counter() - t0) * 1000.0)
          except Exception:
            lost += 1
          time.sleep(0.1)
        loss_pct = round(lost / total_probes * 100.0, 2)
        lat_ms = round(statistics.mean(rtts), 2) if rtts else 0.0
        if len(rtts) > 1:
          jit_ms = round(statistics.mean(abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))), 2)
        else:
          jit_ms = 0.0

        dl_start = time.perf_counter()
        dl_data = urllib.request.urlopen(
            "https://speed.cloudflare.com/__down?bytes=10000000", timeout=10.0
        ).read()
        dl_dur = time.perf_counter() - dl_start
        thr_mbps = round(len(dl_data) * 8 / (dl_dur * 1e6), 2) if dl_dur > 0 else 0.0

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
        done = True
      except Exception as e:
        st.error(f"Network test error: {e}")
    if done:
      st.rerun()

  logs = st.session_state["live_capture_logs"]
  if logs:
    latest = logs[-1]
    st.divider()
    st.markdown(f"**Latest reading** · capture #{latest['Capture #']} · status: {latest['Congestion Status']}")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Throughput", f"{latest['Throughput (Mbps)']} Mbps")
    m2.metric("Latency", f"{latest['Latency (ms)']} ms")
    m3.metric("Jitter", f"{latest['Jitter (ms)']} ms")
    m4.metric("Packet loss", f"{latest['Packet Loss (%)']} %")

    df_live = pd.DataFrame(logs)
    if len(df_live) > 1:
      st.subheader("Session trend")
      cl, cr = st.columns(2)
      with cl:
        st.caption("Throughput (Mbps)")
        st.line_chart(df_live.set_index("Capture #")["Throughput (Mbps)"])
      with cr:
        st.caption("Latency & jitter (ms)")
        st.line_chart(df_live.set_index("Capture #")[["Latency (ms)", "Jitter (ms)"]])
    st.subheader("Session log (temporary)")
    st.dataframe(df_live, **FULL)
  else:
    st.info("Click 'Start live capture' to test your current network.")
