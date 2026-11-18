"""
pcap_metrics.py - Calculate TCP/UDP metrics and AUTO-DETECT congestion condition.
"""
import argparse, csv, json, os, shutil, statistics, subprocess, sys
from datetime import datetime

FIELDS = ["frame.time_epoch", "frame.len", "tcp.analysis.ack_rtt",
          "tcp.analysis.retransmission", "tcp.analysis.fast_retransmission", 
          "tcp.analysis.lost_segment"]

CSV_COLS = ["date", "time", "location", "scheduled_condition", "detected_condition", "protocol", "run",
            "throughput_mbps", "latency_ms", "jitter_ms", "packet_loss_pct",
            "retransmissions", "packets", "duration_s", "file", "note"]

def run_tshark(pcap, protocol):
    exe = shutil.which("tshark")
    if not exe:
        sys.exit("tshark not found. Please install Wireshark and add it to your PATH.")
    
    port_filter = "tcp.port==5201" if protocol == "tcp" else "udp.port==5201"
    cmd = [exe, "-r", pcap, "-Y", port_filter, "-T", "fields", "-E", "separator=|"]
    
    for f in FIELDS:
        cmd += ["-e", f]
        
    res = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    if res.returncode != 0:
        sys.exit("tshark error: " + res.stderr.strip())
    return res.stdout

def compute(text, protocol):
    times, sizes, rtts = [], [], []
    retrans = lost = 0
    
    for line in text.splitlines():
        parts = line.split("|")
        if len(parts) < 6 or not parts[0]:
            continue
        times.append(float(parts[0]))
        sizes.append(int(parts[1]))
        if parts[2]:
            rtts.extend(float(x) for x in parts[2].split(",") if x)
        if parts[3] or parts[4]:
            retrans += 1
        if parts[5]:
            lost += 1
            
    n = len(times)
    if n < 3:
        sys.exit("Too few packets. Make sure you captured the iperf3 test.")
        
    times.sort()
    duration = max(times) - min(times)
    throughput = (sum(sizes) * 8 / duration / 1e6) if duration > 0 else 0.0
    
    jitter = 0.0
    if n > 1:
        deltas = [(times[i] - times[i-1]) * 1000 for i in range(1, n) if (times[i] - times[i-1]) < 1.0]
        if len(deltas) > 1:
            jitter = statistics.pstdev(deltas)
            
    latency = statistics.mean(rtts) * 1000 if rtts else None 
    loss = (lost / n * 100) if protocol == "tcp" else None      
    
    return {"throughput_mbps": round(throughput, 3),
            "latency_ms": None if latency is None else round(latency, 3),
            "jitter_ms": round(jitter, 3),
            "packet_loss_pct": None if loss is None else round(loss, 3),
            "retransmissions": retrans if protocol == "tcp" else 0,
            "packets": n, "duration_s": round(duration, 2)}

def auto_detect_condition(m):
    """
    Automatically determines the congestion condition based on 
    Throughput (Target 10M) and Packet Loss.
    """
    thr = m["throughput_mbps"]
    loss = m["packet_loss_pct"] if m["packet_loss_pct"] is not None else 0.0
    
    # Classification Logic (TIDAK DIUBAH):
    if thr < 5.0 or loss > 5.0:
        return "High"
    elif thr < 8.5 or loss > 1.0:
        return "Medium"
    else:
        return "Low"

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pcap")
    ap.add_argument("--protocol", choices=["tcp", "udp"], required=True)
    ap.add_argument("--location", default="")
    ap.add_argument("--scheduled", default="Unknown", help="Scheduled condition (e.g., High for 8AM)")
    ap.add_argument("--run", default="", help="Run number (1-5)")
    
    # Simbol '%' dibuang dari help text untuk elak ralat ValueError
    ap.add_argument("--jitter", type=float, help="Manual Jitter (ms) from iperf3 screen")
    ap.add_argument("--loss", type=float, help="Manual Packet Loss (percent) from iperf3 screen")
    ap.add_argument("--latency-ms", type=float, help="Manual latency (ms)")
    
    ap.add_argument("--note", default="")
    ap.add_argument("--out", default="results.csv")
    a = ap.parse_args()

    m = compute(run_tshark(a.pcap, a.protocol), a.protocol)
    
    # OVERRIDE DENGAN NILAI MANUAL DARI CMD
    if a.jitter is not None:
        m["jitter_ms"] = a.jitter
    if a.loss is not None:
        m["packet_loss_pct"] = a.loss
    if a.latency_ms is not None:
        m["latency_ms"] = a.latency_ms

    # --- AUTO-DETECT CONDITION ---
    detected_cond = auto_detect_condition(m)

    now = datetime.now()
    row = {"date": now.strftime("%Y-%m-%d"), "time": now.strftime("%H:%M"),
           "location": a.location, "scheduled_condition": a.scheduled, 
           "detected_condition": detected_cond, "protocol": a.protocol.upper(),
           "run": a.run, "file": os.path.basename(a.pcap), "note": a.note, **m}
           
    # --- SIMPAN KE MASTER CSV ---
    new = not os.path.exists(a.out)
    with open(a.out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        if new:
            w.writeheader()
        w.writerow(row)

    # --- SIMPAN KE FAIL MENGIKUT AUTO-DETECT (results_Low, results_Medium, etc.) ---
    cond_file = f"results_{detected_cond}.csv"
    new_cond = not os.path.exists(cond_file)
    with open(cond_file, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        if new_cond:
            w.writeheader()
        w.writerow(row)
        
    print(f"\n[Auto-Detected Condition: {detected_cond.upper()}]")
    for k in CSV_COLS:
        print(f"{k:22}: {row.get(k)}")
    print(f"\nSaved to Master: {a.out}")
    print(f"Saved to Auto-Split: {cond_file}")

if __name__ == "__main__":
    main()