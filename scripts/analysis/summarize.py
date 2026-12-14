#!/usr/bin/env python3
"""Builds the processed summary tables (data/processed/*.csv) from the raw measurement files.

Usage (from the repository root):
    python3 scripts/analysis/summarize.py [data/raw/client_A/series_kvm64] [data/processed]

All statistics are medians with first/third quartiles over the repetitions of each setting.
PQC effects are ratios of medians (PQC / classical - 1) with 95 % percentile-bootstrap confidence
intervals (4000 resamples, fixed seed) so that the published numbers can be reproduced exactly.
"""
import os, re, sys
import numpy as np, pandas as pd

SER = sys.argv[1] if len(sys.argv) > 1 else "data/raw/client_A/series_kvm64"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
os.makedirs(OUT, exist_ok=True)
VPN = ["wireguard", "wireguard+mlkem768", "ipsec", "ipsec+mlkem768"]
PAIRS = [("wireguard", "wireguard+mlkem768"), ("ipsec", "ipsec+mlkem768")]
B_CPUS = 4  # server B always ran with 4 vCPUs
rng = np.random.default_rng(1)

def q(s):
    s = pd.to_numeric(s, errors="coerce").dropna()
    return s.median(), s.quantile(.25), s.quantile(.75)

def boot(a, b, n=4000):
    a, b = np.asarray(a, float), np.asarray(b, float)
    bs = [np.median(rng.choice(b, len(b))) / np.median(rng.choice(a, len(a))) - 1 for _ in range(n)]
    return 100 * (np.median(b) / np.median(a) - 1), 100 * np.percentile(bs, 2.5), 100 * np.percentile(bs, 97.5)

sets = []
for d in sorted(os.listdir(SER)):
    m = re.fullmatch(r"cpu(\d+)_mtu(\d+)", d)
    if m: sets.append((int(m[1]), int(m[2]), os.path.join(SER, d)))

st, hs, ot = [], [], []
for n, mtu, d in sets:
    o = pd.read_csv(f"{d}/ozet.csv").assign(client_cpus=n, mtu_bytes=mtu)
    o["client_cpu_s_per_GB"] = o.avg_cpu_total_pct / 100 * n / (o.avg_throughput_mbps / 8000)
    o["server_cpu_s_per_GB"] = o.avg_b_cpu_pct / 100 * B_CPUS / (o.avg_throughput_mbps / 8000)
    st.append(o)
    hs.append(pd.read_csv(f"{d}/handshake_ozet.csv").assign(client_cpus=n, mtu_bytes=mtu))
    for t in VPN: ot.append(pd.read_csv(f"{d}/{t}_oturum.csv").assign(client_cpus=n, mtu_bytes=mtu))
st, hs, ot = pd.concat(st), pd.concat(hs), pd.concat(ot)
KEY = ["client_cpus", "mtu_bytes"]

# --- steady state (iperf3 -P 20, 60 s x 10 rounds)
rows = []
for (n, mtu, t), g in st.groupby(KEY + ["test"]):
    r = dict(client_cpus=n, mtu_bytes=mtu, configuration=t, n_runs=len(g))
    for k, name in [("avg_throughput_mbps", "throughput_mbps"), ("avg_cpu_total_pct", "client_cpu_pct"),
                    ("avg_cpu_max_core_pct", "client_busiest_core_pct"), ("avg_b_cpu_pct", "server_cpu_pct"),
                    ("client_cpu_s_per_GB", "client_cpu_s_per_GB"), ("server_cpu_s_per_GB", "server_cpu_s_per_GB")]:
        r[f"{name}_median"], r[f"{name}_q1"], r[f"{name}_q3"] = q(g[k])
    r["tcp_retransmits_per_s_median"] = g.retransmits.median() / g.duration_s.median()
    rows.append(r)
pd.DataFrame(rows).round(3).to_csv(f"{OUT}/steady_state_summary.csv", index=False)

# --- handshake storms (60 s x 3 rounds)
rows = []
for (n, mtu, t), g in hs.groupby(KEY + ["test"]):
    r = dict(client_cpus=n, mtu_bytes=mtu, configuration=t, n_rounds=len(g))
    for k in ["handshakes_per_s", "a_cpu_ms_per_handshake", "b_cpu_ms_per_handshake", "a_charon_ms_per_handshake", "b_charon_ms_per_handshake"]:
        nm = k.replace("a_", "client_").replace("b_", "server_")
        r[f"{nm}_median"], r[f"{nm}_min"], r[f"{nm}_max"] = pd.to_numeric(g[k], errors="coerce").median(), pd.to_numeric(g[k], errors="coerce").min(), pd.to_numeric(g[k], errors="coerce").max()
    rows.append(r)
pd.DataFrame(rows).round(3).to_csv(f"{OUT}/handshake_summary.csv", index=False)

# --- sessions (set up -> transfer with 20 parallel TCP connections -> tear down)
rows = []
for (n, mtu, t, size, cond), g in ot.groupby(KEY + ["test", "size", "condition"]):
    r = dict(client_cpus=n, mtu_bytes=mtu, configuration=t, size=size, network=("lossy_20ms_1pct" if cond == "kayipli" else "normal"), n_sessions=len(g))
    for k in ["setup_ms", "transfer_ms", "total_ms", "effective_mbps", "cpu_ms"]:
        r[f"{k}_median"], r[f"{k}_q1"], r[f"{k}_q3"] = q(g[k])
    rows.append(r)
pd.DataFrame(rows).round(3).to_csv(f"{OUT}/session_summary.csv", index=False)

# --- setup time pooled over session sizes (as in the setup-time figure)
rows = []
for (n, mtu, t, cond), g in ot.groupby(KEY + ["test", "condition"]):
    md, q1, q3 = q(g.setup_ms)
    rows.append(dict(client_cpus=n, mtu_bytes=mtu, configuration=t, network=("lossy_20ms_1pct" if cond == "kayipli" else "normal"),
                     n_sessions=len(g), setup_ms_median=md, setup_ms_q1=q1, setup_ms_q3=q3))
pd.DataFrame(rows).round(3).to_csv(f"{OUT}/setup_time_summary.csv", index=False)

# --- PQC effects with bootstrap CIs
rows = []
for (n, mtu), g in st.groupby(KEY):
    for a, b in PAIRS:
        for k, nm in [("client_cpu_s_per_GB", "client_cpu_per_GB"), ("server_cpu_s_per_GB", "server_cpu_per_GB"), ("avg_throughput_mbps", "throughput")]:
            e, lo, hi = boot(g[g.test == a][k], g[g.test == b][k])
            rows.append(dict(test="steady_state", client_cpus=n, mtu_bytes=mtu, protocol=a, metric=nm, size="", network="",
                             pqc_change_pct=e, ci95_low_pct=lo, ci95_high_pct=hi))
for (n, mtu, size, cond), g in ot.groupby(KEY + ["size", "condition"]):
    for a, b in PAIRS:
        e, lo, hi = boot(g[g.test == a].effective_mbps, g[g.test == b].effective_mbps)
        rows.append(dict(test="session", client_cpus=n, mtu_bytes=mtu, protocol=a, metric="effective_throughput", size=size,
                         network=("lossy_20ms_1pct" if cond == "kayipli" else "normal"), pqc_change_pct=e, ci95_low_pct=lo, ci95_high_pct=hi))
pd.DataFrame(rows).round(2).to_csv(f"{OUT}/pqc_effect_summary.csv", index=False)
print("written:", sorted(os.listdir(OUT)))
