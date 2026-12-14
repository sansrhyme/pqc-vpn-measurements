#!/usr/bin/env bash
# Run on B (server) after 02_generate_configs_on_A.sh.
# ===== AŞAMA 2b: [B = .141 sunucu] gelen paketi kur =====
sudo bash -s <<'EOF'
set -e
P=/tmp/b_bundle; [ -d $P ] || { echo "HATA: /tmp/b_bundle yok - önce A'da 2a'yı çalıştır"; exit 1; }
U=${SUDO_USER:-sefa}
mkdir -p /etc/wireguard /etc/swanctl/conf.d
install -m600 $P/wg0.conf $P/wg1.conf /etc/wireguard/
install -m600 $P/bench.conf /etc/swanctl/conf.d/
install -m644 $P/vpnlab.conf /etc/vpnlab.conf
install -m755 $P/mlkem-wg-responder /usr/local/sbin/
install -m644 $P/mlkem-responder.service $P/vpnlab-addrs.service /etc/systemd/system/
install -m440 $P/sudoers-vpnlab /etc/sudoers.d/vpnlab && visudo -cf /etc/sudoers.d/vpnlab >/dev/null
rm -rf $P
mkdir -p /home/$U/teztestleri/sonuclar; chown -R $U: /home/$U/teztestleri
systemctl daemon-reload
systemctl enable --now vpnlab-addrs wg-quick@wg0 wg-quick@wg1 mlkem-responder
swanctl --load-all >/dev/null
ufw status 2>/dev/null | grep -q "Status: active" && ufw allow from 192.168.6.140 >/dev/null && echo ">> ufw: A'ya izin verildi"
echo "=== B ==="
for s in vpnlab-addrs wg-quick@wg0 wg-quick@wg1 mlkem-responder strongswan; do printf "%-18s %s\n" $s "$(systemctl is-active $s)"; done
ip -br a | grep -E "wg[01]|^lo"
swanctl --list-conns | grep -E "^bench"
EOF
