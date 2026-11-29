#!/usr/bin/env python3
"""
capture_runs.py  -  automates ONLY the capture step (replaces manual
Wireshark start/stop + typing the iperf3 command). It does NOT compute
metrics. Your existing pipeline stays the same:

    capture_runs.py  ->  .pcapng files  ->  pcap_metrics.py  ->  results.csv
                                                              ->  stats_plots.py

Same commands as in your report (Step 3):
    TCP: iperf3 -c <IP> -t 600 -b 10M
    UDP: iperf3 -c <IP> -u -b 10M -t 600
Capture filter: host <IP> and port 5201 (iperf3 default port).
Each run = 600 s, then 120 s gap before the next run.

Needs: Wireshark (dumpcap in PATH), iperf3 on the laptop, iPerf3 app in
Server mode on the Android phone.

Example (Collage, Medium window, TCP + UDP, runs 2..5):
  python capture_runs.py --server 192.168.1.5 --iface "Wi-Fi" ^
      --location Collage --period Afternoon --protocol BOTH ^
      --start-run 2 --runs 4

Naming: <PROTO>_<Location>_<Period>_Run<N>.pcapng (same as your existing files).
Period must match the REAL time of day: Morning 8-12, Afternoon 12-14,
Evening 14-17:30, Night 17:30-19.
"""
import argparse, os, subprocess, sys, time
from datetime import datetime


def run_one(a, proto, run_no):
    fname = f"{proto}_{a.location}_{a.period}_Run{run_no}.pcapng"
    fpath = os.path.join(a.outdir, fname)
    logpath = fpath.replace(".pcapng", "_iperf3.txt")
    print(f"\n[{datetime.now():%d/%m/%Y %H:%M:%S}] START {fname}", flush=True)

    cap = subprocess.Popen([
        "dumpcap", "-i", a.iface, "-q",
        "-f", f"host {a.server} and port {a.port}",
        "-a", f"duration:{a.duration + 6}", "-w", fpath])
    time.sleep(3)  # let capture start before traffic

    cmd = ["iperf3", "-c", a.server, "-p", str(a.port), "-t", str(a.duration)]
    if proto == "TCP":
        cmd += ["-b", "10M"]
    else:
        cmd += ["-u", "-b", "10M"]
    with open(logpath, "w") as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    cap.wait()

    print(f"[{datetime.now():%H:%M:%S}] DONE  {fname}  (iperf3 log: {logpath})")
    if proto == "UDP":
        print(">>> UDP: record Jitter and Loss% from the Android server screen NOW "
              "(you will pass them to pcap_metrics.py).", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--server", required=True, help="Android phone IP (iperf3 server)")
    p.add_argument("--iface", required=True, help="Wireshark interface name or number")
    p.add_argument("--location", default="Collage")
    p.add_argument("--period", required=True,
                   choices=["Morning", "Afternoon", "Evening", "Night"])
    p.add_argument("--protocol", required=True, choices=["TCP", "UDP", "BOTH"])
    p.add_argument("--start-run", type=int, default=1)
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--duration", type=int, default=600)
    p.add_argument("--gap", type=int, default=120)
    p.add_argument("--port", type=int, default=5201)
    p.add_argument("--outdir", default="captures")
    a = p.parse_args()
    os.makedirs(a.outdir, exist_ok=True)

    protos = ["TCP", "UDP"] if a.protocol == "BOTH" else [a.protocol]
    jobs = [(pr, r) for r in range(a.start_run, a.start_run + a.runs) for pr in protos]
    print(f"{len(jobs)} runs planned, about {len(jobs) * (a.duration + a.gap) // 60} min total.")
    for i, (pr, r) in enumerate(jobs):
        run_one(a, pr, r)
        if i < len(jobs) - 1:
            print(f"Gap {a.gap}s ...", flush=True)
            time.sleep(a.gap)
    print("\nAll runs finished. Next: run pcap_metrics.py on each new .pcapng.")


if __name__ == "__main__":
    sys.exit(main())
