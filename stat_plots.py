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
    try:
        # Gabungkan tarikh dan masa, gunakan format='mixed' untuk keserasian
        df['datetime'] = pd.to_datetime(df['date'].astype(str) + ' ' + df['time'].astype(str), format='mixed', dayfirst=True)
    except Exception as e:
        print(f"Ralat membaca masa: {e}")
        return

    df = df.sort_values(by='datetime')
    
    # --- STANDARDISASI NAMA LOKASI (Penting untuk 4 tempat) ---
    df['location'] = df['location'].astype(str).str.strip()
    df['location'] = df['location'].str.replace('Fskm', 'FSKM', case=False)
    df['location'] = df['location'].str.replace('Collage', 'Collage', case=False)
    df['location'] = df['location'].str.replace('Library', 'Library', case=False)
    df['location'] = df['location'].str.replace('Cafeteria', 'Cafeteria', case=False)
    
    colors = {"Low": "#2ca02c", "Medium": "#ff7f0e", "High": "#d62728"}
    
    # Ambil senarai 4 tempat (atau berapa banyak yang ada)
    locations = sorted(df['location'].unique())
    num_locations = len(locations)
    
    # Cipta 4 subplot (atau lebih)
    fig, axes = plt.subplots(num_locations, 1, figsize=(12, 4 * num_locations), sharex=False)
    if num_locations == 1:
        axes = [axes]
        
    for ax, loc in zip(axes, locations):
        loc_df = df[df['location'] == loc]
        
        # Plot garisan trend
        ax.plot(loc_df['datetime'], loc_df['throughput_mbps'], color='gray', linestyle='--', alpha=0.6, zorder=1)
        
        for cond in ORDER:
            cond_data = loc_df[loc_df[col_name] == cond]
            if not cond_data.empty:
                ax.scatter(cond_data['datetime'], cond_data['throughput_mbps'], 
                           color=colors[cond], label=cond, s=120, alpha=1.0, edgecolors='black', zorder=2)
                
                # Warnakan blok masa (10 minit)
                for _, row in cond_data.iterrows():
                    time_start = row['datetime']
                    time_end = time_start + pd.Timedelta(minutes=10)
                    ax.axvspan(time_start, time_end, color=colors[cond], alpha=0.15, lw=0)

        ax.set_title(f"Network Congestion Timeline: {loc}", fontweight='bold', fontsize=12)
        ax.set_ylabel("Throughput (Mbps)", fontweight='bold')
        ax.grid(True, linestyle='--', alpha=0.5)
        ax.legend(loc='upper right', bbox_to_anchor=(1.1, 1), framealpha=1)
        
        # --- FIX PAKSI X (Masa) ---
        # Paksa format jam:menit, dan papar selang setiap 2 jam sahaja
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        ax.xaxis.set_major_locator(mdates.HourLocator(interval=2))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # Zoom in pada julat masa yang ada data (buang ruang kosong)
        if not loc_df.empty:
            min_time = loc_df['datetime'].min() - pd.Timedelta(minutes=30)
            max_time = loc_df['datetime'].max() + pd.Timedelta(minutes=30)
            ax.set_xlim(min_time, max_time)
        
    axes[-1].set_xlabel("Time of Day (Hour:Minute)", fontweight='bold')
    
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
