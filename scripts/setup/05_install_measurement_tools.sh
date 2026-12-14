#!/usr/bin/env bash
# Installs the measurement tools from this repository. Run from the repository root.
#   on A: bash scripts/setup/05_install_measurement_tools.sh A
#   on B: bash scripts/setup/05_install_measurement_tools.sh B
set -e
M=scripts/measurement
case ${1:-} in
 A) for f in vpntest vpnstat oturumozet cpusampler cpulog paralelgonder seritest; do sudo install -m755 $M/client_A/$f /usr/local/bin/; done
    for f in hstest oturumtest kriptokontrol mtuayar wgmtu mtubul cpukisit wg1-pqc-up; do sudo install -m755 $M/client_A/$f /usr/local/sbin/; done
    sudo install -m644 $M/systemd/cpulog.service /etc/systemd/system/ ;;
 B) sudo install -m755 $M/server_B/cpusampler $M/server_B/cpulog /usr/local/bin/
    sudo install -m755 $M/server_B/blob-count $M/server_B/mtuayar $M/server_B/wgmtu $M/server_B/mlkem-wg-responder /usr/local/sbin/
    sudo install -m644 $M/systemd/cpulog.service $M/systemd/blob-sink.service /etc/systemd/system/ ;;
 *) echo "usage: $0 A|B"; exit 1 ;;
esac
# WireGuard interface MTU = link MTU - 60 on every wg-quick up
for c in /etc/wireguard/wg0.conf /etc/wireguard/wg1.conf; do sudo grep -q wgmtu $c || sudo sed -i '/^\[Interface\]/a PostUp = /usr/local/sbin/wgmtu %i' $c; done
sudo systemctl daemon-reload
[ "$1" = B ] && sudo systemctl enable --now blob-sink
sudo systemctl enable --now cpulog
echo ">> measurement tools installed on $1"
