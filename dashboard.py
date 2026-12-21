import base64
import csv
from datetime import datetime
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

try:
  import altair as alt  # charts for the 'Locations & times' tab (installed with Streamlit)
except Exception:
  alt = None

try:
  import animated_cards as ac  # animated line/bar cards (animated_cards.py next to this file)
except Exception:
  ac = None  # file missing -> the dashboard falls back to the static PNG charts

TITLE = (
    "Comparative Performance of TCP and UDP Across Locations and Times"
    " in a Higher Education Network"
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
.hero h1 { font-size:28px; font-weight:800; letter-spacing:-.01em; margin:8px 0 12px; line-height:1.2; color:#fff; }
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
  .hero h1 { font-size:20px; }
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

def show_html(html, height):
  """Embed an animated card. st.iframe in newer Streamlit; components.html in older versions."""
  if hasattr(st, "iframe"):
    st.iframe(html, height="content")
  else:
    components.html(html, height=height)

# ------------------------------------------------------------------------------
# Ping average (used as --latency-ms for UDP runs, because iperf3 UDP has no latency)
# ------------------------------------------------------------------------------
PING_TIME = re.compile(r"time\s*[=<]\s*(\d+(?:\.\d+)?)\s*ms", re.I)   # "time=63ms" / "time<1ms" / "time=5.2 ms"
PING_FAIL = re.compile(r"timed out|unreachable|no answer|general failure|transmit failed", re.I)
PING_LOG = "ping_log.csv"

PING_TARGETS = "ping_targets.json"   # remembers the iPerf3 server IP used on each Wi-Fi

def parse_netsh(text):
  """Wi-Fi details from `netsh wlan show interfaces` (Windows, English output)."""
  def grab(key):
    m = re.search(rf"^\s*{key}\s*:\s*(.+?)\s*$", text, re.M | re.I)
    return m.group(1) if m else ""
  return {"ssid": grab("SSID"), "signal": grab("Signal"), "radio": grab("Radio type"), "band": grab("Band")}

def parse_route(text):
  """Default gateway + own IP from `route print -4 0.0.0.0` (numbers only, any Windows language)."""
  best = None
  for m in re.finditer(r"^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+)", text, re.M):
    gw, ip, metric = m.group(1), m.group(2), int(m.group(3))
    if best is None or metric < best[2]:
      best = (gw, ip, metric)
  return {"gateway": best[0], "local_ip": best[1]} if best else {}

def get_wifi_info():
  """What network is this computer on right now? Never raises."""
  info = {"ssid": "", "signal": "", "radio": "", "band": "", "gateway": "", "local_ip": ""}
  try:
    if os.name == "nt":
      kw = dict(capture_output=True, text=True, errors="ignore", timeout=6, creationflags=subprocess.CREATE_NO_WINDOW)
      info.update(parse_netsh(subprocess.run(["netsh", "wlan", "show", "interfaces"], **kw).stdout))
      info.update(parse_route(subprocess.run(["route", "print", "-4", "0.0.0.0"], **kw).stdout))
    else:  # Linux best effort
      kw = dict(capture_output=True, text=True, errors="ignore", timeout=6)
      if shutil.which("nmcli"):
        out = subprocess.run(["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"], **kw).stdout
        m = re.search(r"^yes:(.+)$", out, re.M)
        info["ssid"] = m.group(1) if m else ""
      if shutil.which("ip"):
        out = subprocess.run(["ip", "route", "get", "1.1.1.1"], **kw).stdout
        m = re.search(r"via (\d+\.\d+\.\d+\.\d+).* src (\d+\.\d+\.\d+\.\d+)", out)
        if m:
          info["gateway"], info["local_ip"] = m.group(1), m.group(2)
  except Exception:
    pass
  return info

def load_ping_targets():
  try:
    import json
    with open(PING_TARGETS, encoding="utf-8") as f:
      return json.load(f)
  except Exception:
    return {}

def save_ping_target(ssid, host, loc=""):
  try:
    import json
    t = load_ping_targets()
    t[f"{loc}||{ssid}"] = host
    if ssid:
      t[ssid] = host   # fallback: last IP used on this Wi-Fi
    with open(PING_TARGETS, "w", encoding="utf-8") as f:
      json.dump(t, f, indent=2)
  except Exception:
    pass

def latest_iperf_host():
  """iPerf3 server IP from the newest captures/*_iperf3.txt log (if any)."""
  try:
    import glob
    files = sorted(glob.glob(os.path.join("captures", "*_iperf3.txt")), key=os.path.getmtime)
    if files:
      with open(files[-1], encoding="utf-8", errors="ignore") as f:
        m = re.search(r"Connecting to host (\d+\.\d+\.\d+\.\d+)", f.read(4000))
        return m.group(1) if m else ""
  except Exception:
    pass
  return ""

def run_ping(host, count, on_progress=None):
  """Ping host `count` times (1 per second). Returns a dict of statistics in ms."""
  if os.name == "nt":
    cmd = ["ping", "-n", str(count), "-w", "1000", host]
    flags = subprocess.CREATE_NO_WINDOW
  else:
    cmd = ["ping", "-c", str(count), "-W", "1", host]
    flags = 0
  proc = subprocess.Popen(
      cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
      text=True, errors="ignore", creationflags=flags,
  )
  times, seen = [], 0
  try:
    for line in proc.stdout:
      m = PING_TIME.search(line)
      if m and "ttl" in line.lower():
        times.append(float(m.group(1)))
        seen += 1
      elif PING_FAIL.search(line):
        seen += 1
      if on_progress:
        on_progress(min(seen / count, 1.0))
    proc.wait(timeout=30)
  finally:
    if proc.poll() is None:
      proc.kill()
  if not times:
    raise RuntimeError(f"No reply from {host}. Check the IP, that the phone is in iPerf3 server mode and on the same Wi-Fi.")
  return {
      "sent": count, "replies": len(times), "loss_pct": round(100 * (count - len(times)) / count, 1),
      "min": min(times), "avg": statistics.mean(times), "max": max(times),
      "std": statistics.stdev(times) if len(times) > 1 else 0.0,
  }

# Local = tshark available (Wireshark installed). Cloud deployments hide capture tools.
IS_LOCAL = shutil.which("tshark") is not None

COLORS = {"Collage": "#34d399", "Library": "#38bdf8", "Cafeteria": "#9aa3b5"}
LOCATIONS = ["Collage", "Library", "Cafeteria"]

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

MIN_DURATION_S = 600   # report rule: runs shorter than 600 s are incomplete and excluded
n_excluded = 0
if df_main is not None and "duration_sec" in df_main.columns:
  _ok = pd.to_numeric(df_main["duration_sec"], errors="coerce") >= MIN_DURATION_S
  n_excluded = int((~_ok).sum())
  df_main = df_main[_ok].reset_index(drop=True)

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
    "<h1>Comparative Performance of TCP and UDP <em>Across Locations and Times in a Higher Education Network</em></h1>"
    f"<p>{n_runs} valid test runs across {n_locs} campus locations"
    + (f" ({n_excluded} incomplete run excluded)" if n_excluded == 1 else (f" ({n_excluded} incomplete runs excluded)" if n_excluded else ""))
    + f". Average throughput is "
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
@st.cache_data(show_spinner="Preparing PDF...")
def _pdf_bytes(kind, metric, csv_text, cond_col_name):
  """PDF/ZIP downloads are built once per data set and cached, so the dashboard stays fast."""
  import io as _io
  d_ = pd.read_csv(_io.StringIO(csv_text))
  ms = None if metric == "ALL" else [metric]
  if kind == "bars":
    return ac.analysis_pdf(d_, cond_col_name, ms)
  if kind == "time":
    return ac.time_analysis_pdf(d_, cond_col_name, ms)
  if kind == "full":
    return ac.full_analysis_pdf(d_, cond_col_name, ms)
  return ac.analysis_zip(d_, cond_col_name, ms)


tab0, tab1, tab2, tab_lt, tab3, tab4, tab5 = st.tabs([
    "Architecture & data collection",
    "Congestion timeline",
    "TCP vs UDP comparisons",
    "Locations & times",
    "Statistical t-test & summary",
    "Master & split datasets",
    "Live network capture",
])

# ------------------------------------------------------------------------------
# Planned data collection schedule (reference only)
# ------------------------------------------------------------------------------
# Same three time slots at every location, so locations can be compared fairly.
# One phone and laptop cannot be in three places at once, so each location is done on its own day: all three slots, morning to evening.
SLOTS = [  # (TCP window, UDP window, scheduled condition, label used in the file name)
    ("9:50 AM - 10:40 AM", "10:40 AM - 11:30 AM", "High", "Morning"),
    ("12:30 PM - 1:20 PM", "1:20 PM - 2:10 PM", "Medium", "Afternoon"),
    ("3:10 PM - 4:00 PM", "4:00 PM - 4:50 PM", "High", "Evening"),
]
SCHEDULE = [
    (tcp_w if proto == "TCP" else udp_w, loc, cond, proto, f"{proto}_{loc}_{tag}_Run1 - 5")
    for loc in ("Library", "Cafeteria", "Collage")   # one location per day, all three slots (morning to evening)
    for tcp_w, udp_w, cond, tag in SLOTS
    for proto in ("TCP", "UDP")
]

def schedule_df():
  """Planned schedule (reference). 'Detected' stays '(Auto-Detect)': the real condition of each run is
  detected automatically by pcap_metrics.py and is in the 'Master & split datasets' tab."""
  return pd.DataFrame(
      [{"Time Window": w, "Location": l, "Scheduled": c, "Detected": "(Auto-Detect)",
        "Protocol": p, "Task": "5 Runs", "File Naming (Example)": n}
       for w, l, c, p, n in SCHEDULE]
  )


# ------------------------------------------------------------------------------
# Progress tracker + location/time analysis helpers
# ------------------------------------------------------------------------------
RUNS_PER_SESSION = 5
SLOT_TIMES = {"Morning": "9:50-11:30", "Afternoon": "12:30-2:10", "Evening": "3:10-4:50"}
SLOT_ORDER = [t[3] for t in SLOTS]
SLOT_LABEL = {t: f"{t} ({SLOT_TIMES[t]})" for t in SLOT_ORDER}
PLAN_LOCS = ["Library", "Cafeteria", "Collage"]
RUN_FILE = re.compile(r"(TCP|UDP)_([A-Za-z]+)_(Morning|Afternoon|Evening|Night|Midday|High2|High|Medium|Med|Low)_Run(\d+)", re.I)
_TAG_NORM = {"morning": "Morning", "afternoon": "Afternoon", "midday": "Afternoon", "evening": "Evening", "night": "Night",
             "high": "Morning", "med": "Afternoon", "medium": "Afternoon", "high2": "Evening"}  # old names still accepted

def with_slots(df):
  """Copy of df with a 'slot' column (Morning / Afternoon / Evening) read from the file name,
  e.g. TCP_Library_Afternoon_Run3.pcapng -> Afternoon. Rows whose file name does not follow the naming get slot = None."""
  d = df.copy()
  files = d["file"].astype(str) if "file" in d.columns else pd.Series([""] * len(d), index=d.index)
  slots = []
  for f in files:
    m = RUN_FILE.search(os.path.basename(f))
    slots.append(_TAG_NORM.get(m.group(3).lower()) if m else None)
  d["slot"] = slots
  if "location" in d.columns:
    d["location"] = d["location"].astype(str).str.strip().str.title()
  return d

def progress_table(d):
  """(table, done, total, next_session) comparing results with the planned schedule."""
  rows, done, nxt, per_loc = [], 0, None, {}
  for loc in PLAN_LOCS:
    row = {"Location": loc}
    per_loc[loc] = 0
    for _, _, _, tag in SLOTS:
      for proto in ("TCP", "UDP"):
        sub_ = d[(d["location"] == loc) & (d["slot"] == tag) & (d["protocol"] == proto)] if len(d) else d
        if len(sub_) and "run" in sub_.columns and sub_["run"].notna().any():
          n = sub_["run"].nunique()
        else:
          n = len(sub_)
        n = int(n)
        capped = min(n, RUNS_PER_SESSION)
        done += capped
        per_loc[loc] += capped
        row[f"{tag} {proto}"] = ("✓ " if n >= RUNS_PER_SESSION else "") + f"{n}/{RUNS_PER_SESSION}"
        if nxt is None and n < RUNS_PER_SESSION:
          nxt = (loc, tag, SLOT_TIMES[tag], proto, n)
    rows.append(row)
  total = len(PLAN_LOCS) * len(SLOTS) * 2 * RUNS_PER_SESSION
  return pd.DataFrame(rows), done, total, nxt, per_loc

def render_progress(df):
  st.subheader("Data collection progress")
  if df is None or not len(df):
    st.info("No valid runs in results.csv yet.")
    return
  d = with_slots(df)
  if "protocol" not in d.columns or "location" not in d.columns:
    st.info("results.csv needs 'protocol' and 'location' columns to show progress.")
    return
  table, done, total, nxt, per_loc_n = progress_table(d)
  pct = done / total if total else 0.0
  st.progress(min(pct, 1.0), text=f"{done} of {total} planned runs collected ({pct * 100:.0f}%)")
  per_loc = st.columns(len(PLAN_LOCS) + 1)
  for i, loc in enumerate(PLAN_LOCS):
    per_loc[i].metric(loc, f"{per_loc_n[loc]}/{len(SLOTS) * 2 * RUNS_PER_SESSION}")
  per_loc[-1].metric("Remaining", total - done)
  if nxt:
    loc, name, t, proto, n = nxt
    st.info(f"Next session: **{loc}** · {name} ({t}) · **{proto}** · {n}/{RUNS_PER_SESSION} runs done")
  else:
    st.success("All planned sessions are complete.")
  st.dataframe(table, hide_index=True, **FULL)
  extra = len(d) - int(((d["location"].isin(PLAN_LOCS)) & d["slot"].notna()).sum())
  if extra:
    st.caption(
        f"{extra} run(s) are not counted: the location is not one of {', '.join(PLAN_LOCS)} or the file name does not follow"
        " PROTOCOL_Location_Slot_RunN (for example TCP_Library_Afternoon_Run3.pcapng)."
    )

def style_chart(ch):
  txt = "#e8ecf5"
  return (
      ch.configure(background="rgba(0,0,0,0)")
      .configure_axis(labelColor=txt, titleColor=txt, gridColor="rgba(255,255,255,0.10)",
                      domainColor="rgba(255,255,255,0.3)", tickColor="rgba(255,255,255,0.3)")
      .configure_legend(labelColor=txt, titleColor=txt)
      .configure_header(labelColor=txt, titleColor=txt)
      .configure_view(strokeWidth=0)
  )

def mean_ci_table(d, col, by):
  """mean, std, n and 95% CI of `col` for each group in `by`."""
  from scipy import stats as sps
  g = d.groupby(by)[col].agg(["mean", "std", "count"]).reset_index()
  def half(r):
    if r["count"] < 2 or pd.isna(r["std"]):
      return 0.0
    return float(sps.t.ppf(0.975, r["count"] - 1) * r["std"] / (r["count"] ** 0.5))
  g["ci95"] = g.apply(half, axis=1)
  g["lo"], g["hi"] = (g["mean"] - g["ci95"]).clip(lower=0), g["mean"] + g["ci95"]   # these metrics are never negative
  return g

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
      "<li><code>capture_runs.py</code> runs each test</li><li>iPerf3 CLI generates TCP/UDP load</li>"
      "<li>dumpcap records the traffic; ping measures latency</li><li>Output: .pcapng + ping average</li></ul></div>"
      '<div class="kpi"><div class="tag">Server node</div><h4>Android phone</h4><ul>'
      "<li>iPerf3 app as server</li><li>TCP/UDP receiver</li>"
      "<li>Shows UDP jitter and loss on screen</li><li>Output: screen data (entered manually)</li></ul></div>"
      '<div class="kpi"><div class="tag">Outputs</div><h4>Data processing</h4><ul>'
      "<li><code>pcap_metrics.py</code>: metrics + Low/Medium/High</li><li>results.csv: final metrics table</li>"
      "<li><code>stats_plots.py</code>: Welch t-test, summary.csv, charts</li></ul></div>"
      "</div>",
      unsafe_allow_html=True,
  )

  st.markdown(
      '<div class="panel"><div class="head"><div><div class="eyebrow">Pipeline</div>'
      "<h3>How a test becomes a chart</h3></div></div>"
      '<ol class="steps">'
      "<li>Run <code>capture_runs.py</code>: iPerf3 on the laptop sends TCP/UDP to the Android server while dumpcap records a .pcapng.</li>"
      "<li>Read jitter and packet loss from the iPerf3 app screen and keep them as manual input.</li>"
      "<li><code>pcap_metrics.py</code> combines the capture and the manual input into one row of metrics.</li>"
      "<li>The row is appended to <code>results.csv</code>.</li>"
      "<li><code>stats_plots.py</code> builds the summary, Welch's t-test and the charts shown in this dashboard.</li>"
      "</ol></div>",
      unsafe_allow_html=True,
  )

  st.subheader("Planned data collection schedule")
  st.caption(
      "Table 1: Planned time window, location, scheduled network condition, protocol and file naming"
      " for each test session (reference). Every location uses the same four time slots; each location is tested on its own day, from morning to evening. 'Detected' is decided automatically by pcap_metrics.py for each run"
      " (see 'Master & split datasets')."
  )
  st.dataframe(schedule_df(), hide_index=True, **FULL)

  render_progress(df_main)

  if ADMIN:  # admin only; visitors do not see this section
    st.subheader("Quick launch")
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
      # Streamlit Cloud runs on a remote server, so it cannot open programs on your PC.
      # Instead, give a tiny launcher that you run on your own laptop.
      st.info(
          "This app is running on Streamlit Cloud (a remote server), which cannot open"
          " programs on your laptop. Download the launcher below, then double-click it on"
          " your Windows laptop to open Wireshark and Command Prompt in your FYP folder."
      )
      fyp_path = st.text_input(
          "FYP folder on your laptop", value=r"%USERPROFILE%\Desktop\FYP", key="fyp_path_cloud"
      )
      bat = "\r\n".join([
          "@echo off",
          f'set "FYP={fyp_path}"',
          'start "FYP" /d "%FYP%" cmd /k',
          'if exist "C:\\Program Files\\Wireshark\\Wireshark.exe" (',
          '  start "" "C:\\Program Files\\Wireshark\\Wireshark.exe"',
          ') else if exist "C:\\Program Files (x86)\\Wireshark\\Wireshark.exe" (',
          '  start "" "C:\\Program Files (x86)\\Wireshark\\Wireshark.exe"',
          ") else (",
          '  start "" wireshark',
          ")",
      ])
      st.download_button(
          "Download launcher (open_fyp_tools.bat)",
          data=bat.encode("utf-8"),
          file_name="open_fyp_tools.bat",
          mime="application/octet-stream",
      )

    # ---- UDP latency = ping average to the iPerf3 server (on the Wi-Fi in use right now) ----
    st.subheader("UDP latency (ping average)")
    st.caption(
        "iperf3 UDP does not report latency, so measure it with ping to the iPerf3 server"
        " (the phone). Run it right after a capture, on the same Wi-Fi, and use the average as"
        " --latency-ms in pcap_metrics.py. Use 60 pings or more: short tests vary a lot on campus Wi-Fi."
    )
    wifi = get_wifi_info()
    wc1, wc2 = st.columns([5, 1], **({"vertical_alignment": "center"} if _v >= (1, 36) else {}))
    if wifi["ssid"]:
      extra = " · ".join(x for x in (f"{wifi['radio']} {wifi['band']}".strip(), f"signal {wifi['signal']}" if wifi["signal"] else "") if x)
      wc1.info(
          f"Wi-Fi in use now: **{wifi['ssid']}**" + (f" ({extra})" if extra else "")
          + f" · your IP `{wifi['local_ip'] or '-'}` · router `{wifi['gateway'] or '-'}`"
      )
    else:
      wc1.warning("No Wi-Fi detected on this computer. Connect to the Wi-Fi you are testing, then refresh.")
    wc2.button("Refresh Wi-Fi", key="wifi_refresh", **FULL)   # any click re-reads the current network

    lc1, lc2 = st.columns([1, 1])
    loc_pick = lc1.selectbox("Location", ["Collage", "Library", "Cafeteria", "Other..."], key="ping_loc")
    if loc_pick == "Other...":
      loc_name = lc2.text_input("Location name", key="ping_loc_other").strip()
    else:
      loc_name = loc_pick
      lc2.caption("The phone's IP is remembered per location + Wi-Fi, so it refills when you switch location.")

    mode = st.radio("Ping target", ["iPerf3 server (phone)", "Router (default gateway)"],
                    horizontal=True, key="ping_mode")
    col_kw = {"vertical_alignment": "bottom"} if _v >= (1, 36) else {}
    pc1, pc2, pc3 = st.columns([2, 1, 1.3], **col_kw)
    if mode.startswith("iPerf3"):
      _t = load_ping_targets()
      remembered = _t.get(f"{loc_name}||{wifi['ssid']}", "") or (_t.get(wifi["ssid"], "") if wifi["ssid"] else "")
      default_ip = remembered or latest_iperf_host()
      # key includes the Wi-Fi name, so the box refills when you move to another Wi-Fi
      ping_host = pc1.text_input("iPerf3 server IP (phone)", value=default_ip, key=f"ping_host::{loc_name}::{wifi['ssid']}",
                                 help="Open the iPerf3 app on the phone: it shows its IP on this Wi-Fi. It can differ at each location.")
      if ping_host and wifi["local_ip"] and ping_host.strip().split(".")[:2] != wifi["local_ip"].split(".")[:2]:
        st.warning(
            f"{ping_host} looks like a different network from this computer ({wifi['local_ip']}). The phone's IP changes with the Wi-Fi:"
            " check the IP shown in the iPerf3 app (campus networks are large, so only the first two numbers are compared)."
        )
    else:
      ping_host = pc1.text_input("Router IP", value=wifi["gateway"], key=f"ping_gw::{wifi['ssid']}", disabled=True)
      st.caption("A router ping only measures laptop to router. For UDP latency the phone (iPerf3 server) is the correct target.")
    ping_n = pc2.number_input("Pings", min_value=10, max_value=300, value=60, step=10, key="ping_n")
    ping_go = pc3.button("Run ping test", type="primary", key="ping_go", **FULL)

    if "ping_history" not in st.session_state:
      st.session_state["ping_history"] = []

    if ping_go:
      host = (ping_host or "").strip()
      if not loc_name:
        st.error("Enter the location name first.")
      elif not host:
        st.error("Enter the iPerf3 server IP first.")
      elif not re.fullmatch(r"[A-Za-z0-9.\-]{1,253}", host):
        st.error("Enter a valid IP address or host name.")
      elif shutil.which("ping") is None:
        st.error("The 'ping' command is not available on this machine.")
      else:
        wifi_now = get_wifi_info()   # re-read: record the network used at the moment of the test
        bar = st.progress(0.0, text=f"Pinging {host} ...")
        try:
          r = run_ping(host, int(ping_n),
                       lambda f: bar.progress(f, text=f"Pinging {host} ... {int(f * 100)}%"))
          now = datetime.now()
          row = {
              "Date": now.strftime("%d/%m/%Y"), "Time": now.strftime("%H:%M:%S"),
              "Location": loc_name, "Wi-Fi": wifi_now["ssid"] or "-", "Signal": wifi_now["signal"] or "-",
              "Target": "phone" if mode.startswith("iPerf3") else "router", "Server": host,
              "Pings": r["sent"], "Replies": r["replies"], "Loss (%)": r["loss_pct"],
              "Min (ms)": round(r["min"], 1), "Avg (ms)": round(r["avg"], 1),
              "Max (ms)": round(r["max"], 1), "Std (ms)": round(r["std"], 1),
          }
          st.session_state["ping_history"].append(row)
          if mode.startswith("iPerf3"):
            save_ping_target(wifi_now["ssid"], host, loc_name)
          try:  # keep a permanent record next to the dashboard (useful as evidence)
            new_row = pd.DataFrame([row])
            if os.path.exists(PING_LOG):
              new_row = pd.concat([pd.read_csv(PING_LOG), new_row], ignore_index=True)
            new_row.to_csv(PING_LOG, index=False)
          except Exception:
            pass
        except Exception as e:
          st.error(str(e))
        finally:
          bar.empty()

    # latest ping per location (from the saved log, so it survives restarts)
    try:
      if os.path.exists(PING_LOG):
        _log = pd.read_csv(PING_LOG)
        if "Location" not in _log.columns:
          _log.insert(2, "Location", "-")
        _log = _log[_log["Target"] == "phone"]
        if len(_log):
          _last = _log.groupby("Location", sort=False).tail(1)[["Location", "Date", "Time", "Wi-Fi", "Server", "Pings", "Avg (ms)", "Std (ms)", "Loss (%)"]]
          with st.expander("Latest latency per location (use the matching value for each location)"):
            st.dataframe(_last, hide_index=True, **FULL)
    except Exception:
      pass

    hist = st.session_state["ping_history"]
    if hist:
      last = hist[-1]
      pm1, pm2, pm3, pm4, pm5 = st.columns(5)
      pm1.metric("Average", f"{last['Avg (ms)']} ms")
      pm2.metric("Min", f"{last['Min (ms)']} ms")
      pm3.metric("Max", f"{last['Max (ms)']} ms")
      pm4.metric("Std dev", f"{last['Std (ms)']} ms")
      pm5.metric("Packet loss", f"{last['Loss (%)']} %")
      st.markdown("Use this value for UDP runs (copy into the command):")
      st.code(f"--latency-ms {last['Avg (ms)']}", language="text")
      if last["Target"] == "router":
        st.warning("This is a router ping. Use the phone (iPerf3 server) as the target for UDP latency.")
      if last["Pings"] < 60:
        st.warning("Fewer than 60 pings: the average may not be stable. Run again with 60 or more.")
      if last["Loss (%)"] > 0:
        st.warning(f"{last['Loss (%)']}% of the pings got no reply, so the Wi-Fi was unstable during this test.")
      st.caption(
          f"Measured {last['Date']} {last['Time']} at {last['Location']} on Wi-Fi '{last['Wi-Fi']}' to {last['Server']}. This is a reference value"
          " measured after the capture, not a per-run measurement. State this in the report. All tests are also saved in ping_log.csv."
      )
      st.dataframe(pd.DataFrame(hist), hide_index=True, **FULL)
      st.download_button(
          "Download ping log (ping_log.csv)",
          data=pd.DataFrame(hist).to_csv(index=False).encode("utf-8"),
          file_name="ping_log.csv", mime="text/csv", key="ping_dl",
      )

with tab1:
  st.subheader("Campus network congestion timeline")
  shown = False
  if ac is not None and df_main is not None and cond_col in df_main.columns:
    present = df_main["location"].astype(str).str.strip().unique().tolist()
    locs_present = [l for l in LOCATIONS if l in present] + sorted(l for l in present if l not in LOCATIONS)
    busiest = df_main["location"].astype(str).str.strip().value_counts().idxmax()  # most runs first
    sel_loc = st.radio("Location", locs_present, index=locs_present.index(busiest),
                       horizontal=True, key="tl_loc")
    try:
      show_html(ac.line_card(df_main, cond_col, sel_loc), 540)
      shown = True
    except Exception as e:
      st.warning(f"Animated chart unavailable: {e}")
  timeline_path = os.path.join("charts", "timeline_congestion_profile.png")
  if os.path.exists(timeline_path):
    with st.expander("Static chart (for the report)", expanded=not shown):
      st.image(timeline_path, **FULL)
  elif not shown:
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
  animated_ok = False
  if ac is not None and df_main is not None and cond_col in df_main.columns:
    metric_keys = {t: f.replace(".png", "") for t, f in metric_charts.items()}
    pick = st.radio("Metric", list(metric_keys), horizontal=True, key="bar_metric", help=ac.metric_help_text())
    try:
      show_html(ac.bar_card(df_main, cond_col, metric_keys[pick]), 520)
      animated_ok = True
      with st.expander("Static chart and quick analysis (for the report)", expanded=True):
        _sp = os.path.join("charts", metric_keys[pick] + ".png")
        if os.path.exists(_sp):
          _g1, _g2, _g3 = st.columns([1, 3, 1])
          _g2.image(_sp, **FULL)
        else:
          st.caption("No static chart yet. Click 'Generate all charts & t-tests' in the sidebar.")
        try:
          st.markdown(ac.bar_analysis(df_main, cond_col, metric_keys[pick]))
        except Exception as e:
          st.caption(f"Analysis unavailable: {e}")
        try:
          dl1, dl2 = st.columns(2)
          dl1.download_button("Download chart + analysis (PDF)", data=_pdf_bytes("bars", metric_keys[pick], df_main.to_csv(index=False), cond_col),
                              file_name=f"analysis_{metric_keys[pick]}.pdf", mime="application/pdf", key="dl_pdf_one")
          dl2.download_button("Download all 5 metrics (PDF)", data=_pdf_bytes("bars", "ALL", df_main.to_csv(index=False), cond_col),
                              file_name="analysis_tcp_vs_udp_all_metrics.pdf", mime="application/pdf", key="dl_pdf_all")
        except Exception as e:
          st.caption(f"PDF export unavailable: {e}")
    except Exception as e:
      st.warning(f"Animated chart unavailable: {e}")

  found = False
  cols_static = None
  for idx, (title, filename) in enumerate(metric_charts.items() if not animated_ok else []):
    img_path = os.path.join("charts", filename)
    if os.path.exists(img_path):
      if not found:
        found = True
        holder = st.expander("Static charts (for the report)", expanded=not animated_ok)
        with holder:
          cols_static = st.columns(2)
      with cols_static[idx % 2]:
        st.markdown(f"**{title}**")
        st.image(img_path, **FULL)
  if not found and not animated_ok:
    st.info("No comparison charts generated yet.")

with tab_lt:
  st.subheader("Locations and times")
  METRIC_LABELS = {
      "throughput_mbps": "Throughput (Mbps)", "latency_ms": "Latency (ms)", "jitter_ms": "Jitter (ms)",
      "packet_loss_pct": "Packet loss (%)", "retransmissions": "Retransmissions (count)",
  }
  if not n_runs:
    st.info("No valid runs in results.csv yet.")
  elif alt is None:
    st.warning("The 'altair' package is needed for these charts (pip install altair).")
  else:
    dd = with_slots(df_main)
    avail = {lab: c for c, lab in METRIC_LABELS.items() if c in dd.columns and pd.to_numeric(dd[c], errors="coerce").notna().any()}
    mlabel = st.selectbox("Metric", list(avail), key="lt_metric", help=(ac.metric_help_text() if ac is not None else None))
    col = avail[mlabel]
    dd[col] = pd.to_numeric(dd[col], errors="coerce")
    dd = dd[dd[col].notna()]
    loc_order = [l for l in PLAN_LOCS if l in set(dd["location"])] + sorted(set(dd["location"]) - set(PLAN_LOCS))
    proto_scale = alt.Scale(domain=["TCP", "UDP"], range=["#f87171", "#38bdf8"])

    # ---- 1) compare locations ----
    st.markdown("#### Compare locations")
    st.caption(
        "Mean per location and protocol with the 95% confidence interval. All runs are used, whatever the time slot."
        " Note: iPerf3 targets 10 Mbps, so throughput stays close to 10 Mbps everywhere; latency, jitter and packet loss show"
        " the differences between locations more clearly."
    )
    g = mean_ci_table(dd, col, ["location", "protocol"])
    base = alt.Chart(g)
    bars = base.mark_bar().encode(
        x=alt.X("protocol:N", title=None, axis=alt.Axis(labels=False, ticks=False)),
        y=alt.Y("mean:Q", title=mlabel),
        color=alt.Color("protocol:N", scale=proto_scale, title="Protocol"),
        tooltip=["location", "protocol", alt.Tooltip("mean:Q", format=".2f"), alt.Tooltip("ci95:Q", format=".2f"), "count"],
    )
    err = base.mark_rule(color="#ffffff").encode(x="protocol:N", y="lo:Q", y2="hi:Q")
    chart = alt.layer(bars, err).properties(width=170, height=300).facet(column=alt.Column("location:N", sort=loc_order, title=None)).properties(spacing=24)
    st.altair_chart(style_chart(chart), theme=None, **FULL)
    show = g.rename(columns={"location": "Location", "protocol": "Protocol", "mean": "Mean", "std": "Std", "count": "n", "ci95": "95% CI (±)"})
    st.dataframe(show[["Location", "Protocol", "Mean", "Std", "n", "95% CI (±)"]].round(3), hide_index=True, **FULL)

    with st.expander("Are the locations significantly different? (one-way ANOVA per protocol)"):
      try:
        from scipy import stats as sps
        arows = []
        for proto in ("TCP", "UDP"):
          groups = {l: x[col].values for l, x in dd[dd["protocol"] == proto].groupby("location") if len(x) >= 2}
          if len(groups) >= 2:
            f, p = sps.f_oneway(*groups.values())
            arows.append({"Protocol": proto, "Locations": ", ".join(groups), "F": round(float(f), 3),
                          "p-value": round(float(p), 4), "Significant (p<0.05)": bool(p < 0.05)})
        if arows:
          st.dataframe(pd.DataFrame(arows), hide_index=True, **FULL)
          st.caption("Each location is measured on its own day, so a difference reflects location and day together.")
        else:
          st.info("Need at least 2 runs in at least 2 locations for the same protocol.")
      except Exception as e:
        st.info(f"ANOVA unavailable: {e}")

    # ---- 2) time of day ----
    st.markdown("#### Compare times of day")
    st.caption("Every run is plotted at its real clock time. Shaded bands are the planned time slots; ticks are every 30 minutes. "
               "Hover a point for the date, time, run and condition.")
    tdd = dd[dd["slot"].isin(SLOT_ORDER)].copy()
    if tdd.empty:
      st.info("No runs with file names in the format PROTOCOL_Location_Slot_RunN yet, so the time slot is unknown.")
    else:
      pick_p = st.radio("Protocol", ["TCP", "UDP"], horizontal=True, key="lt_proto")
      tdd = tdd[tdd["protocol"] == pick_p]
      tdd["clock"] = pd.to_datetime("2000-01-01 " + tdd["time"].astype(str).str.strip(), errors="coerce")
      tdd = tdd.dropna(subset=["clock"]).sort_values("clock")
      if tdd.empty:
        st.info(f"No {pick_p} runs with a valid time yet.")
      else:
        def _t(h, m): return pd.Timestamp(f"2000-01-01 {h:02d}:{m:02d}")
        win = {"Morning": (_t(9, 50), _t(11, 30)), "Afternoon": (_t(12, 30), _t(14, 10)), "Evening": (_t(15, 10), _t(16, 50))}
        bands = pd.DataFrame([{"start": a_, "end": b_, "mid": a_ + (b_ - a_) / 2, "label": f"{k} {SLOT_TIMES[k]}"} for k, (a_, b_) in win.items()])
        lo = min(tdd["clock"].min(), bands["start"].min()) - pd.Timedelta(minutes=15)
        hi = max(tdd["clock"].max(), bands["end"].max()) + pd.Timedelta(minutes=15)
        dom = alt.Scale(domain=[alt.DateTime(year=2000, month=1, date=1, hours=lo.hour, minutes=lo.minute),
                                alt.DateTime(year=2000, month=1, date=1, hours=hi.hour, minutes=hi.minute)])
        loc_scale = alt.Scale(domain=list(COLORS), range=list(COLORS.values()))
        _t0 = lo.ceil("30min")
        ticks30 = [alt.DateTime(year=2000, month=1, date=1, hours=x.hour, minutes=x.minute) for x in pd.date_range(_t0, hi, freq="30min")]
        rect = alt.Chart(bands).mark_rect(opacity=0.13, color="#c9c9e8").encode(x=alt.X("start:T", scale=dom), x2="end:T")
        lab = alt.Chart(bands).mark_text(baseline="top", dy=4, fontSize=11, color="#e6e6f5").encode(x=alt.X("mid:T", scale=dom), text="label:N", y=alt.value(0))
        tdd["Time"] = tdd["clock"].dt.strftime("%H:%M")
        tt = [alt.Tooltip("location:N"), alt.Tooltip("date:N", title="Date"), alt.Tooltip("Time:N"), alt.Tooltip("run:Q", title="Run"),
              alt.Tooltip(f"{col}:Q", title=mlabel, format=".3f"), alt.Tooltip(f"{cond_col}:N", title="Condition")]
        tdd["level"] = tdd[cond_col].map({"Low": 0, "Medium": 1, "High": 2})
        cond_scale = alt.Scale(domain=["Low", "Medium", "High"], range=["#34d399", "#fbbf24", "#ef4444"])
        xax = alt.X("clock:T", scale=dom, title="Time of day (HH:MM)", axis=alt.Axis(format="%H:%M", labelAngle=-45, values=ticks30))
        lines = alt.Chart(tdd).mark_line(strokeWidth=2).encode(
            x=xax, y=alt.Y(f"{col}:Q", title=mlabel, scale=alt.Scale(zero=False)),
            color=alt.Color("location:N", scale=loc_scale, title="Location"), order="clock:T")
        pts = alt.Chart(tdd).mark_point(filled=True, stroke="#14142b", strokeWidth=1).encode(
            x=xax, y=alt.Y(f"{col}:Q", scale=alt.Scale(zero=False)),
            fill=alt.Fill(f"{cond_col}:N", scale=cond_scale, title="Congestion"),
            size=alt.Size("level:Q", scale=alt.Scale(domain=[0, 2], range=[70, 260]), legend=None), tooltip=tt)
        st.altair_chart(style_chart(alt.layer(rect, lines, pts, lab).resolve_scale(fill="independent", color="independent").properties(height=380)), theme=None, **FULL)
        st.markdown("##### Congestion level over time")
        st.caption("Low is at the bottom and High at the top, so a spike up means High congestion at that time. Each panel is one location.")
        _locs = sorted(tdd["location"].unique(), key=lambda x: (x not in PLAN_LOCS, PLAN_LOCS.index(x) if x in PLAN_LOCS else 0))
        _panels = []
        for _i, _l in enumerate(_locs):
          _g = tdd[tdd["location"] == _l]
          _last = _i == len(_locs) - 1
          _x = alt.X("clock:T", scale=dom, title=("Time of day (HH:MM)" if _last else None),
                     axis=alt.Axis(format="%H:%M", labelAngle=-45, values=ticks30, labels=_last, ticks=_last))
          _y = alt.Y("level:Q", scale=alt.Scale(domain=[-0.4, 2.4]), title=None,
                     axis=alt.Axis(values=[0, 1, 2], labelExpr="datum.value == 0 ? 'Low' : datum.value == 1 ? 'Medium' : 'High'"))
          _ln = alt.Chart(_g).mark_line(color="#e6e6f5", opacity=0.6, strokeWidth=1.6).encode(x=_x, y=_y, order="clock:T")
          _pt = alt.Chart(_g).mark_point(filled=True, stroke="#14142b", strokeWidth=1).encode(
              x=_x, y=_y, fill=alt.Fill(f"{cond_col}:N", scale=cond_scale, title="Congestion", legend=(alt.Legend() if _i == 0 else None)),
              size=alt.Size("level:Q", scale=alt.Scale(domain=[0, 2], range=[70, 260]), legend=None), tooltip=tt)
          _panels.append(alt.layer(rect, _ln, _pt).properties(height=90, title=alt.TitleParams(_l, anchor="start", fontSize=12, color="#e6e6f5")))
        st.altair_chart(style_chart(alt.vconcat(*_panels).resolve_scale(x="shared", fill="shared")), theme=None, **FULL)
        # mean per planned window (TCP and UDP have their own window inside each slot)
        rows = []
        for tcp_w, udp_w, _, tag in SLOTS:
          g = tdd[tdd["slot"] == tag]
          row = {"Planned window": f"{tag} ({tcp_w if pick_p == 'TCP' else udp_w})"}
          for l_ in sorted(tdd["location"].unique(), key=lambda x: (x not in PLAN_LOCS, PLAN_LOCS.index(x) if x in PLAN_LOCS else 0)):
            v = g[g["location"] == l_][col]
            row[l_] = f"{v.mean():.3f} (n={len(v)})" if len(v) else "-"
          rows.append(row)
        st.dataframe(pd.DataFrame(rows), hide_index=True, **FULL)
        with st.expander("Analysis of this time chart (TCP and UDP)", expanded=True):
          try:
            st.markdown(ac.time_analysis(df_main, cond_col, col))
          except Exception as e:
            st.caption(f"Analysis unavailable: {e}")
        try:
          _csv = df_main.to_csv(index=False)
          st.markdown("**Download the time analysis (PDF)**")
          _b1, _b2 = st.columns(2)
          _b1.download_button("This metric (PDF)", data=_pdf_bytes("time", col, _csv, cond_col),
                              file_name=f"time_analysis_{col}.pdf", mime="application/pdf", key="dl_time_one")
          _b2.download_button("All 5 metrics, one PDF", data=_pdf_bytes("time", "ALL", _csv, cond_col),
                              file_name="time_analysis_all_metrics.pdf", mime="application/pdf", key="dl_time_all")
          _b3, _b4 = st.columns(2)
          _b3.download_button("Everything in ONE PDF (charts + time analysis)", data=_pdf_bytes("full", "ALL", _csv, cond_col),
                              file_name="tcp_udp_full_analysis.pdf", mime="application/pdf", key="dl_full")
          _b4.download_button("All as SEPARATE PDFs (ZIP)", data=_pdf_bytes("zip", "ALL", _csv, cond_col),
                              file_name="tcp_udp_analysis_separate_pdfs.zip", mime="application/zip", key="dl_zip")
        except Exception as e:
          st.caption(f"PDF export unavailable: {e}")
        with st.expander("Run-by-run times"):
          show = tdd[["location", "slot", "date", "Time", "run", col, cond_col]].rename(columns={"slot": "Slot", "date": "Date", "run": "Run", col: mlabel, cond_col: "Condition"})
          st.dataframe(show.sort_values(["location", "Date", "Time"]), hide_index=True, **FULL)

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
