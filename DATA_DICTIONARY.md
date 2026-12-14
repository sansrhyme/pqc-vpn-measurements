# Data dictionary

File and folder names were kept exactly as produced by the measurement scripts, some of which use
Turkish words. Translation of the recurring terms:

| Term in file names / values | Meaning |
|---|---|
| `ozet` | summary |
| `istatistik` | statistics |
| `oturum` | session (set up → transfer → tear down) |
| `tur1..3` | round 1..3 |
| `ortam` | environment |
| `ayar_dogrulama` | setting verification (MTU, online CPUs, DF pings) |
| `kripto_dogrulama` | encryption verification (packet capture) |
| `yerel_log` | local (continuous) log |
| `olaylar` | events |
| `normal` / `kayipli` | normal network / lossy network (netem 20 ms delay, 1 % loss) |
| `a_` / `b_` prefix | host A (client) / host B (server) |
| `mlkem768` | ML-KEM-768 post-quantum key exchange added |

Configurations: `lan` (no tunnel), `wireguard`, `wireguard+mlkem768`, `ipsec`, `ipsec+mlkem768`.
Time stamps are local time (Europe/Istanbul, UTC+3). CPU percentages are relative to the CPUs online
at that moment (100 % = all online CPUs busy) unless the column says `core`.

---

## data/raw/client_A/series_kvm64/cpu<N>_mtu<M>/

`N` = CPUs online on the client (4, 2, 1); `M` = link MTU in bytes (400, 800, 1500); `kvm64` labels the
guest CPU model.

### `<configuration>.csv` – steady state, one row per second (10 runs × ~60 rows)

| Column | Unit | Description |
|---|---|---|
| time | | wall-clock time of the interval end |
| test | | configuration |
| run | | round number 1–10 |
| second | s | second within the run |
| throughput_mbps | Mbit/s | iperf3 sum over the 20 streams (sender side) |
| retransmits | count | TCP retransmissions in this second (sum of streams) |
| cpu_total_pct | % | A, all online CPUs: user+nice+system+irq+softirq+steal |
| cpu_user_pct, cpu_system_pct, cpu_softirq_pct, cpu_irq_pct | % | A, components of the above |
| cpu_max_core_pct | % | A, busiest logical CPU in this second |
| a_core0_pct … a_core3_pct | % | A, per logical CPU (empty when offline) |
| b_cpu_pct, b_softirq_pct | % | B, all 4 CPUs |
| b_core0_pct … b_core3_pct, b_max_core_pct | % | B, per logical CPU and busiest CPU |

### `ozet.csv` – steady state, one row per run (50 rows: 5 configurations × 10)

Averages of the per-second file excluding the first 2 s: `avg_throughput_mbps`, `avg_cpu_total_pct`,
`avg_cpu_softirq_pct`, `avg_cpu_max_core_pct`, `avg_b_cpu_pct`, `avg_b_max_core_pct`,
`avg_a_core0..3_pct`, `avg_b_core0..3_pct`; plus `options` (`P20` = 20 parallel streams), `duration_s`,
`retransmits` (total of the run) and `mbps_per_cpu_pct` (throughput / A CPU %).

### `istatistik_P20.txt`
Per configuration mean ± SD and 95 % CI of throughput and CPU over the 10 runs, and Welch t-tests
classical vs. ML-KEM (output of `vpnstat`).

### `<configuration>_handshake_tur<k>.csv` – handshake storm, one row per second (60 rows)
`handshakes` (completed in this second), A CPU columns as above, `charon_cpu_ms` (strongSwan IKE
daemon CPU time in this second on A; empty for WireGuard). `<configuration>_handshake.csv` is a copy
of the last round.

### `handshake_ozet.csv` – one row per handshake round (12 rows: 4 configurations × 3)

