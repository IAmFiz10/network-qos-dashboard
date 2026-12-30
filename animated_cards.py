#!/usr/bin/env python3
"""
animated_cards.py - animated line card + animated bar card for the dashboard.

Entrance animation copied from the two reference videos:
  * line card : card opens from a thin vertical pill, end dot + dashed drop line
                pop in, the curve draws left->right, the big number counts up.
  * bar card  : card reveals from the bottom, bars grow up one by one,
                value labels and axis labels fade in.
Unlike the videos there is NO exit animation: when the entrance finishes the
card simply stays in its final state. (A small "Replay" link is provided.)

Usage in Streamlit:
    import streamlit.components.v1 as components
    import animated_cards as ac
    components.html(ac.line_card(df, "detected_condition", "Collage"), height=440)
    components.html(ac.bar_card(df, "detected_condition", "throughput_mbps"), height=440)

Standalone test (writes line_card.html and bar_card.html):
    python animated_cards.py results.csv Collage
"""
import html
import re
import json
import math
import sys
import numpy as np
import pandas as pd

ORDER = ["Low", "Medium", "High"]
# planned time slots (minutes after midnight): start, end, label
SLOT_WINDOWS = {"Morning": (590, 690, "9:50-11:30 AM"), "Afternoon": (750, 850, "12:30-2:10 PM"), "Evening": (910, 1010, "3:10-4:50 PM")}
COND_COLORS = {"Low": "#2ca02c", "Medium": "#ff7f0e", "High": "#d62728"}
METRICS = {"throughput_mbps": ("Throughput", "Mbps", 2),
           "latency_ms": ("Latency", "ms", 1),
           "jitter_ms": ("Jitter", "ms", 2),
           "packet_loss_pct": ("Packet loss", "%", 3),
           "retransmissions": ("Retransmissions", "count", 0)}


# ------------------------------------------------------------------ data helpers
def _prep(df, col_name):
    d = df.copy()
    d["datetime"] = pd.to_datetime(d["date"].astype(str) + " " + d["time"].astype(str),
                                   format="mixed", dayfirst=True)
    d["minute"] = d["datetime"].dt.hour * 60 + d["datetime"].dt.minute   # time of day only
    d["location"] = d["location"].astype(str).str.strip()
    d[col_name] = d[col_name].astype(str).str.strip().str.title()
    d["protocol"] = d["protocol"].astype(str).str.strip().str.upper()
    for m in METRICS:
        if m in d.columns:
            d[m] = pd.to_numeric(d[m], errors="coerce")
    return d


def _nice_step(raw):
    if raw <= 0:
        return 1.0
    exp = math.floor(math.log10(raw))
    f = raw / 10 ** exp
    nf = 1 if f <= 1 else 2 if f <= 2 else 2.5 if f <= 2.5 else 5 if f <= 5 else 10
    return nf * 10 ** exp


def _ticks(lo, hi, n=4, zero_based=False):
    if zero_based:
        lo = 0.0
    if hi == lo:
        hi = lo + 1
    step = _nice_step((hi - lo) / n)
    t0 = math.floor(lo / step + 1e-9) * step
    t1 = math.ceil(hi / step - 1e-9) * step
    out, v = [], t0
    while v <= t1 + step * 1e-6:
        out.append(round(v, 10))
        v += step
    return out


def _fmt(v, decimals):
    s = f"{v:,.{decimals}f}"
    return s.replace(",", " ") if decimals == 0 else s


