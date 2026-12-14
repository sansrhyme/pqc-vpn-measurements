#!/usr/bin/env bash
# Run on A (client). Generates fresh WireGuard keys, a random IKE PSK and the configuration of BOTH hosts,
# installs A side, and copies B side to /tmp/b_bundle on B. Then run 03_install_on_B.sh on B.
# ===== AŞAMA 2a: [A = .140 istemci] anahtarlar + config'ler (iki taraf için) =====
ssh -o BatchMode=yes sefa@192.168.6.141 true 2>/dev/null || { [ -f ~/.ssh/id_ed25519 ] || ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519; ssh-copy-id sefa@192.168.6.141; }
ssh -o BatchMode=yes sefa@192.168.6.141 'echo ">> B ssh: OK"' || echo "!! ssh hâlâ şifre istiyor, dur"

sudo bash -s <<'EOF'
set -e; umask 077
A=192.168.6.140; B=192.168.6.141; U=${SUDO_USER:-sefa}
W=/etc/wireguard; P=/tmp/b_bundle
rm -rf $P; mkdir -p $W $P /etc/swanctl/conf.d
k() { wg genkey > $1.key; wg pubkey < $1.key > $1.pub; }
cd $W && k a0 && k a1
cd $P && k b0 && k b1
A0=$(cat $W/a0.pub); A1=$(cat $W/a1.pub); B0=$(cat $P/b0.pub); B1=$(cat $P/b1.pub)
PSK=$(openssl rand -base64 32)

# ---------- ortak lab ayarı (test scriptleri buradan okuyacak) ----------
cat > $P/vpnlab.conf <<C
ROLE=server
A_IP=$A
B_IP=$B
LAB_USER=$U
OUTDIR=/home/$U/teztestleri/sonuclar
C
sed 's/^ROLE=server/ROLE=client/' $P/vpnlab.conf > /etc/vpnlab.conf; chmod 644 /etc/vpnlab.conf

# ---------- WireGuard ----------
wgconf() {  # $1=adres $2=port $3=özel anahtar dosyası $4=karşı pub $5=karşı ip $6=karşı tünel ip $7=PostUp satırı
cat <<C
[Interface]
Address = $1/24
ListenPort = $2
PrivateKey = $(cat $3)
$7

[Peer]
PublicKey = $4
Endpoint = $5:$2
AllowedIPs = $6/32
PersistentKeepalive = 25
C
}
wgconf 10.10.10.2 51820 $W/a0.key $B0 $B 10.10.10.1 ""                                       > $W/wg0.conf
wgconf 10.10.11.2 51821 $W/a1.key $B1 $B 10.10.11.1 "PostUp = wg set %i peer $B1 preshared-key /etc/wireguard/wg1.psk" > $W/wg1.conf
wgconf 10.10.10.1 51820 $P/b0.key $A0 $A 10.10.10.2 ""                                       > $P/wg0.conf
wgconf 10.10.11.1 51821 $P/b1.key $A1 $A 10.10.11.2 "PostUp = [ -f /etc/wireguard/wg1.psk ] && wg set %i peer $A1 preshared-key /etc/wireguard/wg1.psk || true" > $P/wg1.conf
rm -f $P/b0.key $P/b1.key $P/b0.pub $P/b1.pub

# ---------- IPsec (swanctl): klasik = x25519, PQC = x25519 + ML-KEM-768 (RFC 9370) ----------
ipsec_conf() {  # $1=ben $2=karşı $3=klasik_yerel $4=klasik_karşı $5=pqc_yerel $6=pqc_karşı
  echo "connections {"
  for c in "bench-classic aes256gcm16-prfsha384-x25519 $3 $4" "bench-pqc aes256gcm16-prfsha384-x25519-ke1_mlkem768 $5 $6"; do
    set -- $1 $2 $c; ME=$1; PE=$2; N=$3; PR=$4; L=$5; R=$6
    cat <<C
  $N {
    version = 2
    local_addrs = $ME
    remote_addrs = $PE
    proposals = $PR
    encap = no
    local {
      auth = psk
      id = $ME
    }
    remote {
      auth = psk
      id = $PE
    }
    children {
      $N {
        local_ts = $L/32
        remote_ts = $R/32
        esp_proposals = aes256gcm16
        mode = tunnel
      }
    }
  }
C
  done
  printf '}\nsecrets {\n  ike-bench {\n    id-a = %s\n    id-b = %s\n    secret = "%s"\n  }\n}\n' $A $B "$PSK"
}
ipsec_conf $A $B 10.10.20.2 10.10.20.1 10.10.21.2 10.10.21.1 > /etc/swanctl/conf.d/bench.conf
ipsec_conf $B $A 10.10.20.1 10.10.20.2 10.10.21.1 10.10.21.2 > $P/bench.conf
chmod 600 /etc/swanctl/conf.d/bench.conf