| Column | Unit | Description |
|---|---|---|
| condition | | `normal` |
| duration_s | s | storm length (60) |
| handshakes_total, handshakes_per_s | | completed handshakes (rate excludes the first 2 s) |
| avg_cpu_total_pct | % | A, all online CPUs |
| a_cpu_ms_per_handshake, b_cpu_ms_per_handshake | ms | whole-system CPU time per handshake on A / B |
| a_charon_ms_per_handshake, b_charon_ms_per_handshake | ms | strongSwan `charon` CPU time per handshake (IPsec only) |

### `<configuration>_oturum.csv` – sessions, one row per session (100 rows)

| Column | Unit | Description |
|---|---|---|
| size | | 1M, 10M, 100M (IEC: MiB) |
| condition | | `normal` or `kayipli` (lossy) |
| run | | session number within its block of 5 |
| setup_ms | ms | tunnel establishment until first ping reply through the tunnel |
| transfer_ms | ms | transfer of `size` over 20 parallel TCP connections until B confirms the byte count |
| total_ms | ms | setup + transfer |
| effective_mbps | Mbit/s | size / total time |
| cpu_ms | ms | A whole-system CPU time during the session (10-ms tick resolution) |
| paralel, mtu | | parallel connections (20) and link MTU |

### Other files
* `oturum_ozet.txt` – session averages and PQC effect per size/condition (output of `oturumozet`).
* `ortam.txt` – kernel, CPU model and flags, kernel crypto drivers, OpenSSL `speed` results for X25519
  and ML-KEM-768 at this CPU setting, B's CPU, A–B clock offset.
* `ayar_dogrulama.txt` – MTU on both hosts, online CPUs, DF ping with the largest packet through each tunnel.
* `kripto_dogrulama.txt` – packet capture on the wire per configuration: total / ESP / WireGuard UDP /
  plaintext TCP 5201 / plaintext ICMP packet counts, plus sample packets.

### `seritest.log`
Full console output of the 13-h series in chronological order.

---

## data/raw/{client_A,server_B}/continuous/

### `a_cpulog_<date>.csv`, `b_cpulog_<date>.csv` – one row per second for the whole series

| Column | Unit | Description |
|---|---|---|
| time, epoch | | local time (ms) and Unix time |
| ens7_mtu | bytes | link MTU at that moment |
| online_cpus | | CPUs online |
| cpu_pct, user_pct, system_pct, softirq_pct, irq_pct, steal_pct | % | whole host; `steal` = time taken by the hypervisor (≈ 0 throughout) |
| core0_pct … core47_pct | % | per logical CPU; only cores 0–3 exist, the rest are empty hot-plug slots |
| charon_pct | % of one CPU | strongSwan `charon` |
| ens7_rx/tx_mbps, wg0_rx/tx_mbps, wg1_rx/tx_mbps | Mbit/s | interface traffic (negative/empty values occur when an interface was re-created) |

### `a_olaylar.csv`, `b_olaylar.csv` – event markers, identical on both hosts
`time, label, cpu<N>, mtu<M>, event`. Events mark the start/end of each setting and phase
(`AYAR BASLIYOR` = setting starts, `SIFRELEME DOGRULAMASI` = encryption check, `1) SUREKLI TUNEL` = steady
state, `2) HANDSHAKE`, `3a) OTURUM normal`, `3b) OTURUM kayipli`, `AYAR BITTI` = setting finished).
Use them to align the server log with the client's results.

---

## data/processed/ (produced by `scripts/analysis/summarize.py`)

| File | Content |
|---|---|
| `steady_state_summary.csv` | per CPU × MTU × configuration: median and quartiles of throughput, A CPU %, A busiest core %, B CPU %, CPU-s/GB on A and B; median retransmissions/s |
| `handshake_summary.csv` | median, min, max over the 3 rounds of handshakes/s and CPU ms per handshake (system and `charon`, A and B) |
| `session_summary.csv` | per configuration × size × network: median and quartiles of setup, transfer, total time, effective rate, CPU ms |
| `setup_time_summary.csv` | setup time pooled over sizes (normal n = 60, lossy n = 40) |
| `pqc_effect_summary.csv` | ML-KEM vs. classical change (%) with 95 % bootstrap CI: steady-state CPU/GB (A, B) and throughput; session effective rate |
