ping 192.168.0.2 / ping 10.82.172.46
---------------------------------------------------
TCP_Low_Run1.pcapng
UDP_Low_Run1.pcapng
---------------------------------------------------

UJIAN TCP:

# 1. Ujian TCP
iperf3 -c 192.168.0.2 -t 600 -b 10M
# Simpan fail sebagai: TCP_FSKM_High_Run1.pcapng

# 2. Ujian UDP(Tengok skrin telefon untuk Jitter/Loss)

iperf3 -c 192.168.0.2 -u -b 10M -t 600
# Simpan fail sebagai: UDP_FSKM_High_Run1.pcapng
--------------------------------------------------
udp(lantency):
ping -n 60 192.168.0.2 / ping -n 60 10.82.172.46
-------------------------------------------------
Python (Selepas Capture Selesai) :

python pcap_metrics.py TCP_FSKM_Morning_Run1.pcapng --protocol tcp --location FSKM --scheduled High --run 1

python pcap_metrics.py UDP_FSKM_Morning_Run1.pcapng --protocol udp --location FSKM --scheduled High --run 1 --latency-ms 54

--------------------------------------------------
stat_plot:
python stats_plots.py results.csv

dashboard:
streamlit run dashboard.py

______________________________________________
dorm - ip 10.82.194.162 / model MKJ-ABB-L3-ECW230-7