def _monotone_path(pts):
    """Smooth curve through points without overshoot (Fritsch-Carlson)."""
    n = len(pts)
    if n == 1:
        return f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [(d[i - 1] + d[i]) / 2 if d[i - 1] * d[i] > 0 else 0.0 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            t = 3 / math.sqrt(s)
            m[i], m[i + 1] = t * a * d[i], t * b * d[i]
    path = f"M{xs[0]:.1f},{ys[0]:.1f}"
    for i in range(n - 1):
        c1 = (xs[i] + h[i] / 3, ys[i] + m[i] * h[i] / 3)
        c2 = (xs[i + 1] - h[i] / 3, ys[i + 1] - m[i + 1] * h[i] / 3)
        path += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {xs[i + 1]:.1f},{ys[i + 1]:.1f}"
    return path


_BASE_CSS = """
*{box-sizing:border-box;margin:0}
html,body{background:transparent;font-family:Inter,'Segoe UI',system-ui,-apple-system,sans-serif;color:#14142b}
.wrap{max-width:780px;margin:0 auto;padding:6px 2px 4px}
.card{position:relative;border-radius:26px;padding:26px 30px 22px}
.card:not(.play){visibility:hidden}
.replay{display:block;margin:8px 6px 0 auto;background:none;border:0;color:#9a9ab5;font-size:12px;cursor:pointer}
.replay:hover{color:#6a6a8a}
svg{display:block;width:100%;height:auto;overflow:visible}
.tick{font-size:11px;fill:#8d8da8}
.tick.last{fill:#14142b;font-weight:600}
@media (prefers-reduced-motion:reduce){*{animation-duration:.01s!important;animation-delay:0s!important}}
"""

_REPLAY_JS = """
<script>
(function(){
  var card=document.getElementById('card');
  var num=document.getElementById('num');
  function count(){
    if(!num) return;
    var target=parseFloat(num.dataset.value), dec=parseInt(num.dataset.dec,10)||0;
    var start=null, delay=num.dataset.delay?parseFloat(num.dataset.delay):350, dur=1100;
    function fmt(v){var s=v.toFixed(dec); if(dec===0){s=s.replace(/\\B(?=(\\d{3})+(?!\\d))/g,' ');} return s;}
    num.textContent=fmt(0);
    function step(ts){
      if(start===null) start=ts;
      var t=(ts-start-delay)/dur;
      if(t<0){requestAnimationFrame(step);return;}
      t=Math.min(t,1); var e=1-Math.pow(1-t,3);
      num.textContent=fmt(target*e);
      if(t<1) requestAnimationFrame(step); else num.textContent=fmt(target);
    }
    requestAnimationFrame(step);
  }
  function play(){card.classList.remove('play'); void card.offsetWidth; card.classList.add('play'); count();}
  document.getElementById('replay').addEventListener('click',play);
  var started=false;
  function startOnce(){ if(!started){started=true; play();} }
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){
      es.forEach(function(e){ if(e.isIntersecting){ startOnce(); io.disconnect(); } });
    },{threshold:0.25});
    io.observe(card);
  } else { startOnce(); }
})();
</script>
"""


# ------------------------------------------------------------------ LINE CARD
def line_card(df, col_name="detected_condition", location="Collage",
              metric="throughput_mbps", show_points=True):
    name, unit, dec = METRICS[metric]
    d = _prep(df, col_name)
    d = d[(d["location"].str.lower() == location.lower()) & d[col_name].isin(ORDER)].dropna(subset=[metric])
    d = d.sort_values(["minute", "protocol", "run"]).reset_index(drop=True)
    if d.empty:
        raise ValueError(f"No valid rows for location '{location}'")

    W, H = 720, 300
    L, R, T, B = 52, 700, 24, 254          # plot box
    ymin, ymax = d[metric].min(), d[metric].max()
    pad = (ymax - ymin) * 0.12 or abs(ymax) * 0.05 or 0.5
    yt = _ticks(ymin - pad, ymax + pad, 3, zero_based=(ymin >= 0 and ymin < (ymax - ymin) * 0.4))
    y0, y1 = yt[0], yt[-1]
    xmin, xmax = d["minute"].min() - 20, d["minute"].max() + 20
    if xmax - xmin < 120:
        mid = (xmin + xmax) / 2
        xmin, xmax = mid - 60, mid + 60
    sx = lambda m: L + (m - xmin) / (xmax - xmin) * (R - L)
    sy = lambda v: B - (v - y0) / (y1 - y0) * (B - T)

    # strictly increasing x so the smooth curve is defined
    xs = []
    for m in d["minute"]:
        x = sx(m)
        xs.append(x if not xs or x > xs[-1] + 0.3 else xs[-1] + 0.3)
    pts = [(x, sy(v)) for x, v in zip(xs, d[metric])]
    path = _monotone_path(pts)

    grid = "".join(
        f'<line x1="{L}" x2="{R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="#b9b9d8" stroke-dasharray="3 5" stroke-width="1"/>'
        f'<text class="tick" x="{L - 12}" y="{sy(v) + 4:.1f}" text-anchor="end">{_fmt(v, 1 if (y1 - y0) < 8 else 0)}</text>'
        for v in yt)

    span_h = (xmax - xmin) / 60
    lab_step = 30 if span_h <= 5 else (60 if span_h <= 10 else 120)      # minutes between written labels
    xl = ""
    t0 = int(math.ceil(xmin / 30.0) * 30)
    for m in range(t0, int(xmax) + 1, 30):                               # small tick every 30 minutes
        major = (m % lab_step == 0)
        xl += (f'<line x1="{sx(m):.1f}" x2="{sx(m):.1f}" y1="{B}" y2="{B + (7 if major else 4)}" stroke="#9a9ac0" stroke-width="1"/>')
        if major:
            xl += f'<text class="tick" x="{sx(m):.1f}" y="{B + 22}" text-anchor="middle">{m // 60:02d}:{m % 60:02d}</text>'
    # shaded bands = planned time slots
    bands = ""
    for tag, (s0, s1, lab) in SLOT_WINDOWS.items():
        a, b = max(s0, xmin), min(s1, xmax)
        if b <= a:
            continue
        bands += (f'<rect x="{sx(a):.1f}" y="{T}" width="{sx(b) - sx(a):.1f}" height="{B - T}" fill="#14142b" opacity=".07"/>'
                  f'<text class="tick sub" x="{(sx(a) + sx(b)) / 2:.1f}" y="{T - 8}" text-anchor="middle">{tag} {lab}</text>')
    grid = bands + grid

    lx, ly = pts[-1]
    last_cond = d[col_name].iloc[-1]
    pts_svg = ""
    if show_points:
        for (x, y), (_, r) in zip(pts, d.iterrows()):
            c = COND_COLORS[r[col_name]]
            tip = html.escape(f"{r['datetime']:%d/%m/%Y} {int(r['minute'] // 60):02d}:{int(r['minute'] % 60):02d} · {r['protocol']} run {int(r['run'])} · "
                              f"{_fmt(r[metric], dec)} {unit} · {r[col_name]}")
            pts_svg += (f'<g class="pt"><circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{c}" stroke="#14142b" stroke-width=".8"/>'
                        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="transparent"><title>{tip}</title></circle></g>')

    legend = "".join(f'<span><i style="background:{COND_COLORS[c]}"></i>{c}</span>'
                     for c in ORDER if (d[col_name] == c).any())
    mean = float(d[metric].mean())
    n_days = d["datetime"].dt.normalize().nunique()

    css = _BASE_CSS + """
.card{background:#dfdff4}
.top{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:6px}
.kicker{font-size:11px;letter-spacing:.09em;text-transform:uppercase;color:#7b7b99;font-weight:600}
.big{font-size:46px;font-weight:500;letter-spacing:-.01em;line-height:1.15;margin-top:4px;font-variant-numeric:tabular-nums}
.big small{font-size:15px;color:#6f6f8f;font-weight:500;margin-left:8px;letter-spacing:0}
.badge{display:inline-flex;align-items:center;gap:6px;border:1.2px solid #14142b;border-radius:999px;padding:5px 12px;font-size:12px;font-weight:500;margin-top:6px}
.legend{display:flex;gap:14px;font-size:11px;color:#6f6f8f;margin-top:8px}
.legend i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px;border:1px solid #14142b;vertical-align:-.5px}
.note{font-size:11px;color:#8d8da8;margin-top:10px}
.curve{fill:none;stroke:#14142b;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.drop{stroke:#14142b;stroke-width:1.3;stroke-dasharray:3 4}
.enddot{fill:#fff;stroke:#14142b;stroke-width:2}
.drop,.enddot{transform-box:fill-box;transform-origin:50% 100%}
.enddot{transform-origin:50% 50%}
.tick.sub{font-size:9.5px;fill:#6f6f8f}
/* ---- entrance (plays once, then stays) ---- */
.card.play{animation:cardOpen .95s cubic-bezier(.22,1,.36,1) both}
@keyframes cardOpen{
  0%{clip-path:inset(0 46% 0 46% round 26px);opacity:0}
  12%{opacity:1}
  100%{clip-path:inset(0 0 0 0 round 26px);opacity:1}}
.card.play .top,.card.play .legend,.card.play .note{animation:fadeUp .6s cubic-bezier(.22,1,.36,1) .35s both}
.card.play .gridg,.card.play .xl{animation:fadeIn .6s ease .4s both}
.card.play .drop{animation:grow .55s cubic-bezier(.22,1,.36,1) .3s both}
.card.play .enddot{animation:pop .45s cubic-bezier(.34,1.56,.64,1) .55s both}
.card.play .curve{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.35s cubic-bezier(.45,0,.2,1) .55s both}
.card.play .pt{animation:fadeIn .5s ease 1.7s both}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pop{from{transform:scale(0)}to{transform:scale(1)}}
@keyframes fadeUp{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
"""
    body = f"""
<div class="wrap">
 <div class="card" id="card">
  <div class="top">
   <div>
     <div class="kicker">{html.escape(location)} · {name}</div>
     <div class="big"><span id="num" data-value="{mean:.6f}" data-dec="{dec}">{_fmt(mean, dec)}</span><small>{unit} avg</small></div>
   </div>
   <div class="badge">&#8599; {len(d)} run{"" if len(d) == 1 else "s"}</div>
  </div>
  <svg viewBox="0 0 {W} {H}" role="img" aria-label="{name} over time of day">
   <g class="gridg">{grid}</g>
   <line class="drop" x1="{lx:.1f}" x2="{lx:.1f}" y1="{ly:.1f}" y2="{B}"/>
   <path class="curve" pathLength="1" d="{path}"/>
   {pts_svg}
   <circle class="enddot" cx="{lx:.1f}" cy="{ly:.1f}" r="4.6"/>
   <g class="xl">{xl}</g>
  </svg>
  <div class="legend">{legend}</div>
  <div class="note">Runs from all capture dates ({n_days} days) are pooled and plotted by time of day. Shaded bands are the planned time slots, small ticks are every 30 minutes. Curve is smoothed for display; hover a dot for the exact date, time and run.</div>
 </div>
 <button class="replay" id="replay">&#8635; Replay</button>
</div>"""
    return f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><style>{css}</style><noscript><style>.card{{visibility:visible!important}}</style></noscript></head><body>{body}{_REPLAY_JS}</body></html>"


# ------------------------------------------------------------------- BAR CARD


# ----------------------------------------------------------------------------------- metric help + analysis
HIGHER_BETTER = {"throughput_mbps"}

METRIC_INFO = {
    "throughput_mbps": ("Throughput",
        "How much data is delivered per second (Mbps = megabits per second). <b>Higher is better.</b> "
        "iPerf3 sends at a target of 10 Mbps, so a value near 10 means the link kept up; a clearly lower value means the network could not carry the load."),
    "latency_ms": ("Latency",
        "The delay of a packet going to the server and back (round-trip time, in milliseconds). <b>Lower is better.</b> "
        "TCP latency comes from acknowledgement times in the capture; UDP latency is the average of a separate ping test."),
    "jitter_ms": ("Jitter",
        "How much the gap between packets changes (milliseconds). <b>Lower is better.</b> "
        "High jitter makes video calls, games and live streams stutter."),
    "packet_loss_pct": ("Packet loss",
        "The share of packets that never arrive (%). <b>Lower is better.</b> "
        "TCP re-sends lost packets, so its loss shows as 0 and appears as retransmissions; UDP does not re-send, so its loss is visible."),
    "retransmissions": ("Retransmissions",
        "The number of TCP packets sent again because they were lost or not acknowledged. <b>Lower is better.</b> "
        "Only TCP has this; UDP is always 0. A high count is a sign of congestion or a weak signal."),
}

_WHY = {
    "throughput_mbps": ("Both protocols are sent at the same 10 Mbps target, so they stay close. When packets are lost, TCP's congestion control cuts "
        "its sending rate, so its throughput drops; UDP keeps sending at a fixed rate whatever the network does, so its throughput stays flat and "
        "its cost appears as packet loss instead. TCP can also read slightly higher because the capture counts its acknowledgement packets."),
    "latency_ms": ("TCP latency is taken from acknowledgement times in the capture, while UDP latency is the average of a separate ping test, so the two "
        "are not measured in exactly the same way. Very large means usually come from a few runs with queueing delay on a busy Wi-Fi access point."),
    "jitter_ms": ("UDP sends packets at a steady pace with no retransmission, so the gaps between packets stay small. TCP waits for acknowledgements, "
        "slows down and re-sends packets, which makes the gaps uneven. The more congestion, the stronger this effect."),
    "packet_loss_pct": ("TCP hides loss: a lost packet is sent again, so delivery is complete (loss shows as 0) and the cost appears as retransmissions and "
        "delay. UDP never re-sends, so every lost packet is counted, and its loss grows when the network is congested."),
    "retransmissions": ("Only TCP re-sends packets. A high count means many packets were lost or delayed on the Wi-Fi, so it points to congestion or a weak "
        "signal. UDP has no retransmission mechanism, so it is always 0."),
}

_SLOT_RE = re.compile(r"_(morning|afternoon|evening|night)_", re.I)


def _tip_html(metric):
    name, text = METRIC_INFO[metric]
    return f"<b>{html.escape(name)}</b><br>{text}"


def metric_help_text():
    """Plain-text version of all metric definitions (used as the hover help of the metric selector)."""
    out = []
    for m, (name, text) in METRIC_INFO.items():
        out.append(f"**{name}**: " + re.sub(r"<[^>]+>", "", text))
    return "\n\n".join(out)


def _better(metric, a, b):
    """Which protocol is better for this metric: 'TCP', 'UDP' or 'same' (a = TCP value, b = UDP value)."""
    if a is None or b is None:
        return None
    if abs(a - b) <= max(1e-9, 0.01 * max(abs(a), abs(b))):
        return "same"
    if metric in HIGHER_BETTER:
        return "TCP" if a > b else "UDP"
    return "TCP" if a < b else "UDP"


_LOC_REASON = {
    "Library": ("many students are online at the same time in a study area and download files, lecture materials and videos, so they "
                "compete for the same access point"),
    "Cafeteria": ("students use the Wi-Fi for streaming, social media and games during breaks, so the load rises in short bursts"),
    "Collage": ("it is a residential area where many students use phones and laptops for streaming and downloads, so many devices share the same Wi-Fi"),
}


def _tmin(t):
    """'9:50' / '14:56' -> minutes after midnight (so times sort as times, not as text)"""
    try:
        h, m = str(t).strip().split(":")[:2]
        return int(h) * 60 + int(m)
    except Exception:
        return 10 ** 6


def _tsorted(series):
    return sorted(series.astype(str).str.strip(), key=_tmin)


def _join(items):
    items = [x for x in items if x]
    if len(items) <= 1:
        return items[0] if items else ""
    return ", ".join(items[:-1]) + " and " + items[-1]


def _where_text(d, col_name, metric, f, unit):
    """Paragraph about where/when the Medium and High runs are + list of (location, reason) for the locations that matter."""
    cong = d[d[col_name].isin(["High", "Medium"])]
    if cong.empty:
        return "No run was classified as Medium or High congestion, so there is no congested place or time in this data.", []
    parts = []
    for loc, g in cong.groupby("location"):
        n_high = int((g[col_name] == "High").sum()); n_med = int((g[col_name] == "Medium").sum())
        kinds = _join([x for x in (f"{n_high} High" if n_high else "", f"{n_med} Medium" if n_med else "") if x])
        protos = _join(sorted(g["protocol"].unique()))
        tt = _tsorted(g["time"]) if "time" in g.columns else []
        when = (f" between {tt[0]} and {tt[-1]}" if len(tt) > 1 else (f" at {tt[0]}" if tt else ""))
        extra = ""
        if metric == "packet_loss_pct":
            gl = g[g["protocol"] == "UDP"][metric].dropna()
            if len(gl) and gl.max() > 0:
                extra = f", where UDP packet loss reached {f(gl.max())} {unit}"
        elif metric == "throughput_mbps" and g[metric].notna().any():
            extra = f", where throughput fell to {f(g[metric].min())} {unit}"
        elif metric in ("latency_ms", "jitter_ms") and g[metric].notna().any():
            extra = f", where {METRICS[metric][0].lower()} reached {f(g[metric].max())} {unit}"
        parts.append(f"{loc} had {kinds} run(s) ({protos}){when}{extra}")
    text = "The congested runs are concentrated in a few places and times: " + "; ".join(parts) + "."
    if metric == "packet_loss_pct":
        u = d[d["protocol"] == "UDP"].groupby("location")[metric].mean().sort_values(ascending=False)
        if len(u) >= 2:
            text += (" Looking at the mean UDP packet loss per location, " + _join([f"{k} {f(v)}%" for k, v in u.items()])
                     + f", so {u.index[0]} is the highest and most of the UDP loss comes from there.")
    reasons = []
    for loc in sorted(cong["location"].unique()):
        g_ = cong[cong["location"] == loc]
        strong = (g_[col_name] == "High").any() or g_.groupby("slot").size().max() >= 2
        if loc in _LOC_REASON and strong:
            reasons.append((loc, _LOC_REASON[loc]))
    return text, reasons


def bar_analysis(df, col_name="detected_condition", metric="throughput_mbps"):
    """Short plain-language analysis (markdown paragraphs) of the TCP vs UDP bar chart for one metric, written from the data in df."""
    name, unit, dec = METRICS[metric]
    d = _prep(df, col_name)
    d = d[d[col_name].isin(ORDER)].copy()
    if d.empty or metric not in d.columns:
        return "No data to analyse yet."
    f = lambda v: _fmt(v, dec)
    d["slot"] = d["file"].astype(str).str.extract(_SLOT_RE, expand=False).str.title() if "file" in d.columns else None
    T = d[d["protocol"] == "TCP"][metric].dropna()
    U = d[d["protocol"] == "UDP"][metric].dropna()
    out = [f"**What the chart shows ({name}, {len(d)} runs in results.csv)**"]

    # paragraph 1: per congestion level + overall
    sents = []
    for cond in ORDER:
        a = d[(d[col_name] == cond) & (d["protocol"] == "TCP")][metric].dropna()
        b = d[(d[col_name] == cond) & (d["protocol"] == "UDP")][metric].dropna()
        if a.empty and b.empty:
            continue
        if metric == "retransmissions":
            if len(a):
                sents.append(f"At {cond} congestion (TCP {len(a)} runs), TCP re-sent {f(a.mean())} packets per run on average, while UDP has no retransmission")
            continue
        if a.empty or b.empty:
            only = "UDP" if a.empty else "TCP"
            sents.append(f"At {cond} congestion only {only} has runs ({len(b) if a.empty else len(a)}), so no comparison is possible")
            continue
        w = _better(metric, a.mean(), b.mean())
        res = "the two protocols are about the same" if w == "same" else f"{w} is better"
        sents.append(f"At {cond} congestion (TCP {len(a)} runs, UDP {len(b)} runs), TCP recorded {f(a.mean())} and UDP {f(b.mean())} {unit}, so {res}")
    p1 = ". ".join(sents) + "." if sents else ""
    if metric == "retransmissions":
        p1 += f" Over all runs, TCP averages {f(T.mean())} retransmissions per run, while UDP is always 0 because it never re-sends."
    elif len(T) > 1 and len(U) > 1:
        w = _better(metric, T.mean(), U.mean())
        ptxt = ""
        try:
            from scipy import stats as sps
            p = float(sps.ttest_ind(T, U, equal_var=False).pvalue)
            ptxt = (" (Welch's t-test p < 0.001, a significant difference)" if p < 0.001 else
                    f" (Welch's t-test p = {p:.3f}, " + ("a significant difference)" if p < 0.05 else "no significant difference)"))
        except Exception:
            pass
        verdict = "the two protocols are about the same on average" if w == "same" else f"{w} is better on average"
        p1 += f" Over all runs, TCP averages {f(T.mean())} and UDP {f(U.mean())} {unit}{ptxt}, so {verdict}."
    out.append(p1.strip())

    # paragraph 2: time of day
    if d["slot"].notna().any():
        parts = []
        for proto in (("TCP",) if metric == "retransmissions" else ("TCP", "UDP")):
            g = d[(d["protocol"] == proto) & d["slot"].notna()].groupby("slot")[metric].mean()
            if len(g) >= 2:
                best = g.idxmax() if metric in HIGHER_BETTER else g.idxmin()
                worst = g.idxmin() if metric in HIGHER_BETTER else g.idxmax()
                if abs(g[best] - g[worst]) <= max(0.5 * 10 ** (-dec), 0.01 * max(abs(g[best]), abs(g[worst]))):
                    parts.append(f"{proto} stays about the same in every time slot ({f(g.mean())})")
                else:
                    parts.append(f"{proto} is best in the {best} ({f(g[best])}) and weakest in the {worst} ({f(g[worst])})")
        if parts:
            out.append("By time of day, with all locations together, " + ", while ".join(parts) + ".")

    # paragraph 3: where and when
    where, reasons = _where_text(d, col_name, metric, f, unit)
    out.append(where)

    # why
    out.append("**Why it looks like this**")
    out.append(_WHY[metric])
    if reasons:
        out.append("A possible reason for the busier places is the following (an explanation, not measured in this study). "
                   + " ".join(f"At the {loc}, {why}." for loc, why in reasons))

    small = [c for c in ORDER if 0 < len(d[(d[col_name] == c) & (d["protocol"] == "TCP")][metric].dropna()) < 5
             or 0 < len(d[(d[col_name] == c) & (d["protocol"] == "UDP")][metric].dropna()) < 5]
    if small:
        out.append(f"_Caution: the {_join(small)} group(s) have fewer than 5 runs for one protocol, so read those bars as an indication, not a proof._")
    return "\n\n".join(out)


def bar_card(df, col_name="detected_condition", metric="throughput_mbps"):
    name, unit, dec = METRICS[metric]
    d = _prep(df, col_name)
    d = d[d[col_name].isin(ORDER)]

    stats = {}
    for cond in ORDER:
        for proto in ("TCP", "UDP"):
            s = d[(d[col_name] == cond) & (d["protocol"] == proto)][metric].dropna()
            stats[(cond, proto)] = (float(s.mean()) if len(s) else None, len(s))

    vals = [v for v, _ in stats.values() if v is not None]
    ymax = max(vals) if vals else 1
    yt = _ticks(0, ymax * 1.08, 3, zero_based=True)
    y1 = yt[-1]

    W, H = 720, 300
    L, R, T, B = 52, 700, 28, 250
    sy = lambda v: B - v / y1 * (B - T)
    gw = (R - L) / 3
    bw, gap = 54, 10

    grid = "".join(
        f'<line x1="{L}" x2="{R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="#e6e6f0" stroke-width="1"/>'
        f'<text class="tick" x="{L - 12}" y="{sy(v) + 4:.1f}" text-anchor="end">{_fmt(v, 0 if y1 >= 10 else 1)}</text>'
        for v in yt)

    bars, labels, xl = "", "", ""
    i = 0
    for g, cond in enumerate(ORDER):
        cx = L + gw * (g + 0.5)
        xl += f'<text class="tick" x="{cx:.1f}" y="{B + 24}" text-anchor="middle">{cond}</text>'
        nt, nu = stats[(cond, "TCP")][1], stats[(cond, "UDP")][1]
        xl += f'<text class="tick sub" x="{cx:.1f}" y="{B + 40}" text-anchor="middle">TCP {nt} · UDP {nu}</text>'
        for k, proto in enumerate(("TCP", "UDP")):
            v, n = stats[(cond, proto)]
            x = cx - bw - gap / 2 + k * (bw + gap)
            cls = "b1" if proto == "TCP" else "b2"
            delay = 0.45 + i * 0.09
            if v is None:
                labels += (f'<text class="nodata" x="{x + bw / 2:.1f}" y="{B - 8}" text-anchor="middle" '
                           f'style="animation-delay:{delay + .3:.2f}s">no data</text>')
            else:
                h = max(B - sy(v), 0.0)
                bars += (f'<g><rect class="bar {cls}" x="{x:.1f}" y="{B - h:.1f}" width="{bw}" height="{h:.1f}" rx="7" '
                         f'style="animation-delay:{delay:.2f}s"><title>{proto} · {cond}: {_fmt(v, dec)} {unit} (n={n})</title></rect></g>')
                labels += (f'<text class="val" x="{x + bw / 2:.1f}" y="{B - h - 8:.1f}" text-anchor="middle" '
                           f'style="animation-delay:{delay + .35:.2f}s">{_fmt(v, dec)}</text>')
            i += 1

    css = _BASE_CSS + """
.card{background:#fff;border:1px solid #ececf6;box-shadow:0 18px 40px -22px rgba(30,20,110,.35)}
.top{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px;gap:12px;flex-wrap:wrap}
.title{font-size:15px;font-weight:600}
.title .mname{font-weight:500;color:#a4a4bb;margin-left:10px;position:relative;cursor:help;outline:none}
.title .dot{display:inline-flex;align-items:center;justify-content:center;width:15px;height:15px;margin-left:6px;border-radius:50%;background:#ece9ff;color:#4b2ff0;font-size:10px;font-weight:700;font-style:normal;vertical-align:1px}
.title .tip{display:none;position:absolute;left:0;top:26px;width:310px;max-width:78vw;padding:10px 12px;border-radius:10px;background:#14142b;color:#fff;font-size:12px;font-weight:400;line-height:1.45;z-index:20;box-shadow:0 10px 30px -8px rgba(0,0,0,.45);margin:0;white-space:normal}
.title .tip b{color:#c9c2ff}
.title .mname:hover .tip,.title .mname:focus .tip{display:block}
.legend{display:flex;gap:14px;font-size:12px;color:#6f6f8f}
.legend i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:6px}
.note{font-size:11px;color:#9a9ab5;margin-top:12px}
.bar.b1{fill:#4b2ff0}.bar.b2{fill:#a99bfa}
.val{font-size:12px;font-weight:600;fill:#14142b;font-variant-numeric:tabular-nums}
.nodata{font-size:10.5px;fill:#b3b3c8}
.tick.sub{font-size:9.5px;fill:#b3b3c8}
.bar{transform-box:fill-box;transform-origin:50% 100%}
/* ---- entrance (plays once, then stays) ---- */
.card.play{animation:cardRise .9s cubic-bezier(.22,1,.36,1) both}
@keyframes cardRise{
  0%{clip-path:inset(86% 0 0 0 round 26px);opacity:0}
  15%{opacity:1}
  100%{clip-path:inset(0 0 0 0 round 26px);opacity:1}}
.card.play .top{animation:fadeUp .6s cubic-bezier(.22,1,.36,1) .3s both}
.card.play .gridg{animation:fadeIn .6s ease .3s both}
.card.play .bar{animation:barUp .85s cubic-bezier(.34,1.3,.5,1) both}
.card.play .val,.card.play .nodata{animation:fadeUp .5s cubic-bezier(.22,1,.36,1) both}
.card.play .xl{animation:fadeIn .6s ease .9s both}
.card.play .note{animation:fadeIn .6s ease 1.2s both}
@keyframes barUp{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes fadeUp{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
"""
    body = f"""
<div class="wrap">
 <div class="card" id="card">
  <div class="top">
   <div class="title">TCP vs UDP<span class="mname" tabindex="0">{name} ({unit})<i class="dot">i</i><span class="tip">{_tip_html(metric)}</span></span></div>
   <div class="legend"><span><i style="background:#4b2ff0"></i>TCP</span><span><i style="background:#a99bfa"></i>UDP</span></div>
  </div>
  <svg viewBox="0 0 {W} {H + 18}" role="img" aria-label="{name}: TCP vs UDP by congestion level">
   <g class="gridg">{grid}<line x1="{L}" x2="{R}" y1="{B}" y2="{B}" stroke="#d9d9e8"/></g>
   {bars}{labels}
   <g class="xl">{xl}</g>
  </svg>
  <div class="note">Bars = mean per detected congestion level. Empty groups have no runs.</div>
 </div>
 <button class="replay" id="replay">&#8635; Replay</button>
</div>"""
    return f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><style>{css}</style><noscript><style>.card{{visibility:visible!important}}</style></noscript></head><body>{body}{_REPLAY_JS}</body></html>"


# ----------------------------------------------------------------------------------- analysis of the time-of-day chart
_SLOT_REASON = {
    "Morning": ("the morning lecture period, when many students are online at the same time: Google Classroom, video lectures and online "
                "meetings, opening learning websites and downloading notes as classes start"),
    "Afternoon": ("the midday break, when students move between classes, the cafeteria and the library and use the Wi-Fi for social media, "
                  "short videos and messaging, so many devices are active together"),
    "Evening": ("the time after classes, when students download files, upload assignments and stream videos or play games, often with "
                "more than one device per person on the same access point"),
}
_SLOTS3 = ["Morning", "Afternoon", "Evening"]


def _flat(a, b, dec):
    return abs(a - b) <= max(0.5 * 10 ** (-dec), 0.10 * max(abs(a), abs(b)))


def time_analysis(df, col_name="detected_condition", metric="throughput_mbps"):
    """Analysis (markdown paragraphs) of the time-of-day chart for one metric: what the chart shows, where the spikes are,
    and the possible reasons (campus activity at that time). Written from the data in df."""
    name, unit, dec = METRICS[metric]
    d = _prep(df, col_name)
    d = d[d[col_name].isin(ORDER)].copy()
    if d.empty or metric not in d.columns or "file" not in d.columns:
        return "No data to analyse yet."
    d["slot"] = d["file"].astype(str).str.extract(_SLOT_RE, expand=False).str.title()
    d = d[d["slot"].isin(_SLOTS3)]
    if d.empty:
        return "No runs with a time slot in the file name yet."
    f = lambda v: _fmt(v, dec)
    protos = ["TCP"] if metric == "retransmissions" else ["TCP", "UDP"]
    hb = metric in HIGHER_BETTER
    out = [f"**What the time chart shows ({name})**"]

    # paragraph 1: all locations together
    s1, worst_pooled = [], {}
    for p in protos:
        g = d[d["protocol"] == p].groupby("slot")[metric].mean().reindex(_SLOTS3).dropna()
        if len(g) < 2:
            continue
        best = g.idxmax() if hb else g.idxmin(); worst = g.idxmin() if hb else g.idxmax()
        if _flat(g[best], g[worst], dec):
            s1.append(f"{p} stays about the same in every time slot ({f(g.mean())} {unit})")
        else:
            worst_pooled[p] = worst
            s1.append(f"{p} is best in the {best} ({f(g[best])} {unit}) and weakest in the {worst} ({f(g[worst])} {unit})")
    p1 = ("With all locations together, " + ", while ".join(s1) + ".") if s1 else ""
    if len(worst_pooled) == 2 and metric != "latency_ms":
        if worst_pooled["TCP"] == worst_pooled["UDP"]:
            p1 += f" Both protocols are weakest in the {worst_pooled['TCP']}, so the time of day affects both of them."
        else:
            p1 += (f" TCP is weakest in the {worst_pooled['TCP']} but UDP in the {worst_pooled['UDP']}, so the behaviour of the protocol "
                   "matters as much as the time of day.")
    if p1:
        out.append(p1.strip())

    # paragraph 2: per location
    locs = []
    for loc in sorted(d["location"].unique()):
        parts = []
        for p in protos:
            g = d[(d["location"] == loc) & (d["protocol"] == p)].groupby("slot")[metric].mean().reindex(_SLOTS3).dropna()
            if len(g) < 2:
                continue
            best = g.idxmax() if hb else g.idxmin(); worst = g.idxmin() if hb else g.idxmax()
            if not _flat(g[best], g[worst], dec):
                parts.append(f"{p} is weakest in the {worst} ({f(g[worst])} {unit}) and best in the {best} ({f(g[best])} {unit})")
        if parts:
            locs.append(f"at the {loc}, " + " and ".join(parts))
    if locs:
        out.append("By location, " + "; ".join(locs) + ".")

    # paragraph 3: spikes
    cong = d[d[col_name].isin(["High", "Medium"])]
    slot_count = {}
    if len(cong):
        sp = []
        for (loc, p, cond), g in cong.groupby(["location", "protocol", col_name]):
            times = _tsorted(g["time"])
            shown = _join(times[:6]) + (" and others" if len(times) > 6 else "")
            sp.append(f"{cond} congestion at the {loc} for {p} ({len(g)} run(s) at {shown})")
            for sl in g["slot"]:
                slot_count[sl] = slot_count.get(sl, 0) + (2 if cond == "High" else 1)
        out.append("The congestion spikes (Medium and High runs) were: " + "; ".join(sp) + ".")
    else:
        out.append("There were no Medium or High congestion runs, so there is no spike in this data.")

    # why
    out.append("**Why it may happen (possible reasons, not measured in this study)**")
    why = []
    if slot_count:
        order = sorted(slot_count, key=slot_count.get, reverse=True)[:2]
        why.append("Most spikes fall in the " + _join(order) + ". " + " ".join(
            f"In the {sl}, a possible cause is {_SLOT_REASON[sl]}." for sl in order))
        locr = []
        for loc in sorted(cong["location"].unique()):
            g_ = cong[cong["location"] == loc]
            if loc in _LOC_REASON and ((g_[col_name] == "High").any() or g_.groupby("slot").size().max() >= 2):
                locr.append(f"at the {loc}, {_LOC_REASON[loc]}")
        if locr:
            why.append("The place also matters: " + "; ".join(locr) + ".")
    else:
        why.append("No spike was detected, so the network handled the 10 Mbps test at every time slot.")
    why.append("The protocol makes the effect visible in different ways. UDP has no congestion control, so when many users share the access "
               "point it keeps sending and the lost packets show up as packet loss and jitter, whereas TCP slows down and re-sends, so its "
               "throughput dips and its retransmissions rise.")
    if metric == "latency_ms":
        why.append("Note that UDP latency is the average of a ping test entered once per session, not measured in every run, so its line "
                   "moves in steps and cannot show a spike in a single run.")
    out.append(" ".join(why))

    out.append("**How to confirm the reason**")
    out.append("Ask ICT for the number of connected devices and the traffic of the access point at these times, or look at the domains in "
               "the Wireshark capture (for example Google Classroom, YouTube or file-download sites) to see what the students were doing.")
    small = [f"{p} {c}" for p in protos for c in ORDER if 0 < len(d[(d['protocol'] == p) & (d[col_name] == c)]) < 5]
    if small:
        out.append("_Caution: the Medium and High groups are small, so treat these as indications, not proof._")
    return "\n\n".join(out)


# ----------------------------------------------------------------------------------- PDF export of the analysis
def _plain(md):
    """markdown -> (text, is_heading) lines for the PDF"""
    out = []
    for raw in md.split("\n"):
        t = raw.strip()
        if not t:
            out.append(("", False)); continue
        head = t.startswith("**") and t.endswith("**") and t.count("**") == 2
        t = t.replace("**", "").replace("_Caution", "Caution").rstrip("_")
        if t.startswith("- "):
            t = "\u2022 " + t[2:]
        out.append((t, head))
    return out


def analysis_pdf(df, col_name="detected_condition", metrics=None, title="TCP vs UDP - chart and quick analysis", chart_dir="charts",
                 sections=("bars",)):
    """Return the static chart + quick analysis of one or more metrics as PDF bytes (matplotlib only).
    The static chart is charts/<metric>.png made by stats_plots.py; if it is missing the chart is drawn from the data."""
    import io
    import os
    import textwrap
    from datetime import datetime
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    metrics = list(metrics or METRICS.keys())
    d0 = _prep(df, col_name)
    d0 = d0[d0[col_name].isin(ORDER)]
    buf = io.BytesIO()
    A4 = (8.27, 11.69)
    state = {"page": 0}

    def new_page(pdf, header=None):
        state["page"] += 1
        fig = plt.figure(figsize=A4)
        fig.text(0.07, 0.955, title, fontsize=15, fontweight="bold", color="#14142b")
        if header:
            fig.text(0.07, 0.932, header, fontsize=8, color="#6f6f8f")
        fig.text(0.07, 0.03, "Generated automatically from results.csv by the TCP/UDP dashboard. "
                 "The explanations are general protocol behaviour, not tests on this data.", fontsize=7, color="#8a8aa5")
        fig.text(0.93, 0.012, f"Page {state['page']}", fontsize=7, ha="right", color="#8a8aa5")
        return fig

    with PdfPages(buf) as pdf:
        for metric in metrics:
            name, unit, dec = METRICS[metric]
            locs = ", ".join(sorted(d0["location"].unique())) if len(d0) else "-"
            header = f"{name} ({unit})  |  {len(d0)} runs  |  {locs}  |  generated {datetime.now():%d/%m/%Y %H:%M}"
            if "bars" in sections:
                fig = new_page(pdf, header)
                y_top = 0.90
                img_path = os.path.join(chart_dir, f"{metric}.png")
                if os.path.exists(img_path):
                    img = plt.imread(img_path)
                    ih, iw = img.shape[0], img.shape[1]
                    wfrac = 0.82; hfrac = min(wfrac * (A4[0] / A4[1]) * ih / iw, 0.30); wfrac = hfrac / ((A4[0] / A4[1]) * ih / iw)
                    ax = fig.add_axes([0.5 - wfrac / 2, y_top - hfrac, wfrac, hfrac]); ax.imshow(img); ax.axis("off")
                    y = y_top - hfrac - 0.035
                else:
                    ax = fig.add_axes([0.10, 0.70, 0.84, 0.19])
                    w = 0.34
                    for j, (proto, colr) in enumerate((("TCP", "#4b2ff0"), ("UDP", "#a99bfa"))):
                        vals, ns = [], []
                        for cond in ORDER:
                            s_ = d0[(d0[col_name] == cond) & (d0["protocol"] == proto)][metric].dropna() if metric in d0.columns else []
                            vals.append(float(s_.mean()) if len(s_) else 0.0); ns.append(len(s_))
                        xs = [i + (j - 0.5) * w for i in range(3)]
                        ax.bar(xs, vals, w, color=colr, label=proto)
                        for x, v, n in zip(xs, vals, ns):
                            ax.text(x, v, _fmt(v, dec) if n else "no data", ha="center", va="bottom", fontsize=7.5)
                    ax.set_xticks(range(3)); ax.set_xticklabels(ORDER, fontsize=8)
                    ax.set_ylabel(f"{name} ({unit})", fontsize=8)
                    ax.spines[["top", "right"]].set_visible(False); ax.yaxis.grid(True, color="#e6e6f0"); ax.set_axisbelow(True)
                    ax.legend(frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2); ax.margins(y=0.14)
                    y = 0.64
                fig.text(0.07, y, ("What are " if name.lower().endswith("s") else "What is ") + name.lower() + "?", fontsize=10, fontweight="bold"); y -= 0.020
                body = [(ln, False) for ln in textwrap.wrap(re.sub(r"<[^>]+>", "", METRIC_INFO[metric][1]), 105)] + [("", False)]
                for text, head in _plain(bar_analysis(df, col_name, metric)):
                    bullet = text.startswith("\u2022") or text.startswith("-")
                    sub = text.startswith("   ")
                    t = text.strip()
                    if sub:
                        t = "- " + t.lstrip("- ")
                    wrapped = textwrap.wrap(t, 100 if sub else (104 if bullet else 108)) or [""]
                    for i, ln in enumerate(wrapped):
                        body.append(((("      " if sub else "") + ("    " if (i and bullet) else "") + ln), head))
                for text, head in body:
                    if y < 0.06:
                        pdf.savefig(fig); plt.close(fig)
                        fig = new_page(pdf, header + "  (continued)"); y = 0.90
                    if text == "":
                        y -= 0.008; continue
                    fig.text(0.07, y, text, fontsize=9.2 if head else 8.6, fontweight="bold" if head else "normal",
                             color="#14142b" if head else "#222233")
                    y -= 0.0165
                pdf.savefig(fig); plt.close(fig)
            if "time" in sections:
                _time_pages(pdf, new_page, d0, df, col_name, metric, header)
    return buf.getvalue()


def _write_lines(pdf, new_page, fig, y, header, md):
    """write markdown-ish text on the page, continuing on new pages when full"""
    import textwrap
    body = []
    for text, head in _plain(md):
        bullet = text.startswith("\u2022") or text.startswith("-")
        sub = text.startswith("   ")
        t = text.strip()
        if sub:
            t = "- " + t.lstrip("- ")
        for i, ln in enumerate(textwrap.wrap(t, 100 if sub else (104 if bullet else 108)) or [""]):
            body.append((("      " if sub else "") + ("    " if (i and bullet) else "") + ln, head))
    import matplotlib.pyplot as plt
    for text, head in body:
        if y < 0.06:
            pdf.savefig(fig); plt.close(fig)
            fig = new_page(pdf, header + "  (continued)"); y = 0.90
        if text == "":
            y -= 0.011; continue
        fig.text(0.07, y, text, fontsize=9.2 if head else 8.6, fontweight="bold" if head else "normal",
                 color="#14142b" if head else "#222233")
        y -= 0.0165
    return fig


def _time_pages(pdf, new_page, d0, df, col_name, metric, header):
    """page(s) with the time-of-day charts (metric vs clock time, congestion level per location) and the time analysis"""
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    name, unit, dec = METRICS[metric]
    d = d0.copy()
    d["clock"] = pd.to_datetime("2000-01-01 " + d["time"].astype(str).str.strip(), errors="coerce")
    d = d.dropna(subset=["clock"]).sort_values("clock")
    fig = new_page(pdf, header + "  |  time of day")
    if d.empty or metric not in d.columns:
        fig.text(0.07, 0.85, "No runs with a valid time yet.", fontsize=10); pdf.savefig(fig); plt.close(fig); return
    loc_col = {"Collage": "#10b981", "Library": "#0ea5e9", "Cafeteria": "#6b7280"}
    cond_col_ = {"Low": "#2ca02c", "Medium": "#ff9f1c", "High": "#d62728"}
    lvl = {"Low": 0, "Medium": 1, "High": 2}
    T = lambda h, m: pd.Timestamp(f"2000-01-01 {h:02d}:{m:02d}")
    wins = {"Morning": (T(9, 50), T(11, 30)), "Afternoon": (T(12, 30), T(14, 10)), "Evening": (T(15, 10), T(16, 50))}
    lo = min(d["clock"].min(), T(9, 50)) - pd.Timedelta(minutes=15); hi = max(d["clock"].max(), T(16, 50)) + pd.Timedelta(minutes=15)
    locs = [l for l in ("Library", "Cafeteria", "Collage") if l in set(d["location"])] + sorted(set(d["location"]) - {"Library", "Cafeteria", "Collage"})
    protos = ["TCP"] if metric == "retransmissions" else ["TCP", "UDP"]

    def fmt(ax, labels=True):
        ax.set_xlim(lo, hi)
        ax.xaxis.set_major_locator(mdates.HourLocator()); ax.xaxis.set_minor_locator(mdates.MinuteLocator(byminute=[0, 30]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); ax.tick_params(axis="x", labelsize=7, which="both", labelbottom=labels)
        ax.tick_params(axis="y", labelsize=7); ax.spines[["top", "right"]].set_visible(False)
        for k, (a_, b_) in wins.items():
            ax.axvspan(a_, b_, color="#8888aa", alpha=0.12, zorder=0)

    top = 0.89; hh = 0.125
    for i, p in enumerate(protos):
        ax = fig.add_axes([0.10, top - hh - i * (hh + 0.062), 0.85, hh])
        g = d[d["protocol"] == p]
        for l in locs:
            q = g[g["location"] == l]
            if len(q):
                ax.plot(q["clock"], q[metric], color=loc_col.get(l, "#888"), lw=1.2, zorder=2, label=l)
                ax.scatter(q["clock"], q[metric], c=[cond_col_[c] for c in q[col_name]], s=[28 + 30 * lvl[c] for c in q[col_name]],
                           edgecolors="#14142b", linewidths=0.5, zorder=3)
        fmt(ax, labels=True); ax.set_ylabel(f"{name} ({unit})", fontsize=7)
        ax.set_title(f"{p} - {name} per run at its clock time", fontsize=8.5, loc="left", pad=13)
        ax.grid(True, axis="y", color="#e6e6f0", lw=0.6)
        if i == 0:
            for k, (a_, b_) in wins.items():
                ax.text(a_ + (b_ - a_) / 2, 1.02, k, transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=6.5, color="#555")
            ax.legend(frameon=False, fontsize=6.5, loc="upper right", ncol=3, bbox_to_anchor=(1.0, 1.28))
    y_panels = top - len(protos) * (hh + 0.062) - 0.04
    fig.text(0.10, y_panels + 0.012, "Congestion level over time (Low at the bottom, High at the top; circle = TCP, square = UDP)", fontsize=8, color="#444")
    ph = 0.04
    for j, l in enumerate(locs):
        ax = fig.add_axes([0.10, y_panels - (j + 1) * (ph + 0.012), 0.85, ph])
        for p, mk in (("TCP", "o"), ("UDP", "s")):
            q = d[(d["location"] == l) & (d["protocol"] == p)]
            if len(q):
                ax.plot(q["clock"], q[col_name].map(lvl), color="#bbbbcc", lw=0.8, zorder=2)
                ax.scatter(q["clock"], q[col_name].map(lvl), c=[cond_col_[c] for c in q[col_name]], marker=mk,
                           s=[18 + 26 * lvl[c] for c in q[col_name]], edgecolors="#14142b", linewidths=0.4, zorder=3)
        ax.set_ylim(-0.6, 2.6); ax.set_yticks([0, 1, 2]); ax.set_yticklabels(["Low", "Med", "High"])
        ax.set_ylabel(l, rotation=0, ha="right", va="center", fontsize=7.5)
        fmt(ax, labels=(j == len(locs) - 1))
    y_text = y_panels - len(locs) * (ph + 0.012) - 0.045
    fig = _write_lines(pdf, new_page, fig, y_text, header + "  |  time of day", time_analysis(df, col_name, metric))
    pdf.savefig(fig); plt.close(fig)


def time_analysis_pdf(df, col_name="detected_condition", metrics=None):
    """Time-of-day charts + time analysis as PDF bytes (one page group per metric)."""
    return analysis_pdf(df, col_name, metrics, title="TCP vs UDP - time-of-day analysis", sections=("time",))


def full_analysis_pdf(df, col_name="detected_condition", metrics=None):
    """Everything in ONE PDF: for each metric the bar chart + analysis and the time-of-day charts + analysis."""
    return analysis_pdf(df, col_name, metrics, title="TCP vs UDP - chart and time analysis", sections=("bars", "time"))


def analysis_zip(df, col_name="detected_condition", metrics=None):
    """All analyses as SEPARATE PDF files inside one ZIP (two files per metric)."""
    import io
    import zipfile
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        for m in (metrics or list(METRICS)):
            z.writestr(f"chart_analysis_{m}.pdf", analysis_pdf(df, col_name, [m]))
            z.writestr(f"time_analysis_{m}.pdf", time_analysis_pdf(df, col_name, [m]))
    return bio.getvalue()


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "results.csv"
    loc = sys.argv[2] if len(sys.argv) > 2 else "Collage"
    data = pd.read_csv(path)
    col = "detected_condition" if "detected_condition" in data.columns else "condition"
    open("line_card.html", "w", encoding="utf-8").write(line_card(data, col, loc))
    open("bar_card.html", "w", encoding="utf-8").write(bar_card(data, col))
    print("Written: line_card.html, bar_card.html")