# ---------- IPsec uç adresleri (lo) - açılışta kalıcı ----------
addr_unit() { cat <<C
[Unit]
Description=VPN lab IPsec endpoint addresses on lo
Before=strongswan.service
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/sh -c 'ip addr replace $1/32 dev lo; ip addr replace $2/32 dev lo'
ExecStop=/bin/sh -c 'ip addr del $1/32 dev lo; ip addr del $2/32 dev lo'
[Install]
WantedBy=multi-user.target
C
}
addr_unit 10.10.20.2 10.10.21.2 > /etc/systemd/system/vpnlab-addrs.service
addr_unit 10.10.20.1 10.10.21.1 > $P/vpnlab-addrs.service
chmod 644 /etc/systemd/system/vpnlab-addrs.service

# ---------- B: ML-KEM yanıtlayıcı (socat servisi, B:7777) ----------
cat > $P/mlkem-wg-responder <<'R'
#!/usr/bin/env bash
# stdin: A'nın ML-KEM-768 public key'i -> stdout: ciphertext. PSK'yı türetip wg1'e uygular.
set -euo pipefail
O=/opt/openssl35/bin/openssl
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cat > "$T/pub.pem"
$O pkeyutl -encap -pubin -inkey "$T/pub.pem" -out "$T/ct.bin" -secret "$T/ss.bin" >/dev/null
umask 077
{ printf 'wg-mlkem768-psk-v1'; cat "$T/ss.bin"; } | $O dgst -sha256 -binary | base64 > /etc/wireguard/wg1.psk
P=$(wg show wg1 peers 2>/dev/null | head -1)
if [ -n "$P" ]; then wg set wg1 peer "$P" preshared-key /etc/wireguard/wg1.psk; fi
cat "$T/ct.bin"
R
cat > $P/mlkem-responder.service <<C
[Unit]
Description=ML-KEM-768 PSK responder for wg1 (lab)
Wants=network-online.target
After=network-online.target wg-quick@wg1.service
[Service]
ExecStart=/usr/bin/socat TCP-LISTEN:7777,bind=$B,reuseaddr,fork EXEC:/usr/local/sbin/mlkem-wg-responder
Restart=always
RestartSec=2
[Install]
WantedBy=multi-user.target
C

# ---------- A: wg1'i ML-KEM-768 ile açan script ----------
cat > /usr/local/sbin/wg1-pqc-up <<'R'
#!/usr/bin/env bash
# ML-KEM-768 anahtar değişimi (socat ile B:7777) -> WireGuard PSK -> wg1'i aç
set -euo pipefail
. /etc/vpnlab.conf
O=/opt/openssl35/bin/openssl
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
wg-quick down wg1 >/dev/null 2>&1 || true
t0=$(date +%s%N)
$O genpkey -algorithm ML-KEM-768 -out "$T/k.pem" 2>/dev/null
$O pkey -in "$T/k.pem" -pubout -out "$T/pub.pem"
socat -t5 - TCP:$B_IP:7777 < "$T/pub.pem" > "$T/ct.bin"
[ "$(stat -c%s "$T/ct.bin")" = 1088 ] || { echo "HATA: ciphertext alınamadı (B'de mlkem-responder çalışıyor mu?)"; exit 1; }
$O pkeyutl -decap -inkey "$T/k.pem" -in "$T/ct.bin" -secret "$T/ss.bin" >/dev/null
umask 077
{ printf 'wg-mlkem768-psk-v1'; cat "$T/ss.bin"; } | $O dgst -sha256 -binary | base64 > /etc/wireguard/wg1.psk
t1=$(date +%s%N)
echo "ML-KEM-768 değişimi: $(( (t1-t0)/1000000 )) ms | ciphertext $(stat -c%s "$T/ct.bin") bayt"
wg-quick up wg1 >/dev/null 2>&1
for i in $(seq 20); do ping -c1 -W1 -I 10.10.11.2 10.10.11.1 >/dev/null 2>&1 && break; done
ping -c 3 -I 10.10.11.2 10.10.11.1 | tail -2
wg show wg1 | grep -E "preshared|handshake"
R
chmod 755 /usr/local/sbin/wg1-pqc-up

# test scriptlerinin şifresiz sudo ihtiyacı (A)
echo "$U ALL=(root) NOPASSWD: /usr/sbin/swanctl, /usr/bin/wg, /usr/bin/wg-quick, /usr/local/sbin/*, /usr/sbin/tc, /usr/bin/tcpdump" > /etc/sudoers.d/vpnlab
chmod 440 /etc/sudoers.d/vpnlab; visudo -cf /etc/sudoers.d/vpnlab >/dev/null
cp /etc/sudoers.d/vpnlab $P/sudoers-vpnlab

mkdir -p /home/$U/teztestleri/sonuclar; chown -R $U: /home/$U/teztestleri
chown -R $U $P; chmod 700 $P
systemctl daemon-reload
systemctl enable --now vpnlab-addrs wg-quick@wg0
swanctl --load-all >/dev/null && echo ">> A config'leri yüklendi"
ufw status 2>/dev/null | grep -q "Status: active" && ufw allow from $B >/dev/null && echo ">> ufw: B'ye izin verildi"
true
EOF

# B paketini gönder ve buradaki kopyayı sil
scp -q -r /tmp/b_bundle sefa@192.168.6.141:/tmp/ && sudo rm -rf /tmp/b_bundle && echo ">> B paketi gönderildi"
