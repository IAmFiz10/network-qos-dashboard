#!/usr/bin/env python3
import sys, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from scipy import stats
import warnings

warnings.filterwarnings("ignore")

METRICS = {"throughput_mbps": "Throughput (Mbps)", "latency_ms": "Latency (ms)",
           "jitter_ms": "Jitter (ms)", "packet_loss_pct": "Packet loss (%)",
           "retransmissions": "Retransmissions (count)"}
ORDER = ["Low", "Medium", "High"]

def ci95(x):
    x = x.dropna()
    if len(x) < 2:
        return np.nan
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))

def plot_timeline(df, col_name):
    """Timeline of throughput vs TIME OF DAY (HH:MM), one subplot per location.
    Works for any number of dates/locations: the date is shown by marker shape,
    so runs captured on different days no longer stretch the x-axis."""
    df = df.copy()
    try:
        df['datetime'] = pd.to_datetime(df['date'].astype(str) + ' ' + df['time'].astype(str),
                                        format='mixed', dayfirst=True)
    except Exception as e:
        print(f"Ralat membaca masa: {e}")
        return

    df = df.sort_values(by='datetime')

    # --- STANDARDISASI NAMA LOKASI ---
    df['location'] = df['location'].astype(str).str.strip()
    df['location'] = df['location'].str.replace('Fskm', 'FSKM', case=False)
    df['location'] = df['location'].str.replace('Collage', 'Collage', case=False)
    df['location'] = df['location'].str.replace('Library', 'Library', case=False)
    df['location'] = df['location'].str.replace('Cafeteria', 'Cafeteria', case=False)

    # Time-of-day on one shared dummy date (the real date is kept in 'day')
    df['day'] = df['datetime'].dt.normalize()
    df['tod'] = pd.Timestamp('2000-01-01') + (df['datetime'] - df['day'])

    colors = {"Low": "#2ca02c", "Medium": "#ff7f0e", "High": "#d62728"}
    marker_cycle = ["o", "s", "^", "D", "v", "P", "X", "*"]
    all_days = sorted(df['day'].unique())
    day_marker = {d: marker_cycle[i % len(marker_cycle)] for i, d in enumerate(all_days)}

    locations = sorted(df['location'].unique())
    num_locations = len(locations)

    fig, axes = plt.subplots(num_locations, 1, figsize=(13, 4 * num_locations), sharex=False)
    if num_locations == 1:
        axes = [axes]

    for ax, loc in zip(axes, locations):
        loc_df = df[df['location'] == loc]
        loc_days = sorted(loc_df['day'].unique())

        for day in loc_days:
            d_df = loc_df[loc_df['day'] == day].sort_values('tod')
            # trend line only within the same day (never across days)
            ax.plot(d_df['tod'], d_df['throughput_mbps'], color='gray',
                    linestyle='--', alpha=0.6, zorder=1)
            for cond in ORDER:
                c_df = d_df[d_df[col_name] == cond]
                if c_df.empty:
                    continue
                # older dates: bigger marker at the back; newer dates: smaller, on top,
                # so points at the same time/value never hide each other
                k = all_days.index(day)
                ax.scatter(c_df['tod'], c_df['throughput_mbps'], color=colors[cond],
                           marker=day_marker[day], s=max(50, 190 - 55 * k), alpha=0.9,
                           edgecolors='black', linewidths=1.2, zorder=3 + k)
                # colour block for the 10-minute run
                for _, row in c_df.iterrows():
                    ax.axvspan(row['tod'], row['tod'] + pd.Timedelta(minutes=10),
                               color=colors[cond], alpha=0.15, lw=0)

        ax.set_title(f"Network Congestion Timeline: {loc}", fontweight='bold', fontsize=12)
        ax.set_ylabel("Throughput (Mbps)", fontweight='bold')
        ax.grid(True, linestyle='--', alpha=0.5)

        # legends: colour = detected condition, shape = capture date
        cond_handles = [plt.Line2D([], [], marker='o', ls='', color=colors[c],
                                   markeredgecolor='black', markersize=9, label=c)
                        for c in ORDER if (loc_df[col_name] == c).any()]
        day_handles = [plt.Line2D([], [], marker=day_marker[d], ls='', color='#888888',
                                  markeredgecolor='black', markersize=9,
                                  label=pd.Timestamp(d).strftime('%d/%m/%Y'))
                       for d in loc_days]
        leg1 = ax.legend(handles=cond_handles, title="Condition", loc='upper left',
                         bbox_to_anchor=(1.01, 1), framealpha=1)
        ax.add_artist(leg1)
        ax.legend(handles=day_handles, title="Date", loc='upper left',
                  bbox_to_anchor=(1.01, 0.5), framealpha=1)

        # x-axis: HH:MM, zoomed to the data (min. 2 h window so one point is still readable)
        t_min = loc_df['tod'].min() - pd.Timedelta(minutes=30)
        t_max = loc_df['tod'].max() + pd.Timedelta(minutes=40)
        if (t_max - t_min) < pd.Timedelta(hours=2):
            mid = t_min + (t_max - t_min) / 2
            t_min, t_max = mid - pd.Timedelta(hours=1), mid + pd.Timedelta(hours=1)
        ax.set_xlim(t_min, t_max)
        span_h = (t_max - t_min) / pd.Timedelta(hours=1)
        ax.xaxis.set_major_locator(mdates.HourLocator(interval=1 if span_h <= 7 else 2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

    axes[-1].set_xlabel("Time of Day (Hour:Minute)", fontweight='bold')

    os.makedirs("charts", exist_ok=True)
    fig.tight_layout()
    fig.savefig("charts/timeline_congestion_profile.png", dpi=200, bbox_inches='tight')
    plt.close(fig)
    print("Done: charts/timeline_congestion_profile.png")

def main(path):
    if not os.path.exists(path):
        sys.exit(f"File not found: {path}")
        
    df = pd.read_csv(path)
    
    if 'detected_condition' in df.columns:
        col_name = 'detected_condition'
    elif 'condition' in df.columns:
        col_name = 'condition'
    else:
        sys.exit("Error: Kolum 'condition' atau 'detected_condition' tidak wujud.")
        
    df[col_name] = df[col_name].astype(str).str.strip().str.title()
    df["protocol"] = df["protocol"].astype(str).str.strip().str.upper()
    df = df[df[col_name].isin(ORDER)]
    
    if df.empty:
        sys.exit("Error: Tiada data sah.")

    # 1. SUMMARY
    rows = []
    for (cond, proto), g in df.groupby([col_name, "protocol"], observed=True):
        for m in METRICS:
            if m in g.columns:
                s = g[m].dropna()
                if len(s) > 0:
                    rows.append({"condition": cond, "protocol": proto, "metric": m, "n": len(s),
                                 "mean": s.mean(), "std": s.std(ddof=1), "ci95": ci95(s)})
                             
    summ = pd.DataFrame(rows)
    if summ.empty:
        sys.exit("Error: Tiada data sah untuk diringkaskan.")
    summ.to_csv("summary.csv", index=False)

    # 2. T-TEST
    tt = []
    for cond in ORDER:
        for m in METRICS:
            if m not in df.columns:
                continue
            a = df[(df[col_name] == cond) & (df.protocol == "TCP")][m].dropna()
            b = df[(df[col_name] == cond) & (df.protocol == "UDP")][m].dropna()
            
            if len(a) > 1 and len(b) > 1:
                t, p = stats.ttest_ind(a, b, equal_var=False)
                tt.append({"condition": cond, "metric": m, "t": t, "p_value": p,
                           "significant_p<0.05": p < 0.05})
            else:
                tt.append({"condition": cond, "metric": m, "t": np.nan, "p_value": np.nan,
                           "significant_p<0.05": False})
    pd.DataFrame(tt).to_csv("ttest.csv", index=False)

    # 3. BAR CHARTS
    os.makedirs("charts", exist_ok=True)
    
    color_tcp = "#f1c40f" 
    color_udp = "#2ecc71" 
    
    for m, label in METRICS.items():
        if "metric" not in summ.columns or m not in summ["metric"].values:
            continue
            
        sub = summ[summ.metric == m]
        fig, ax = plt.subplots(figsize=(8, 5))
        w = 0.35
        
        for i, proto in enumerate(["TCP", "UDP"]):
            d = sub[sub.protocol == proto].set_index("condition").reindex(ORDER)
            means = d["mean"].fillna(0).values
            
            color = color_tcp if proto == "TCP" else color_udp
            
            bars = ax.bar(np.arange(3) + (i - 0.5) * w, means, w,
                   label=proto, color=color, edgecolor='gray', alpha=0.9, zorder=3)
            
            for bar in bars:
                yval = bar.get_height()
                if yval > 0:
                    text_val = f"{yval:.2f}" if m in ["throughput_mbps", "latency_ms", "jitter_ms"] else f"{yval:.1f}"
                    ax.text(bar.get_x() + bar.get_width()/2, yval + (yval*0.03), 
                            text_val, ha='center', va='bottom', fontsize=10, fontweight='bold', 
                            bbox=dict(facecolor='white', alpha=0.8, edgecolor='none', pad=1))
                   
        ax.set_xticks(range(3))
        ax.set_xticklabels(ORDER)
        ax.set_ylabel(label, fontsize=11, fontweight='bold')
        ax.set_title(f"{label}: TCP vs UDP", fontsize=13, fontweight='bold')
        
        ax.yaxis.grid(True, linestyle='-', which='major', color='lightgrey', alpha=0.7, zorder=0)
        ax.xaxis.grid(False)
        
        if m in ["packet_loss_pct", "retransmissions"]:
            ax.set_ylim(bottom=0)
            
        ax.legend(prop={'weight':'bold'})
        fig.tight_layout()
        fig.savefig(f"charts/{m}.png", dpi=200)
        plt.close(fig)
        
    # 4. TIMELINE CHART
    plot_timeline(df, col_name)
        
    print("\nDone: summary.csv, ttest.csv, dan semua graf dalam folder charts/")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results.csv")
