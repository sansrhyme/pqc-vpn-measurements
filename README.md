# pqc-vpn-measurements

Measurement data, scripts and configuration files for the study of the performance impact of
**ML-KEM-768 post-quantum key exchange in WireGuard and IPsec (IKEv2/ESP) tunnels**.

> **Authors:** Sefa Kırmızı, Tahsin Köroğlu, Yiğitcan Cığır, Tuğçe Demirdelen
>
> **Related article:** submitted to *IEEE Access* (bibliographic details will be added after publication).
>
> **Archived version:** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25192660.svg)](https://doi.org/10.5281/zenodo.25192660) (all versions)

The repository contains every raw file produced by the measurement series used in the article
(13 h, 9 settings, 450 steady-state runs, 108 handshake storms, 3 600 tunnel sessions, 0 failed runs),
the scripts that produced them, the scripts that turn them into the tables and Supplementary
Information figures, and key-free examples of the WireGuard and strongSwan configurations.

---

## 1. Repository layout

```
pqc-vpn-measurements/
├── README.md                    this file
├── DATA_DICTIONARY.md           every raw/processed file and column explained
├── LICENSE                      MIT (code: scripts/)
├── LICENSE-DATA.md              CC BY 4.0 (data: data/, figures/, config/)
├── CITATION.cff, .zenodo.json   citation and Zenodo metadata
├── data/
│   ├── raw/
│   │   ├── client_A/series_kvm64/cpu<N>_mtu<M>/   per-setting results (9 folders)
│   │   ├── client_A/series_kvm64/seritest.log     complete console log of the series
│   │   ├── client_A/continuous/                   1-s CPU/network log of A + event markers
│   │   └── server_B/continuous/                   1-s CPU/network log of B + event markers
│   └── processed/               summary tables (medians, quartiles, bootstrap CIs)
├── scripts/
│   ├── setup/                   installation, key/config generation, tunnel verification
│   ├── measurement/             measurement tools (client_A/, server_B/, systemd/)
│   └── analysis/                summarize.py (tables), make_si_figures.py (SI figures)
├── config/                      example configurations with all keys removed
└── figures/                     Supplementary Information figures and captions
```

## 2. Testbed

| | Host A (client) | Host B (server) |
|---|---|---|
| Address | 192.168.6.140/22 | 192.168.6.141/22 |
| Physical CPU | Intel Xeon Gold 6326 (Ice Lake-SP), 16C/32T, 2.9 GHz | Intel Xeon Silver 4410Y (Sapphire Rapids), 12C/24T, 2.0 GHz |
| Virtualisation | QEMU/KVM (i440FX), 4 vCPU (4 sockets × 1 core), 7.7 GB RAM | same |
| CPU features visible to the guest | SSE, SSE2, SSE3, AES-NI (no SSSE3, SSE4, PCLMULQDQ, AVX/AVX2/AVX-512) | same |
| OS / kernel | Ubuntu 24.04.5 LTS, Linux 7.0.0-38-generic | same |
| Network | virtio-net, 1 Gbit/s, single L2 hop (RTT ≈ 0.25 ms) | same |

The two VMs run on different physical servers. Host clocks were NTP-synchronised; the measured
offset B − A was about 0.12 s (recorded in every `ortam.txt`), well below the 1-s sampling interval.

### Software

| Component | Version / setting |
|---|---|
| WireGuard | in-kernel module, ChaCha20-Poly1305, `wireguard-tools` from Ubuntu |
| WireGuard + PQC | ML-KEM-768 exchange with OpenSSL 3.5.4 over TCP 7777 (`socat`); PSK = SHA-256("wg-mlkem768-psk-v1" ‖ shared secret), installed as the WireGuard pre-shared key |
| IPsec | strongSwan 6.1.0 (built from source), IKEv2, `aes256gcm16-prfsha384-x25519`, ESP `aes256gcm16`, tunnel mode, PSK authentication |
| IPsec + PQC | IKEv2 `aes256gcm16-prfsha384-x25519-ke1_mlkem768` (additional key exchange, RFC 9370; ML-KEM carried in IKE_INTERMEDIATE) |
| Traffic | iperf3 (Ubuntu 24.04 package), 20 parallel TCP streams; Python socket sender for sessions |
| CPU accounting | `/proc/stat` deltas every 1 s (user + nice + system + irq + softirq + steal), per logical CPU; strongSwan `charon` utime + stime |

Tunnel addressing: WireGuard 10.10.10.0/24 (`wg0`, UDP 51820), WireGuard+PQC 10.10.11.0/24 (`wg1`,
UDP 51821), IPsec 10.10.20.1–2/32, IPsec+PQC 10.10.21.1–2/32 (loopback endpoint addresses).

## 3. Experimental design

**Settings.** Client CPUs online: 4, 2, 1 (vCPUs taken offline via sysfs; B stays at 4).
Link MTU: 400, 800, 1500 bytes on both hosts (jumbo frames did not pass the A–B path).
WireGuard interface MTU = link MTU − 60 bytes. The Supplementary Information figures (`figures/`) cover
all three client CPU settings (4, 2 and 1); the article text reports the 4- and 1-CPU settings.

**Configurations (5).** `lan` (no tunnel), `wireguard`, `wireguard+mlkem768`, `ipsec`, `ipsec+mlkem768`.

For every setting (`scripts/measurement/client_A/seritest`):

1. **Encryption check** – packet capture on the wire while each configuration carries traffic
   (`kripto_dogrulama.txt`): only ESP or WireGuard UDP is visible, no plaintext TCP/ICMP.
2. **Steady state** – iperf3 A→B, 20 parallel TCP streams, 60 s, 10 rounds; the order of the five
   configurations is reversed every second round. The first 2 s of each run are excluded from averages.
3. **Handshake storm** – the tunnel is torn down and re-established back-to-back for 60 s, 3 rounds
   (alternating order) after a 15-s warm-up. WireGuard initiations are spaced ≥ 25 ms apart to stay
   below the kernel's per-peer initiation rate limit, so ≈ 40 handshakes/s is a property of the test
   harness, not of WireGuard.
4. **Sessions** – set up tunnel → transfer 1 MB, 10 MB or 100 MB with 20 parallel TCP connections to a
   byte-counting sink on B → tear down; 20 sessions per configuration and size (4 rounds × 5, alternating
   order). Lossy condition: `tc netem delay 20ms loss 1%` on A's egress, 1 MB and 10 MB only.

**Derived metrics.** CPU-seconds per GB = mean CPU utilisation × online CPUs × duration / data
transferred. Setup time = start of tunnel establishment until the first ping reply through the tunnel.
Effective session rate = size / (setup + transfer time).

## 4. Reproducing the measurements

On both hosts (Ubuntu 24.04), from the repository root:

```bash
bash scripts/setup/01_install_dependencies.sh            # A and B
bash scripts/setup/02_generate_configs_on_A.sh           # A: keys, PSK, configs for both hosts
bash scripts/setup/03_install_on_B.sh                    # B
bash scripts/setup/04_verify_tunnels_on_A.sh             # A: tunnels, ML-KEM negotiation, bare link
bash scripts/setup/05_install_measurement_tools.sh B     # B
bash scripts/setup/05_install_measurement_tools.sh A     # A
bash scripts/setup/06_run_series_on_A.sh                 # A: MTU probe + full series in tmux
```

The scripts assume the addresses above, interface `ens7` and user `sefa`; adapt them for another testbed.
Results appear on A under `~/teztestleri/a_seri_<label>/` and the continuous logs under
`~/teztestleri/{a,b}_yerel_log/` on each host.

## 5. Reproducing the tables and figures

```bash
pip install -r scripts/analysis/requirements.txt
python3 scripts/analysis/summarize.py        # -> data/processed/*.csv
python3 scripts/analysis/make_si_figures.py  # -> figures/*.png, figures/SI_aciklamalar.md
```

Both scripts read only `data/raw/client_A/series_kvm64/`. Bootstrap intervals use a fixed seed, so the
output is identical to the files in this repository.

## 6. Limitations worth knowing before reusing the data

* **Guest CPU model.** The hypervisor exposed a reduced CPU model (SSE3 + AES-NI only). ESP (AES-256-GCM)
  therefore runs with AES-NI, while WireGuard's ChaCha20-Poly1305 runs without SIMD acceleration.
  WireGuard's higher CPU cost per GB in these data is largely a property of this environment, not of the
  protocol; with the host's AVX2/AVX-512 exposed the gap is expected to shrink or reverse.
* **WireGuard + PQC is an external-PSK construction** (ML-KEM-768 → PSK, similar in spirit to Rosenpass),
  driven by `openssl`/`socat` processes. Its setup-time and handshake costs mostly reflect this
  implementation (process start-up), not a native WireGuard PQC handshake.
* 1 Gbit/s link: at MTU ≥ 800 all tunnels are line-rate-limited; CPU metrics carry the comparison there.
* Results are from one pair of VMs; absolute values will differ on other hardware.

## 7. Security note

No private keys, pre-shared keys or passwords are included. `config/` contains examples in which all
keys are replaced by placeholders such as `<A_WG0_PRIVATE_KEY>`; `02_generate_configs_on_A.sh` creates
fresh keys. IP addresses are private (RFC 1918) lab addresses.

## 8. Licences and citation

* Code (`scripts/`): MIT – see `LICENSE`.
* Data, figures and configuration examples (`data/`, `figures/`, `config/`): CC BY 4.0 – see `LICENSE-DATA.md`.

If you use this material, please cite the article and the archived dataset (see `CITATION.cff`).

## Changelog

* **v1.1.0** – Supplementary Information figures S1–S8 and Table S1 now include the 2-CPU client setting
  (4, 2 and 1 CPUs); `make_si_figures.py` updated accordingly. Raw and processed data are unchanged.
* **v1.0.0** – Initial release.
