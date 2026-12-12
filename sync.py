import csv

# Nama kolum dalam fail pecahan
CSV_COLS = ["date", "time", "location", "scheduled_condition", "detected_condition", "protocol", "run",
            "throughput_mbps", "latency_ms", "jitter_ms", "packet_loss_pct",
            "retransmissions", "packets", "duration_s", "file", "note"]

with open("results.csv", "r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = []
    for r in reader:
        # Tukar nama kolum 'duration_sec' dari results.csv kepada 'duration_s' jika wujud
        if "duration_sec" in r:
            r["duration_s"] = r.pop("duration_sec")
        rows.append(r)

for cond in ["Low", "Medium", "High"]:
    filtered = [r for r in rows if r.get("detected_condition") == cond]
    with open(f"results_{cond}.csv", "w", newline="", encoding="utf-8") as out:
        w = csv.DictWriter(out, fieldnames=CSV_COLS)
        w.writeheader()
        w.writerows(filtered)
    print(f"Berjaya kemas kini results_{cond}.csv -> {len(filtered)} rekod")
