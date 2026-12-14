#!/usr/bin/env bash
# Run on A: bring up all tunnels, verify ML-KEM negotiation, measure the bare link.
# ===== AŞAMA 2c: [A] dört tüneli aç, doğrula, çıplak hattı ölç =====
sudo wg1-pqc-up
sudo swanctl --initiate --child bench-classic >/dev/null && echo "IPsec klasik: kuruldu"
sudo swanctl --initiate --child bench-pqc     >/dev/null && echo "IPsec PQC   : kuruldu"
echo "--- ping (her tünel)"
for p in "LAN 192.168.6.140 192.168.6.141" "WG 10.10.10.2 10.10.10.1" "WG+MLKEM 10.10.11.2 10.10.11.1" \
         "IPsec 10.10.20.2 10.10.20.1" "IPsec+MLKEM 10.10.21.2 10.10.21.1"; do
  set -- $p; printf "%-12s %s\n" $1 "$(ping -c3 -q -I $2 $3 | tail -1)"; done
echo "--- IKE anahtar değişimi"
sudo swanctl --list-sas | grep -E "^bench|IKE_SA|AES|KE1|ML_KEM|CURVE" | sed 's/^/  /'
echo "--- WG PSK (wg1'de olmalı, wg0'da olmamalı)"
sudo wg show all preshared-keys | awk '{print "  "$1": "($3=="(none)"?"yok":"VAR")}'
echo "--- çıplak hat (iperf3 10 sn, P1 ve P4)"
ssh sefa@192.168.6.141 'pgrep -x iperf3 >/dev/null || iperf3 -s -D'
sleep 1
for P in 1 4; do printf "  P%-2s %s\n" $P "$(iperf3 -c 192.168.6.141 -t 10 -P $P -J | python3 -c 'import json,sys;e=json.load(sys.stdin)["end"];print(f"{e[\"sum_received\"][\"bits_per_second\"]/1e6:.0f} Mbit/s  retr {e[\"sum_sent\"].get(\"retransmits\",0)}")')"; done
for P in 1 4; do printf "  WG P%-2s %s\n" $P "$(iperf3 -c 10.10.10.1 -B 10.10.10.2 -t 10 -P $P -J | python3 -c 'import json,sys;e=json.load(sys.stdin)["end"];print(f"{e[\"sum_received\"][\"bits_per_second\"]/1e6:.0f} Mbit/s")')"; done
for P in 1 4; do printf "  IPsec P%-2s %s\n" $P "$(iperf3 -c 10.10.20.1 -B 10.10.20.2 -t 10 -P $P -J | python3 -c 'import json,sys;e=json.load(sys.stdin)["end"];print(f"{e[\"sum_received\"][\"bits_per_second\"]/1e6:.0f} Mbit/s")')"; done
