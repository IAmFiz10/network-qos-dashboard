import base64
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

.kpi h4 { margin:0 0 4px; font-size:15px; color:#fff; }
.kpi ul { margin:10px 0 0; padding-left:18px; color:#9aa6bd; font-size:13px; line-height:1.7; }
.kpi .tag { font:500 10px 'JetBrains Mono',monospace; letter-spacing:.15em; color:var(--blue); text-transform:uppercase; }
.steps { counter-reset:s; list-style:none; padding:0; margin:0; }
.steps li { counter-increment:s; display:flex; gap:12px; padding:9px 0; border-bottom:1px solid var(--line); color:#c3cbdc; font-size:14px; }
.steps li::before { content:counter(s); flex:none; width:24px; height:24px; border-radius:50%; background:rgba(79,156,255,.16); color:var(--blue); font-weight:600; font-size:12px; display:flex; align-items:center; justify-content:center; }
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
/* ---- Phone layout ---- */
@media (max-width:640px){
  .block-container { padding:3.2rem .8rem 3rem !important; }
  .topbar { flex-wrap:wrap; gap:8px; font-size:13px; margin-bottom:16px; }
  .hero h1 { font-size:26px; }
  .hero p { font-size:13.5px; }
  .kpis { grid-template-columns:1fr; gap:12px; }
  .kpi, .panel { padding:16px; }
  .kpi .val { font-size:36px; margin:10px 0; }
  .locs { grid-template-columns:repeat(2,1fr); gap:18px; }
  .loc .v { font-size:22px; }
  .rings { gap:18px; }
  .panel .head h3 { font-size:15px; }
  .steps li { font-size:13px; }
  .stTabs [data-baseweb="tab"] { font-size:13px; padding:8px 10px; }
  h2, h3 { font-size:1.25rem !important; }
  [data-testid="stMetric"] { padding:12px 14px; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ------------------------------------------------------------------------------
# CUSTOM BACKGROUND: put your image next to this file as background.png
# (or background.jpg / background.jpeg / background.webp).
# BG_DARKNESS: 0 = image as-is, 1 = fully dark. Light images need ~0.5, dark images ~0.8.
# ------------------------------------------------------------------------------
BG_DARKNESS = 0.55


def apply_background():
  here = os.path.dirname(os.path.abspath(__file__))
  for name in ("background.png", "background.jpg", "background.jpeg", "background.webp"):
    path = os.path.join(here, name)
    if os.path.exists(path):
      ext = name.rsplit(".", 1)[1]
      mime = "jpeg" if ext in ("jpg", "jpeg") else ext
      with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
      st.markdown(
          "<style>[data-testid='stAppViewContainer'], .stApp {"
          f"background: linear-gradient(rgba(10,15,31,{BG_DARKNESS}), rgba(10,15,31,{BG_DARKNESS})),"
          f" url('data:image/{mime};base64,{b64}') center / cover fixed no-repeat !important;"
          "}"
          # frosted dark glass so cards and text stay readable over a bright image
          ".kpi, .panel, [data-testid='stMetric']{background:rgba(15,23,42,.66) !important;"
          "backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);}"
          # brighter text so it stays readable over the image
          ":root{--muted:#e3e8f4;--text:#ffffff;}"
          ".topbar, .topbar b, .hero p, .eyebrow, .hero h1{color:#ffffff !important;}"
          ".hero h1 em{color:#7db6ff !important;}"
          ".hero p b.up{color:#6ee7b7 !important;}"
          ".topbar, .hero p, .eyebrow{text-shadow:0 1px 3px rgba(0,0,0,.7), 0 2px 14px rgba(0,0,0,.6);}"
          ".hero h1{text-shadow:0 2px 14px rgba(0,0,0,.55);}"
          ".kpi .lbl, .loc .n, .steps li, .kpi ul, .kpi .foot, .ringwrap small{color:#eef2fa !important;}"
          "[data-testid='stCaptionContainer'], [data-testid='stMarkdownContainer'] p,"
          " label, [data-testid='stWidgetLabel'] p{color:#ffffff !important;"
          "text-shadow:0 1px 8px rgba(0,0,0,.55);}"
          ".stTabs [data-baseweb='tab']{color:#f1f5f9;text-shadow:0 1px 6px rgba(0,0,0,.5);}"
          # same treatment for the other Streamlit elements outside the cards
          ".stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5{color:#ffffff !important;"
          "text-shadow:0 2px 12px rgba(0,0,0,.55);}"
          "[data-testid='stMetricLabel'], [data-testid='stMetricLabel'] p,"
          " [data-testid='stMetricValue'], [data-testid='stMetricDelta']{color:#ffffff !important;}"
          "[data-testid='stAlert']{background:rgba(15,23,42,.72) !important;"
          "backdrop-filter:blur(10px);border:1px solid rgba(255,255,255,.18);border-radius:12px;}"
          "[data-testid='stAlert'] *{color:#ffffff !important;text-shadow:none !important;}"
          "[data-testid='stExpander']{background:rgba(15,23,42,.62);border-radius:12px;}"
          "[data-testid='stExpander'] *{color:#ffffff;}"
          "[data-testid='stDataFrame']{background:rgba(15,23,42,.7);}"
          ".stButton > button:not([kind='primary']), .stDownloadButton > button{"
          "background:rgba(15,23,42,.72) !important;color:#ffffff !important;"
          "border:1px solid rgba(255,255,255,.28) !important;}"
          ".stButton > button *, .stDownloadButton > button *{color:inherit !important;}"
          ".stApp hr{border-color:rgba(255,255,255,.35) !important;}"
          ".chip, .panel .head a{color:#ffffff !important;background:rgba(15,23,42,.55);}"
          ".loc .v small, .kpi .val small, .ringwrap small{color:#e3e8f4 !important;}"
          ".stApp [data-testid='stImageCaption']{color:#ffffff !important;}"
          # catch-all: every remaining dim text (captions, helper text, list items...) -> white.
          # :where() has zero specificity, so the special colours above (blue, green, pills) still win.
          ":where([data-testid='stAppViewContainer'] :is(p,span,li,small,label,em,strong,summary,figcaption,"
          "[data-testid='stCaptionContainer'],[data-testid='stCaptionContainer'] *):not(.pill,.tag,.dot))"
          "{color:#ffffff !important;opacity:1 !important;}"
          "[data-testid='stCaptionContainer'], [data-testid='stCaptionContainer'] *{"
          "color:#ffffff !important;opacity:1 !important;text-shadow:0 1px 8px rgba(0,0,0,.6);}"
          ".stTabs [data-baseweb='tab-list']{background:rgba(15,23,42,.45);border-radius:10px;padding:0 6px;}"
          "@media (max-width:768px){[data-testid='stAppViewContainer'], .stApp{"
          "background-attachment:scroll !important;background-position:center top !important;}}"
          "</style>",
          unsafe_allow_html=True,
      )
      return


apply_background()

# Streamlit renamed use_container_width -> width="stretch" (old one removed in newer versions)
_v = tuple(int(x) for x in st.__version__.split(".")[:2] if x.isdigit())
FULL = {"width": "stretch"} if _v >= (1, 50) else {"use_container_width": True}

# Local = tshark available (Wireshark installed). Cloud deployments hide capture tools.
IS_LOCAL = shutil.which("tshark") is not None

COLORS = {"FSKM": "#a78bfa", "Collage": "#34d399", "Library": "#38bdf8", "Cafeteria": "#9aa3b5"}
LOCATIONS = ["FSKM", "Collage", "Library", "Cafeteria"]


def fetch(url, timeout):
  """GET with a browser User-Agent (many servers return 403 for urllib's default)."""
  req = urllib.request.Request(
      url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0 Safari/537.36"}
  )
  return urllib.request.urlopen(req, timeout=timeout).read()


DOWNLOAD_URLS = [
    "https://speed.cloudflare.com/__down?bytes=10000000",
    "https://proof.ovh.net/files/10Mb.dat",
    "http://speedtest.tele2.net/10MB.zip",
]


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
    '<div class="brand"><div class="logo">H</div><div><b>Muhammad Hafiz</b>'
    "<span>TCP / UDP study · FYP</span></div></div>",
    unsafe_allow_html=True,
)

def is_admin():
  """Only the owner can change data. Set ADMIN_PASSWORD in Streamlit Secrets when deployed.
  Without a password: open on your own Windows laptop, locked everywhere else (e.g. Cloud)."""
  try:
    pw = st.secrets.get("ADMIN_PASSWORD")
  except Exception:
    pw = None
  if not pw:
    return os.name == "nt"
  if st.session_state.get("admin_ok"):
    return True
  with st.sidebar.expander("Admin login"):
    typed = st.text_input("Password", type="password", key="admin_pw")
    if st.button("Login", key="admin_login"):
      if typed == pw:
        st.session_state["admin_ok"] = True
        st.rerun()
      else:
        st.error("Wrong password.")
  return False


ADMIN = is_admin()
if ADMIN:
  sec("Update statistical graphs")
  uploaded_csv = st.sidebar.file_uploader("Upload updated results.csv", type=["csv"])
  if uploaded_csv is not None:
    file_key = f"{uploaded_csv.name}-{uploaded_csv.size}"
    if st.session_state.get("last_csv") != file_key:  # process each new upload once
      with open("results.csv", "wb") as f:
        f.write(uploaded_csv.getbuffer())
      if os.path.exists("stats_plots.py"):
        with st.spinner("Updating charts & t-tests..."):
          run_stats()
      st.session_state["last_csv"] = file_key
      st.rerun()
    st.sidebar.success("results.csv updated. Charts & t-tests refreshed.")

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
tab0, tab1, tab2, tab3, tab_ins, tab4, tab5 = st.tabs([
    "Architecture & data collection",
    "Congestion timeline",
    "TCP vs UDP comparisons",
    "Statistical t-test & summary",
    "Insights",
    "Master & split datasets",
    "Live network capture",
])


# ------------------------------------------------------------------------------
# Data collection schedule (Table 1 of the report)
# ------------------------------------------------------------------------------
SCHEDULE = [
    ("8:00 AM - 8:50 AM", "FSKM", "High", "TCP", "TCP_FSKM_High_Run1 - 5"),
    ("8:50 AM - 9:40 AM", "FSKM", "High", "UDP", "UDP_FSKM_High_Run1 - 5"),
    ("9:50 AM - 10:40 AM", "Library", "High", "TCP", "TCP_Library_High_Run1 - 5"),
    ("10:40 AM - 11:30 AM", "Library", "High", "UDP", "UDP_Library_High_Run1 - 5"),
    ("11:40 AM - 12:30 PM", "Cafeteria", "High", "TCP", "TCP_Cafeteria_High_Run1 - 5"),
    ("12:30 PM - 1:20 PM", "Cafeteria", "Medium", "UDP", "UDP_Cafeteria_Med_Run1 - 5"),
    ("1:20 PM - 2:10 PM", "Collage", "Medium", "TCP", "TCP_Collage_Med_Run1 - 5"),
    ("2:10 PM - 3:00 PM", "Collage", "High", "UDP", "UDP_Collage_High_Run1 - 5"),
    ("3:10 PM - 4:00 PM", "FSKM", "High", "TCP", "TCP_FSKM_High2_Run1 - 5"),
    ("4:00 PM - 4:50 PM", "FSKM", "High", "UDP", "UDP_FSKM_High2_Run1 - 5"),
    ("5:00 PM - 5:50 PM", "Library", "Low", "TCP", "TCP_Library_Low_Run1 - 5"),
    ("5:50 PM - 6:40 PM", "Library", "Low", "UDP", "UDP_Library_Low_Run1 - 5"),
    ("5:00 PM - 5:50 PM", "Cafeteria", "Low", "TCP", "TCP_Cafeteria_Low_Run1 - 5"),
    ("5:50 PM - 6:40 PM", "Cafeteria", "Low", "UDP", "UDP_Cafeteria_Low_Run1 - 5"),
    ("5:00 PM - 5:50 PM", "Collage", "Low", "TCP", "TCP_Collage_Low_Run1 - 5"),
    ("5:50 PM - 6:40 PM", "Collage", "Low", "UDP", "UDP_Collage_Low_Run1 - 5"),
]


def schedule_df():
  """Schedule table; Detected condition & runs logged are filled from results.csv by file name."""
  rows = []
  res = pd.read_csv("results.csv") if os.path.exists("results.csv") else None
  ccol = None
  if res is not None:
    ccol = "detected_condition" if "detected_condition" in res.columns else "condition"
  for window, loc, sched, proto, naming in SCHEDULE:
    prefix = (naming.split("_Run")[0] + "_Run").lower()
    detected, logged = "(Auto-Detect)", "-"
    if res is not None and "file" in res.columns and ccol in res.columns:
      m = res[res["file"].astype(str).str.lower().str.contains(prefix, regex=False)]
      if len(m):
        detected = str(m[ccol].astype(str).str.title().mode().iloc[0])
        logged = f"{len(m)}/5"
      else:
        logged = "0/5"
    rows.append({
        "Time Window": window, "Location": loc, "Scheduled": sched,
        "Detected": detected, "Protocol": proto, "Task": "5 Runs",
        "Runs Logged": logged, "File Naming (Example)": naming,
    })
  return pd.DataFrame(rows)


def default_fyp_folder():
  home = os.path.expanduser("~")
  for p in (
      os.path.join(home, "Desktop", "FYP"),
      os.path.join(home, "OneDrive", "Desktop", "FYP"),
      os.path.dirname(os.path.abspath(__file__)),
  ):
    if os.path.isdir(p):
      return p
  return os.getcwd()


def find_wireshark():
  exe = shutil.which("wireshark")
  if exe:
    return exe
  for p in (
      r"C:\Program Files\Wireshark\Wireshark.exe",
      r"C:\Program Files (x86)\Wireshark\Wireshark.exe",
  ):
    if os.path.exists(p):
      return p
  return None


# ------------------------------------------------------------------------------
# Insights helpers (heatmap, box plot, progress, key findings)
# ------------------------------------------------------------------------------
INS_METRICS = {
    "Throughput (Mbps)": "throughput_mbps",
    "Latency (ms)": "latency_ms",
    "Jitter (ms)": "jitter_ms",
    "Packet loss (%)": "packet_loss_pct",
    "Retransmissions (count)": "retransmissions",
}
COND_ORDER = ["Low", "Medium", "High"]
PROTO_COLORS = {"TCP": "#ef4444", "UDP": "#0ea5e9"}


def insights_df():
  d = pd.read_csv("results.csv")
  names = {l.lower(): l for l in LOCATIONS}
  cc = "detected_condition" if "detected_condition" in d.columns else "condition"
  d["_loc"] = (d["location"].astype(str).str.strip().map(lambda x: names.get(x.lower(), x))
               if "location" in d.columns else "All")
  d["_proto"] = d["protocol"].astype(str).str.strip().str.upper() if "protocol" in d.columns else "N/A"
  d["_cond"] = d[cc].astype(str).str.strip().str.title() if cc in d.columns else "Unknown"
  if "time" in d.columns:
    t = d["time"].astype(str).str.strip()
    try:
      d["_hour"] = pd.to_datetime(t, errors="coerce", format="mixed").dt.hour
    except (TypeError, ValueError):
      d["_hour"] = pd.to_datetime(t, errors="coerce").dt.hour
  else:
    d["_hour"] = float("nan")
  for col in INS_METRICS.values():
    if col in d.columns:
      d[col] = pd.to_numeric(d[col], errors="coerce")
  return d


def heatmap_fig(d, metric, label, by):
  import matplotlib
  matplotlib.use("Agg")
  import matplotlib.pyplot as plt

  g = d.copy()
  if by == "Hour of day":
    g = g.dropna(subset=["_hour"])
    g["_col"] = g["_hour"].astype(int)
  else:
    g["_col"] = g["_cond"]
  g = g.dropna(subset=[metric])
  if g.empty:
    return None
  mean = g.pivot_table(index="_loc", columns="_col", values=metric, aggfunc="mean")
  cnt = g.pivot_table(index="_loc", columns="_col", values=metric, aggfunc="count")
  rows = [l for l in LOCATIONS if l in mean.index] + sorted(set(mean.index) - set(LOCATIONS))
  cols = ([c for c in COND_ORDER if c in mean.columns] + sorted(set(mean.columns) - set(COND_ORDER), key=str)
          if by != "Hour of day" else sorted(mean.columns))
  mean, cnt = mean.loc[rows, cols], cnt.loc[rows, cols]
  cmap = "RdYlGn" if metric == "throughput_mbps" else "RdYlGn_r"  # green = good
  fig, ax = plt.subplots(figsize=(max(6.5, 1.15 * len(cols) + 3), 0.95 * len(rows) + 1.8))
  im = ax.imshow(mean.values.astype(float), cmap=cmap, aspect="auto")
  ax.set_xticks(range(len(cols)))
  ax.set_xticklabels([f"{c:02d}:00" if by == "Hour of day" else c for c in cols])
  ax.set_yticks(range(len(rows)))
  ax.set_yticklabels(rows)
  for i in range(len(rows)):
    for j in range(len(cols)):
      v, n = mean.values[i, j], cnt.values[i, j]
      if pd.notna(v):
        ax.text(j, i, f"{v:.2f}\n(n={int(n)})", ha="center", va="center", fontsize=8)
  ax.set_title(f"Mean {label}: location vs {'hour of day' if by == 'Hour of day' else 'congestion level'}",
               fontweight="bold")
  fig.colorbar(im, ax=ax, label=label)
  fig.tight_layout()
  return fig


def boxplot_fig(d, metric, label):
  import matplotlib
  matplotlib.use("Agg")
  import matplotlib.pyplot as plt
  from matplotlib.patches import Patch

  g = d.dropna(subset=[metric])
  levels = [c for c in COND_ORDER if c in set(g["_cond"])]
  protos = [p for p in ("TCP", "UDP") if p in set(g["_proto"])]
  if not levels or not protos:
    return None
  fig, ax = plt.subplots(figsize=(8, 4.6))
  width = 0.32
  for pi, p in enumerate(protos):
    for li, lv in enumerate(levels):
      vals = g[(g["_proto"] == p) & (g["_cond"] == lv)][metric].values
      if len(vals) == 0:
        continue
      pos = li + (pi - (len(protos) - 1) / 2) * (width + 0.06)
      col = PROTO_COLORS[p]
      ax.boxplot(vals, positions=[pos], widths=width, patch_artist=True, showfliers=False,
                 boxprops=dict(facecolor=col, alpha=0.35, edgecolor=col),
                 medianprops=dict(color="black", lw=1.6),
                 whiskerprops=dict(color=col), capprops=dict(color=col))
      jitter = (pd.Series(range(len(vals))).sample(frac=1, random_state=li + pi).values % 7 - 3) * 0.018
      ax.scatter(pos + jitter, vals, s=18, color=col, edgecolor="black", linewidth=0.4, zorder=3)
  ax.set_xticks(range(len(levels)))
  ax.set_xticklabels(levels)
  ax.set_xlabel("Congestion level", fontweight="bold")
  ax.set_ylabel(label, fontweight="bold")
  ax.set_title(f"{label} distribution: TCP vs UDP", fontweight="bold")
  ax.grid(True, axis="y", ls="--", alpha=0.4)
  ax.legend(handles=[Patch(facecolor=PROTO_COLORS[p], alpha=0.5, label=p) for p in protos])
  fig.tight_layout()
  return fig


def progress_by_location():
  planned = {}
  for _, loc, _, _, _ in SCHEDULE:
    planned[loc] = planned.get(loc, 0) + 5
  done = {l: 0 for l in planned}
  for _, r in schedule_df().iterrows():
    lg = str(r["Runs Logged"])
    if "/" in lg:
      done[r["Location"]] += min(int(lg.split("/")[0]), 5)
  by_name = True
  if sum(done.values()) == 0 and os.path.exists("results.csv"):  # file names do not follow the pattern
    by_name = False
    d = pd.read_csv("results.csv")
    if "location" in d.columns:
      for loc, n in d["location"].astype(str).str.strip().value_counts().items():
        key = next((l for l in planned if l.lower() == loc.lower()), None)
        if key:
          done[key] = min(int(n), planned[key])
  return done, planned, by_name


def key_findings(d):
  out = []
  locs = sorted(set(d["_loc"]))
  out.append(f"{len(d)} runs recorded across {len(locs)} location(s): {', '.join(locs)}.")

  def pmean(col, p):
    if col not in d.columns:
      return None
    v = d.loc[d["_proto"] == p, col].dropna()
    return float(v.mean()) if len(v) else None

  t, u = pmean("throughput_mbps", "TCP"), pmean("throughput_mbps", "UDP")
  if t is not None and u is not None and min(t, u) > 0:
    hi, lo = ("UDP", "TCP") if u > t else ("TCP", "UDP")
    diff = (max(t, u) - min(t, u)) / min(t, u) * 100
    out.append(f"Throughput: {hi} averaged {max(t, u):.2f} Mbps vs {min(t, u):.2f} Mbps for {lo} ({diff:+.1f}%).")
  for col, name in (("latency_ms", "latency"), ("jitter_ms", "jitter"), ("packet_loss_pct", "packet loss")):
    a, b = pmean(col, "TCP"), pmean(col, "UDP")
    if a is not None and b is not None and (a > 0 or b > 0):
      better = "TCP" if a < b else "UDP" if b < a else "Both"
      out.append(f"Mean {name}: TCP {a:.2f} vs UDP {b:.2f} (lower for {better}).")
  r = pmean("retransmissions", "TCP")
  if r is not None:
    out.append(f"TCP averaged {r:.1f} retransmissions per run.")

  share = d["_cond"].value_counts(normalize=True) * 100
  if len(share):
    out.append("Congestion mix: " + ", ".join(f"{c} {share.get(c, 0):.0f}%" for c in COND_ORDER if c in share.index) + ".")
  if "throughput_mbps" in d.columns:
    lm = d.groupby("_cond")["throughput_mbps"].mean()
    if "Low" in lm.index and "High" in lm.index and lm["Low"] > 0:
      out.append(f"Throughput falls {(lm['Low'] - lm['High']) / lm['Low'] * 100:.1f}% from Low to High congestion "
                 f"({lm['Low']:.2f} to {lm['High']:.2f} Mbps).")
    bl = d.groupby("_loc")["throughput_mbps"].mean().dropna()
    if len(bl) > 1:
      out.append(f"Best location: {bl.idxmax()} ({bl.max():.2f} Mbps); lowest: {bl.idxmin()} ({bl.min():.2f} Mbps).")
    bh = d.dropna(subset=["_hour", "throughput_mbps"]).groupby("_hour")["throughput_mbps"].agg(["mean", "count"])
    bh = bh[bh["count"] >= 2]
    if len(bh) > 1:
      out.append(f"Lowest average throughput around {int(bh['mean'].idxmin()):02d}:00 ({bh['mean'].min():.2f} Mbps).")
  return out


with tab0:
  st.subheader("System architecture")
  st.caption("Figure 1: UiTM student Wi-Fi performance testbed and data processing pipeline")
  arch_img = "architecture.png"
  if os.path.exists(arch_img):
    _, mid, _ = st.columns([1, 3, 1])
    with mid:
      st.image(arch_img, **FULL)
  else:
    st.info("Put 'architecture.png' in the same folder as dashboard.py to show the diagram.")

  st.markdown(
      '<div class="kpis">'
      '<div class="kpi"><div class="tag">Network</div><h4>UiTM student Wi-Fi</h4><ul>'
      "<li>Access point and campus router</li><li>Both nodes connect over Wi-Fi</li>"
      "<li>Laptop on 802.11ac</li></ul></div>"
      '<div class="kpi"><div class="tag">Client node</div><h4>Windows 11 laptop</h4><ul>'
      "<li>Wireshark captures traffic</li><li>iPerf3 CLI generates TCP/UDP load</li>"
      "<li>Python runs analysis</li><li>Output: .pcapng files</li></ul></div>"
      '<div class="kpi"><div class="tag">Server node</div><h4>Android phone</h4><ul>'
      "<li>iPerf3 app as server</li><li>TCP/UDP receiver</li>"
      "<li>Reports jitter and loss</li><li>Output: screen data</li></ul></div>"
      '<div class="kpi"><div class="tag">Outputs</div><h4>Data processing</h4><ul>'
      "<li>results.csv: final metrics table</li><li>summary.csv &amp; ttest.csv</li>"
      "<li>Statistical charts (plots)</li></ul></div>"
      "</div>",
      unsafe_allow_html=True,
  )

  st.markdown(
      '<div class="panel"><div class="head"><div><div class="eyebrow">Pipeline</div>'
      "<h3>How a test becomes a chart</h3></div></div>"
      '<ol class="steps">'
      "<li>Run iPerf3 on the laptop against the Android server while Wireshark records a .pcapng.</li>"
      "<li>Read jitter and packet loss from the iPerf3 app screen and keep them as manual input.</li>"
      "<li><code>pcap_metrics.py</code> combines the capture and the manual input into one row of metrics.</li>"
      "<li>The row is appended to <code>results.csv</code>.</li>"
      "<li><code>stats_plots.py</code> builds the summary, Welch's t-test and the charts shown in this dashboard.</li>"
      "</ol></div>",
      unsafe_allow_html=True,
  )

  st.subheader("Data collection schedule")
  st.caption(
      "Table 1: Time window, location, network condition, protocol and file naming for each"
      " test session. 'Detected' and 'Runs Logged' are filled from results.csv when its"
      " 'file' column matches the naming pattern."
  )
  st.dataframe(schedule_df(), hide_index=True, **FULL)

  if ADMIN:  # admin only; visitors do not see this section
    st.subheader("Quick launch")
    st.caption("Running on: " + ("your Windows laptop (local)" if os.name == "nt" else "Streamlit Cloud server (Linux)"))
    if os.name == "nt":
      # Dashboard is running on your own Windows laptop: open the tools directly.
      fyp_dir = st.text_input("FYP folder", value=default_fyp_folder(), key="fyp_dir")
      q1, q2, q3, _ = st.columns([1.4, 1.6, 1.4, 3])
      open_ws = q1.button("Open Wireshark", type="primary", **FULL)
      open_cmd = q2.button("Open CMD in FYP folder", **FULL)
      open_both = q3.button("Open both", **FULL)

      if open_ws or open_cmd or open_both:
        if not os.path.isdir(fyp_dir):
          st.error(f"Folder not found: {fyp_dir}")
        else:
          if open_cmd or open_both:
            try:
              subprocess.Popen(
                  ["cmd.exe", "/k"], cwd=fyp_dir,
                  creationflags=subprocess.CREATE_NEW_CONSOLE,
              )
              st.success(f"Command Prompt opened in {fyp_dir}")
            except Exception as e:
              st.error(f"Could not open CMD: {e}")
          if open_ws or open_both:
            ws_exe = find_wireshark()
            if ws_exe is None:
              st.error("Wireshark not found. Install it or add it to PATH.")
            else:
              try:
                subprocess.Popen([ws_exe], cwd=fyp_dir)
                st.success("Wireshark is starting...")
              except Exception as e:
                st.error(f"Could not open Wireshark: {e}")
    else:
      # Streamlit Cloud runs on a remote server, so it cannot start programs on your PC.
      # Workaround: register three custom links on your laptop (one-time), then the
      # buttons below open Wireshark / CMD on the laptop you are browsing from.
      st.info(
          "This app is running on Streamlit Cloud (a remote server), so it cannot open"
          " programs by itself. Do the one-time setup below on your Windows laptop. After"
          " that, the three buttons open Wireshark / Command Prompt on that laptop."
      )
      fyp_path = st.text_input(
          "FYP folder on your laptop", value=r"%USERPROFILE%\Desktop\FYP", key="fyp_path_cloud"
      )
      ws_cmd = (
          r'if exist "C:\Program Files\Wireshark\Wireshark.exe" (start "" "C:\Program Files\Wireshark\Wireshark.exe")'
          r' else if exist "C:\Program Files (x86)\Wireshark\Wireshark.exe" (start "" "C:\Program Files (x86)\Wireshark\Wireshark.exe")'
          r' else (start "" wireshark)'
      )
      cmd_cmd = f'start "FYP" /d "{fyp_path}" cmd /k'
      actions = {
          "fypwireshark": ws_cmd,
          "fypcmd": cmd_cmd,
          "fypboth": cmd_cmd + " & " + ws_cmd,
      }

      def reg_quote(c):
        return c.replace("\\", "\\\\").replace('"', '\\"')

      setup, undo = ["Windows Registry Editor Version 5.00", ""], ["Windows Registry Editor Version 5.00", ""]
      for name, c in actions.items():
        key = "HKEY_CURRENT_USER\\Software\\Classes\\" + name
        setup += [
            f"[{key}]", f'@="URL:{name}"', '"URL Protocol"=""', "",
            f"[{key}\\shell\\open\\command]", f'@="cmd.exe /c {reg_quote(c)}"', "",
        ]
        undo += [f"[-{key}]", ""]

      d1, d2, _ = st.columns([2, 2, 3])
      d1.download_button(
          "1. Download setup (run once)", data="\r\n".join(setup).encode("utf-16"),
          file_name="fyp_launcher_setup.reg", mime="application/octet-stream", **FULL,
      )
      d2.download_button(
          "Undo setup", data="\r\n".join(undo).encode("utf-16"),
          file_name="fyp_launcher_remove.reg", mime="application/octet-stream", **FULL,
      )
      st.caption(
          "Double-click fyp_launcher_setup.reg once and choose Yes. Then click a button"
          " below; the browser asks to open the program (tick 'Always allow')."
      )

      def link_btn(href, label, primary=False):
        bg = "#4f9cff" if primary else "rgba(15,23,42,.72)"
        return (
            f'<a href="{href}" style="display:inline-block;padding:.55rem 1.1rem;margin:0 10px 8px 0;'
            f"border-radius:8px;border:1px solid rgba(255,255,255,.28);background:{bg};"
            f'color:#fff;font-weight:600;text-decoration:none;">{label}</a>'
        )

      st.markdown(
          link_btn("fypwireshark://run", "Open Wireshark", True)
          + link_btn("fypcmd://run", "Open CMD in FYP folder")
          + link_btn("fypboth://run", "Open both"),
          unsafe_allow_html=True,
      )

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

with tab_ins:
  if not os.path.exists("results.csv"):
    st.info("'results.csv' not found yet.")
  else:
    di = insights_df()

    st.subheader("Key findings")
    items = "".join(f"<li>{x}</li>" for x in key_findings(di))
    st.markdown(f'<div class="panel"><ol class="steps">{items}</ol></div>', unsafe_allow_html=True)
    st.caption(
        "Generated from the averages in results.csv. Check the Welch's t-test tab before"
        " calling a difference significant."
    )

    st.subheader("Data collection progress")
    done, planned, by_name = progress_by_location()
    tot_done, tot_plan = sum(done.values()), sum(planned.values())
    pct = round(100 * tot_done / tot_plan) if tot_plan else 0
    bars = ""
    for loc in planned:
      p = round(100 * done[loc] / planned[loc])
      c = COLORS.get(loc, "#9aa3b5")
      bars += (
          f'<div class="loc"><div class="n"><span class="dot" style="background:{c}"></span>{loc}</div>'
          f'<div class="v">{done[loc]}<small>/ {planned[loc]} runs</small></div>'
          f'<div class="bar"><i style="width:{p}%;background:{c}"></i></div></div>'
      )
    st.markdown(
        '<div class="panel"><div class="ringwrap" style="margin-bottom:22px">'
        f'<div class="ring" style="background:conic-gradient(#34d399 {pct}%, rgba(255,255,255,.08) 0)">'
        f"<span>{pct}%</span></div><div><b>{tot_done} of {tot_plan} planned runs recorded</b>"
        f"<small>16 sessions x 5 runs</small></div></div>"
        f'<div class="locs">{bars}</div></div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Counted from the file-name pattern in the schedule." if by_name else
        "File names do not match the schedule pattern, so runs are counted per location instead."
    )

    st.subheader("Heatmap & distribution")
    avail = {k: v for k, v in INS_METRICS.items() if v in di.columns}
    if not avail:
      st.warning("No metric columns found in results.csv.")
    else:
      c1, c2 = st.columns(2)
      label = c1.selectbox("Metric", list(avail), key="ins_metric")
      by = c2.radio("Heatmap columns", ["Congestion level", "Hour of day"], horizontal=True, key="ins_by")
      metric = avail[label]
      import matplotlib.pyplot as _plt
      fig_h = heatmap_fig(di, metric, label, by)
      if fig_h is None:
        st.info("Not enough data for the heatmap yet.")
      else:
        st.pyplot(fig_h)
        _plt.close(fig_h)
      fig_b = boxplot_fig(di, metric, label)
      if fig_b is None:
        st.info("Not enough TCP/UDP data for the box plot yet.")
      else:
        st.pyplot(fig_b)
        _plt.close(fig_b)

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
            fetch(probe_url, 2.0)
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

        thr_mbps, last_err = 0.0, None
        for dl_url in DOWNLOAD_URLS:  # try each server until one works
          try:
            dl_start = time.perf_counter()
            dl_data = fetch(dl_url, 10.0)
            dl_dur = time.perf_counter() - dl_start
            thr_mbps = round(len(dl_data) * 8 / (dl_dur * 1e6), 2) if dl_dur > 0 else 0.0
            last_err = None
            break
          except Exception as e:
            last_err = e
        if last_err is not None:
          raise RuntimeError(f"all download servers failed ({last_err})")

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
