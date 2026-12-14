#!/usr/bin/env bash
# Run on BOTH hosts (A = client 192.168.6.140, B = server 192.168.6.141), Ubuntu 24.04.
# Installs WireGuard tools, iperf3, socat, build tools; builds OpenSSL 3.5.4 into /opt/openssl35
# (ML-KEM-768 for the WireGuard PSK exchange) and strongSwan 6.1.0 (IKEv2 with ML-KEM, RFC 9370).
set -e
sudo apt update && sudo DEBIAN_FRONTEND=noninteractive apt install -y \
  wireguard wireguard-tools iperf3 sysstat socat tcpdump wget ethtool dmidecode bzip2 \
  build-essential pkg-config libgmp-dev libssl-dev libsystemd-dev systemd-dev
( cd /tmp && rm -rf openssl-3.5.4* \
 && wget -q https://github.com/openssl/openssl/releases/download/openssl-3.5.4/openssl-3.5.4.tar.gz \
 && tar xzf openssl-3.5.4.tar.gz && cd openssl-3.5.4 \
 && ./Configure --prefix=/opt/openssl35 --libdir=lib no-docs no-tests -Wl,-rpath,/opt/openssl35/lib >/dev/null \
 && make -j"$(nproc)" >/dev/null && sudo make install_sw >/dev/null && echo ">> OpenSSL 3.5.4 installed" )
( cd /tmp && rm -rf strongswan-6.1.0* \
 && wget -q https://download.strongswan.org/strongswan-6.1.0.tar.bz2 && tar xjf strongswan-6.1.0.tar.bz2 && cd strongswan-6.1.0 \
 && ./configure --prefix=/usr --sysconfdir=/etc --enable-systemd --enable-swanctl --disable-charon --disable-stroke \
      --enable-ml --enable-openssl --enable-gcm --enable-chapoly >/dev/null \
 && make -j"$(nproc)" >/dev/null && sudo make install >/dev/null \
 && sudo systemctl daemon-reload && sudo systemctl enable --now strongswan && echo ">> strongSwan 6.1.0 installed" )
/opt/openssl35/bin/openssl list -kem-algorithms | grep -q ML-KEM-768 && echo "OpenSSL : ML-KEM-768 OK"
sudo swanctl --list-algs | grep -q ML_KEM_768 && echo "strongSwan : ML-KEM-768 OK"
