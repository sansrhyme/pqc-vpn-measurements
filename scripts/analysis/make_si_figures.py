"""Regenerates the Supplementary Information figures (Table S1 image, Figures S1-S8; client with 4, 2 and 1 CPUs)
and their captions (SI_aciklamalar.md, captions.json) from the raw data.

Usage (from the repository root):
    python3 scripts/analysis/make_si_figures.py [data/raw/client_A/series_kvm64] [figures]
Labels and captions are in Turkish, as in the submitted Supplementary Information.
"""
import os, sys, textwrap, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

SER = sys.argv[1] if len(sys.argv) > 1 else "data/raw/client_A/series_kvm64"
OUT = sys.argv[2] if len(sys.argv) > 2 else "figures"; os.makedirs(OUT, exist_ok=True)
WG, IP, LAN, TXT, TXT2, GRID, SURF = "#2a78d6", "#eb6834", "#8a8984", "#0b0b0b", "#3a3936", "#e6e5e1", "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": "#52514e",
    "xtick.color": "#52514e", "ytick.color": "#52514e", "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6,
    "axes.axisbelow": True, "figure.facecolor": "white", "axes.facecolor": SURF, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "savefig.dpi": 300})
CMAP = LinearSegmentedColormap.from_list("v", ["#fcfcfb", "#cfe0f5", "#7fb0ea", "#2a78d6", "#164a8a"])
TESTS = ["lan", "wireguard", "wireguard+mlkem768", "ipsec", "ipsec+mlkem768"]; VPN = TESTS[1:]
LBL = {"lan": "LAN", "wireguard": "WireGuard", "wireguard+mlkem768": "WG+ML-KEM", "ipsec": "IPsec", "ipsec+mlkem768": "IPsec+ML-KEM"}
COL = {"lan": LAN, "wireguard": WG, "wireguard+mlkem768": WG, "ipsec": IP, "ipsec+mlkem768": IP}
PQ = lambda t: "mlkem" in t
CPUS, MTUS = [4, 2, 1], [400, 800, 1500]
SETS = [(n, m) for n in CPUS for m in MTUS]
SL = lambda n, m: f"{n} çek.\nMTU {m}"
rng = np.random.default_rng(1)
CAPS = []
f1 = lambda v: f"{v:.1f}".replace(".", ",").replace("-", "−")
f0 = lambda v: f"{v:.0f}"

def panel(ax, k): ax.text(-.02, 1.06, f"({'abcdefghi'[k]})", transform=ax.transAxes, fontsize=11, fontweight="bold", color=TXT, ha="right", va="bottom")
def finish(fig, name, no, title, body, rect_top=1.0):
    """SI düzeni: şeklin içinde başlık yok; altta kalın 'Şekil Sx. Başlık.' ve açıklama."""
    h, w = fig.get_figheight(), fig.get_figwidth(); W = int(w * 15.3)
    tl = textwrap.wrap(f"{no if no.startswith('Tablo') else 'Şekil ' + no}. {title}", width=int(w * 13.6)); bl = textwrap.wrap(body, width=W)
    fig.tight_layout(rect=(0, 0, 1, rect_top))
    fig.savefig(f"{OUT}/{name}.png", bbox_inches="tight"); plt.close(fig)
    CAPS.append((no, title, body)); print(name, len(tl) + len(bl), "satır")
def sty(t): return dict(ls="--" if PQ(t) else "-", marker="o", mfc="white" if PQ(t) else COL[t], color=COL[t], ms=5, lw=1.4)
def barkw(t, lw=1.0): return dict(color="white", edgecolor=COL[t], hatch="///", lw=lw) if PQ(t) else dict(color=COL[t], lw=0)
def leg_tests(ax, tests=TESTS, **kw): ax.legend([Line2D([], [], **sty(t)) for t in tests], [LBL[t] for t in tests], **kw)
def leg_bars(ax, tests=VPN, **kw):
    ax.legend([Patch(facecolor="white", edgecolor=COL[t], hatch="///") if PQ(t) else Patch(color=COL[t]) for t in tests], [LBL[t] for t in tests], **kw)
def setx(ax, fs=8):
    ax.set_xticks(range(len(SETS))); ax.set_xticklabels([SL(n, m) for n, m in SETS], fontsize=fs)
    for b in range(3, len(SETS), 3): ax.axvline(b - .5, color=GRID, lw=1.2)
def diff_ci(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    bs = [np.median(rng.choice(b, len(b))) / np.median(rng.choice(a, len(a))) - 1 for _ in range(4000)]
    return 100 * (np.median(b) / np.median(a) - 1), 100 * np.percentile(bs, 2.5), 100 * np.percentile(bs, 97.5)

# ---------------- veri
st, hs, ot = [], [], []
for n, m in SETS:
    d = f"{SER}/cpu{n}_mtu{m}"
    o = pd.read_csv(f"{d}/ozet.csv").assign(cpus=n, mtu=m)
    o["a_ms_gb"] = o.avg_cpu_total_pct / 100 * n * 1000 / (o.avg_throughput_mbps / 8000)
    o["b_ms_gb"] = o.avg_b_cpu_pct / 100 * 4 * 1000 / (o.avg_throughput_mbps / 8000)
    st.append(o); hs.append(pd.read_csv(f"{d}/handshake_ozet.csv").assign(cpus=n, mtu=m))
    for t in VPN: ot.append(pd.read_csv(f"{d}/{t}_oturum.csv").assign(cpus=n, mtu=m))
st, hs, ot = pd.concat(st), pd.concat(hs), pd.concat(ot)
S = lambda df, n, m, t: df[(df.cpus == n) & (df.mtu == m) & (df.test == t)]
med = lambda df, n, m, t, k: S(df, n, m, t)[k].median()
COMMON = ("A (istemci, 192.168.6.140) ile B (sunucu, 192.168.6.141) aynı 1 Gbit/s ağ kesimindeki iki KVM sanal makinesidir "
          "(A: Xeon Gold 6326, B: Xeon Silver 4410Y; konuğa açılan CPU modeli yalnız SSE3 ve AES-NI içerir, bkz. Tablo S1). ")
MTUNOTE = "MTU iki uçta birlikte ayarlanmış, WireGuard arayüz MTU'su MTU − 60 bayt alınmıştır. "

# ---------------- Tablo S1: ortam
rows = [("Rol", "A: istemci (testleri yürütür, CPU logu)", "B: sunucu (iperf3, veri alıcısı, ML-KEM yanıtlayıcı)"),
        ("Fiziksel işlemci", "Intel Xeon Gold 6326 (Ice Lake-SP, Sunny Cove), 16Ç/32T, 2,9 GHz", "Intel Xeon Silver 4410Y (Sapphire Rapids, Golden Cove), 12Ç/24T, 2,0 GHz"),
        ("Sanallaştırma", "QEMU/KVM, i440FX, 4 vCPU (4 soket × 1 çekirdek), 7,7 GB", "QEMU/KVM, i440FX, 4 vCPU (4 soket × 1 çekirdek), 7,7 GB"),
        ("Konuğa açık CPU özellikleri", "SSE, SSE2, SSE3, AES-NI (SSSE3, SSE4, PCLMULQDQ, AVX* yok)", "SSE, SSE2, SSE3, AES-NI (SSSE3, SSE4, PCLMULQDQ, AVX* yok)"),
        ("Çekirdek sayısı (deney)", "4, 2 ve 1 (diğer vCPU'lar çevrimdışı)", "4 (sabit)"),
        ("İşletim sistemi", "Ubuntu 24.04.5, Linux 7.0.0-38", "Ubuntu 24.04.5, Linux 7.0.0-38"),
        ("Ağ", "virtio-net, 1 Gbit/s, tek hop; MTU 400 / 800 / 1500 (jumbo yolda geçmedi)", "virtio-net, 1 Gbit/s"),
        ("WireGuard", "Linux çekirdek modülü, ChaCha20-Poly1305", "aynı"),
        ("WireGuard + PQC", "ML-KEM-768 (OpenSSL 3.5.4) → SHA-256 → WireGuard PSK", "aynı (socat yanıtlayıcı, TCP 7777)"),
        ("IPsec", "strongSwan 6.1.0, IKEv2 X25519, ESP AES-256-GCM, tünel kipi", "aynı"),
        ("IPsec + PQC", "IKEv2 X25519 + ML-KEM-768 (RFC 9370, ek anahtar değişimi)", "aynı"),
        ("Ölçüm araçları", "iperf3 (-P 20), /proc/stat (1 sn), charon /proc/<pid>/stat", "/proc/stat (1 sn), charon CPU")]
fig, ax = plt.subplots(figsize=(13, 4.6)); ax.axis("off")
tb = ax.table(cellText=[r for r in rows], colLabels=["Özellik", "A (192.168.6.140)", "B (192.168.6.141)"], loc="center",
              cellLoc="left", colWidths=[.18, .41, .41])
tb.auto_set_font_size(False); tb.set_fontsize(8.2); tb.scale(1, 1.55)
for (r, c), cell in tb.get_celld().items():
    cell.set_edgecolor(GRID)
    if r == 0: cell.set_text_props(fontweight="bold", color=TXT); cell.set_facecolor("#eef3fb")
    elif c == 0: cell.set_text_props(fontweight="bold", color=TXT)
finish(fig, "Tablo_S1_ortam", "Tablo S1", "Deney ortamı ve yazılım yapılandırması.",
  "Her iki uç da farklı fiziksel sunucularda çalışan QEMU/KVM sanal makinesidir. Konuğa açılan CPU modeli, fiziksel "
  "işlemcilerin AVX2/AVX-512 ve PCLMULQDQ desteğini gizlediğinden, çekirdek içi WireGuard şifrelemesi (ChaCha20-Poly1305) SIMD "
  "hızlandırması olmadan, IPsec ESP şifrelemesi (AES-256-GCM) ise AES-NI ile çalışmıştır. OpenSSL speed ölçümüne göre bu ortamda "
  "ML-KEM-768 anahtar üretimi ~43 µs, kapsülleme ~25 µs, açma ~37 µs; X25519 ise ~42 µs sürmektedir.")

# ---------------- S1 throughput
fig, axs = plt.subplots(1, 3, figsize=(15, 4.1), sharey=True)
for j, n in enumerate(CPUS):
    ax = axs[j]
    for t in TESTS:
        y = np.array([med(st, n, m, t, "avg_throughput_mbps") for m in MTUS])
        lo = np.array([S(st, n, m, t).avg_throughput_mbps.quantile(.25) for m in MTUS]); hi = np.array([S(st, n, m, t).avg_throughput_mbps.quantile(.75) for m in MTUS])
        ax.errorbar(range(3), y, yerr=[y - lo, hi - y], capsize=2, elinewidth=.7, **sty(t))
        if t in ("ipsec", "wireguard", "lan"): ax.text(-.1, y[0], f0(y[0]), fontsize=7.5, color=COL[t], va="center", ha="right")
    ax.set_xticks(range(3)); ax.set_xticklabels([f"MTU {m}" for m in MTUS]); ax.set_ylim(350, 980); ax.set_xlim(-.45, 2.2)
    ax.set_title(f"A: {n} çekirdek", loc="left", fontsize=10, color=TXT); panel(ax, j)
axs[0].set_ylabel("throughput (Mbit/s)"); leg_tests(axs[0], loc="lower right", fontsize=8)
v = lambda n, m, t: med(st, n, m, t, "avg_throughput_mbps")
finish(fig, "Sekil_S1_throughput", "S1", "MTU ve istemci çekirdek sayısına göre sürekli tünel throughput'u.",
  f"(a) A'da 4, (b) 2, (c) 1 çekirdek açıkken A→B yönünde iperf3 ile 20 paralel TCP akışı, 60 sn × 10 tur (beş senaryonun sırası "
  f"her turda tersine çevrilerek). Her tur için ilk 2 sn (TCP yavaş başlangıcı) dışlanarak ortalama alınmış; işaretler 10 turun medyanı, hata çubukları "
  f"çeyrekler arası aralıktır (IQR; çoğu işaretten küçüktür). Boş işaret ve kesikli çizgi ML-KEM-768'li yapılandırmadır. " + MTUNOTE +
  f"MTU 1500'de tüm tüneller hattı doldurmaktadır (4 çekirdek: WireGuard {f0(v(4,1500,'wireguard'))}, IPsec {f0(v(4,1500,'ipsec'))} Mbit/s). "
  f"MTU 400'de IPsec, WireGuard'ın gerisinde kalmaktadır (4 çekirdek: {f0(v(4,400,'ipsec'))} / {f0(v(4,400,'wireguard'))}; "
  f"2 çekirdek: {f0(v(2,400,'ipsec'))} / {f0(v(2,400,'wireguard'))}; 1 çekirdek: {f0(v(1,400,'ipsec'))} / {f0(v(1,400,'wireguard'))} Mbit/s). "
  f"IPsec'in 4 ve 2 çekirdekteki değeri aynıdır, düşüş yalnız tek çekirdekte görülür; nedeni Şekil S3'te gösterilmiştir.", rect_top=.97)

# ---------------- S2 GB başına CPU
fig, axs = plt.subplots(2, 3, figsize=(15, 6.8))
for r, (k, side) in enumerate([("a_ms_gb", "A (gönderen)"), ("b_ms_gb", "B (alan, 4 vCPU)")]):
    ymax = max(med(st, n, m, t, k) for n, m in SETS for t in TESTS) / 1000 * 1.08
    for j, n in enumerate(CPUS):
        ax = axs[r, j]
        for t in TESTS: ax.plot(range(3), [med(st, n, m, t, k) / 1000 for m in MTUS], **sty(t))
        ax.set_xticks(range(3)); ax.set_xticklabels([f"MTU {m}" for m in MTUS]); ax.set_ylim(0, ymax)
        ax.set_title(f"{side} — A {n} çekirdek", loc="left", fontsize=9.5, color=TXT); panel(ax, 3 * r + j)
    axs[r, 0].set_ylabel("CPU-saniye / GB")
leg_tests(axs[0, 2], loc="upper right", fontsize=8)
g = lambda n, m, t, k: med(st, n, m, t, k) / 1000
finish(fig, "Sekil_S2_gb_basina_cpu", "S2", "Aktarılan veri başına CPU maliyeti.",
  "GB başına CPU-saniye = (ortalama CPU kullanımı × çevrimiçi çekirdek sayısı × süre) / aktarılan veri; CPU kullanımı /proc/stat'tan 1 sn "
  "aralıkla, user + system + irq + softirq + steal olarak alınmıştır. (a–c) istemci A, (d–f) sunucu B; sütunlar A'daki çekirdek "
  "sayısıdır (4, 2, 1). Değerler Şekil S1'deki koşuların 10 tur medyanıdır. MTU küçüldükçe paket başına sabit maliyet nedeniyle tüm yolların "
  f"maliyeti artmaktadır. MTU 1500'de A'da IPsec {f1(g(4,1500,'ipsec','a_ms_gb'))}, WireGuard {f1(g(4,1500,'wireguard','a_ms_gb'))} "
  f"CPU-sn/GB (4 çekirdek); B'de sırasıyla {f1(g(4,1500,'ipsec','b_ms_gb'))} ve {f1(g(4,1500,'wireguard','b_ms_gb'))}. Bu fark büyük "
  "ölçüde konuk CPU modelinde ChaCha20-Poly1305'in SIMD'siz, AES-GCM'nin AES-NI ile çalışmasından kaynaklanır (Tablo S1).", rect_top=.98)

# ---------------- S3 darboğaz
fig, axs = plt.subplots(2, 1, figsize=(13, 7.6)); w = .16
for i, t in enumerate(TESTS):
    xs = np.arange(9) + (i - 2) * w
    axs[0].bar(xs, [med(st, n, m, t, "avg_cpu_max_core_pct") for n, m in SETS], w, **barkw(t, .9))
    axs[1].bar(xs, [med(st, n, m, t, "retransmits") / 60 for n, m in SETS], w, **barkw(t, .9))
for k, ax in enumerate(axs): setx(ax); panel(ax, k)
axs[0].axhline(100, color="#52514e", lw=.8, ls=":"); axs[0].set_ylim(0, 110); axs[0].set_ylabel("A'da en yoğun çekirdek (%)")
axs[1].set_ylabel("TCP yeniden iletim / sn"); axs[1].set_ylim(0, 480)
leg_bars(axs[1], TESTS, loc="upper right", fontsize=7.5, ncol=2)
finish(fig, "Sekil_S3_darbogaz", "S3", "Darboğaz göstergeleri: istemcide tek çekirdek doygunluğu ve TCP yeniden iletimi.",
  "(a) A'daki en yoğun mantıksal çekirdeğin 60 sn'lik ortalama meşguliyeti (saniyelik en yüksek çekirdek değerlerinin ortalaması), "
  "(b) 20 akışın toplam TCP yeniden iletim sayısının saniyeye bölünmüş hali; her ikisi de 10 tur medyanıdır. IPsec gönderim işini A'da "
  f"tek çekirdekte toplar; MTU 400'de 4 ve 2 çekirdekte de bu çekirdek %{f0(med(st,4,400,'ipsec','avg_cpu_max_core_pct'))}'e ulaşır ve "
  f"Şekil S1'deki throughput düşüşü buradan kaynaklanır. WireGuard yükü çekirdeklere dağıtır (MTU 400'de en yoğun çekirdek 4 çekirdekte "
  f"%{f0(med(st,4,400,'wireguard','avg_cpu_max_core_pct'))}, 2 çekirdekte %{f0(med(st,2,400,'wireguard','avg_cpu_max_core_pct'))}); tek çekirdekte MTU 400'de "
  f"%{f0(med(st,1,400,'wireguard','avg_cpu_max_core_pct'))}'ya ulaşır. LAN'daki yüksek yeniden iletim, şifrelemesiz trafiğin hattı en "
  "yüksek hızda zorlamasıyla paylaşılan kuyruğun taşmasını yansıtır.", rect_top=.97)

# ---------------- S4 ısı haritası
fig, axs = plt.subplots(3, 3, figsize=(13, 9.9))
for i, n in enumerate(CPUS):
    for j, m in enumerate(MTUS):
        ax = axs[i, j]
        d = st[(st.cpus == n) & (st.mtu == m)].groupby("test").median(numeric_only=True).reindex(TESTS)
        M = d[[f"avg_a_core{k}_pct" for k in range(4)] + [f"avg_b_core{k}_pct" for k in range(4)]].values.astype(float); M[:, n:4] = np.nan
        ax.imshow(M, cmap=CMAP, vmin=0, vmax=100, aspect="auto"); ax.grid(False)
        for a in range(5):
            for b in range(8):
                vv = M[a, b]; ax.text(b, a, "—" if np.isnan(vv) else f"{vv:.0f}", ha="center", va="center", fontsize=7,
                                      color="#b0afab" if np.isnan(vv) else ("white" if vv > 55 else TXT))
        ax.axvline(3.5, color="white", lw=3)
        ax.set_xticks(range(8)); ax.set_xticklabels([f"A{k}" for k in range(4)] + [f"B{k}" for k in range(4)], fontsize=7.5)
        ax.set_yticks(range(5)); ax.set_yticklabels([LBL[t] for t in TESTS] if j == 0 else [], fontsize=8)
        ax.set_title(f"A {n} çekirdek — MTU {m}", loc="left", fontsize=9.5, color=TXT); panel(ax, 3 * i + j)
body = ("Her hücre, ilgili mantıksal çekirdeğin 60 sn'lik ortalama meşguliyetinin (%) 10 tur medyanıdır; A0–A3 istemci, B0–B3 sunucu "
  "çekirdekleridir, '—' çevrimdışı bırakılmış çekirdektir. (a–c) A'da 4, (d–f) 2, (g–i) 1 çekirdek; sütunlar MTU 400, 800 ve 1500. "
  "IPsec, A'da yükü tek çekirdekte (A0) toplar, WireGuard açık olan tüm çekirdeklere dağıtır. B'de her iki protokolde de ağ kartı kesmelerini alan "
  "B0 en yoğun çekirdektir ve WireGuard B'de daha fazla CPU kullanır. Klasik ve ML-KEM'li satırlar aynı deseni gösterir.")
W = int(13 * 15.3); tl = textwrap.wrap("Şekil S4. Yükün istemci ve sunucu mantıksal çekirdeklerine dağılımı.", width=int(13 * 13.6)); bl = textwrap.wrap(body, width=W)
fig.subplots_adjust(top=.96, hspace=.38, wspace=.05, bottom=.10, left=.08, right=.99)
cb = fig.colorbar(plt.cm.ScalarMappable(cmap=CMAP, norm=plt.Normalize(0, 100)), cax=fig.add_axes([.35, .04, .3, .01]), orientation="horizontal")
cb.set_label("çekirdek meşguliyeti (%)", color="#52514e"); cb.outline.set_visible(False)
fig.savefig(f"{OUT}/Sekil_S4_cekirdek_dagilimi.png", bbox_inches="tight"); plt.close(fig); CAPS.append(("S4", "Yükün istemci ve sunucu mantıksal çekirdeklerine dağılımı.", body)); print("S4")

# ---------------- S5 PQC CPU farkı
fig, axs = plt.subplots(2, 1, figsize=(13, 7.6), sharey=True); allv = []
for c, (k, side) in enumerate([("a_ms_gb", "A (istemci)"), ("b_ms_gb", "B (sunucu)")]):
    ax = axs[c]
    for i, (a, b, colr) in enumerate([("wireguard", "wireguard+mlkem768", WG), ("ipsec", "ipsec+mlkem768", IP)]):
        for j, (n, m) in enumerate(SETS):
            d = st[(st.cpus == n) & (st.mtu == m)]; md, lo, hi = diff_ci(d[d.test == a][k], d[d.test == b][k]); allv.append(md); x = j + (i - .5) * .3
            ax.errorbar(x, md, yerr=[[md - lo], [hi - md]], fmt="o", color=colr, mfc="white", ms=5, capsize=2.5, lw=1.1,
                        label=("WireGuard" if i == 0 else "IPsec") if j == 0 else None)
    ax.axhline(0, color="#52514e", lw=.8); ax.axhspan(-5, 5, color=GRID, alpha=.5, lw=0); setx(ax)
    ax.set_title(side, loc="left", fontsize=10, color=TXT); panel(ax, c)
axs[0].set_ylabel("PQC − klasik, CPU-sn/GB (%)"); axs[0].legend(loc="upper left")
finish(fig, "Sekil_S5_pqc_cpu_farki", "S5", "ML-KEM-768'in veri aktarımı sırasındaki CPU maliyetine etkisi.",
  "GB başına CPU maliyetinin (Şekil S2) ML-KEM'li yapılandırmada klasik yapılandırmaya göre yüzde farkı; (a) istemci A, (b) sunucu B. "
  "İşaret, 10'a karşı 10 turun medyan oranından hesaplanan farktır; hata çubukları 4000 bootstrap yeniden örneklemesiyle elde edilen "
  f"%95 güven aralığıdır. Gri bant ±%5'i gösterir. Tüm medyan farklar {f1(min(allv))} ile +{f1(max(allv))} arasındadır ve yönleri "
  "tutarsızdır. ML-KEM yalnızca anahtar değişiminde kullanıldığından ve veri paketleri her iki yapılandırmada aynı simetrik "
  "algoritmayla şifrelendiğinden, sürekli veri aktarımında ölçülebilir bir PQC maliyeti beklenmez ve gözlenmemiştir.", rect_top=.97)

# ---------------- S6 handshake
fig, axs = plt.subplots(3, 1, figsize=(13, 10.5)); w = .2
for i, t in enumerate(VPN):
    axs[0].bar(np.arange(9) + (i - 1.5) * w, [med(hs, n, m, t, "handshakes_per_s") for n, m in SETS], w, **barkw(t, .9))
axs[0].set_ylabel("handshake / sn"); axs[0].set_ylim(0, 80); leg_bars(axs[0], loc="upper center", fontsize=7.5, ncol=2)
for c, (k, side) in enumerate([("a_charon_ms_per_handshake", "A"), ("b_charon_ms_per_handshake", "B")]):
    ax = axs[1 + c]
    for t in ("ipsec", "ipsec+mlkem768"): ax.plot(range(9), [med(hs, n, m, t, k) for n, m in SETS], **sty(t), label=LBL[t])
    ax.set_ylim(0, 8.5); ax.set_ylabel(f"charon CPU / handshake, {side} (ms)"); ax.legend(loc="upper center", fontsize=8, ncol=2)
for k, ax in enumerate(axs): setx(ax, 8); panel(ax, k)
h_ = lambda n, t, k: med(hs, n, 1500, t, k)
finish(fig, "Sekil_S6_handshake", "S6", "Tünel el sıkışmasının hızı ve CPU maliyeti.",
  "Tünel 60 sn boyunca art arda sıfırdan kurulup kapatılmıştır (3 tur, sıra turdan tura ters; öncesinde 15 sn ısınma); değerler 3 turun "
  "medyanıdır. (a) Saniyedeki başarılı el sıkışma sayısı. (b, c) strongSwan IKE sürecinin (charon) el sıkışma başına harcadığı CPU "
  f"zamanı (utime + stime), A ve B. ML-KEM, IPsec el sıkışma hızını 4 çekirdekte {f0(h_(4,'ipsec','handshakes_per_s'))}'ten "
  f"{f0(h_(4,'ipsec+mlkem768','handshakes_per_s'))}/sn'ye (2 çekirdekte {f0(h_(2,'ipsec','handshakes_per_s'))}→{f0(h_(2,'ipsec+mlkem768','handshakes_per_s'))}, 1 çekirdekte {f0(h_(1,'ipsec','handshakes_per_s'))}→{f0(h_(1,'ipsec+mlkem768','handshakes_per_s'))}/sn) düşürmekte, charon CPU'sunu A'da {f1(h_(4,'ipsec','a_charon_ms_per_handshake'))}→"
  f"{f1(h_(4,'ipsec+mlkem768','a_charon_ms_per_handshake'))} ms, B'de {f1(h_(4,'ipsec','b_charon_ms_per_handshake'))}→"
  f"{f1(h_(4,'ipsec+mlkem768','b_charon_ms_per_handshake'))} ms'ye çıkarmaktadır; MTU'nun etkisi yoktur. WireGuard için ~40/sn, "
  "çekirdeğin el sıkışma hız sınırına takılmamak için ölçüm düzeneğinde uygulanan 25 ms aralığın üst sınırıdır. WG+ML-KEM'de PSK, "
  "her el sıkışmada openssl ve socat süreçleriyle dışarıdan aktarıldığından bu yapılandırmanın değeri protokolü değil uygulamamızı yansıtır.", rect_top=.98)

# ---------------- S7 kurulum
fig, axs = plt.subplots(2, 1, figsize=(13, 7.8)); w = .2
for c, cond in enumerate(["normal", "kayipli"]):
    ax = axs[c]
    for i, t in enumerate(VPN):
        for j, (n, m) in enumerate(SETS):
            s = ot[(ot.test == t) & (ot.cpus == n) & (ot.mtu == m) & (ot.condition == cond)].setup_ms
            md, lo, hi = s.median(), s.quantile(.25), s.quantile(.75); x = j + (i - 1.5) * w
            ax.bar(x, md, w, **barkw(t)); ax.errorbar(x, md, yerr=[[md - lo], [hi - md]], fmt="none", ecolor=TXT, lw=.7, capsize=1.5)
    setx(ax); ax.set_ylabel("tünel kurulum süresi (ms)"); ax.set_ylim(0, ax.get_ylim()[1] * 1.18); panel(ax, c)
    ax.set_title("normal ağ" if cond == "normal" else "kayıplı ağ (A çıkışında 20 ms gecikme, %1 kayıp)", loc="left", fontsize=10, color=TXT)
leg_bars(axs[0], loc="upper center", fontsize=7.5, ncol=4)
su = lambda t, c, n=4: ot[(ot.cpus == n) & (ot.test == t) & (ot.condition == c)].setup_ms.median()
finish(fig, "Sekil_S7_kurulum_suresi", "S7", "Tünel kurulum süresi.",
  "Kurulum süresi, tünelin sıfırdan başlatılmasından tünel içinden ilk ping cevabının alınmasına kadar geçen süredir. (a) Normal ağ "
  "(1, 10 ve 100 MB oturumlarından n = 60), (b) A'nın çıkışına tc-netem ile 20 ms gecikme ve %1 paket kaybı eklenmiş ağ (1 ve 10 MB, "
  "n = 40). Çubuk medyan, hata çubuğu IQR'dir; taralı çubuklar ML-KEM-768'li yapılandırmadır. ML-KEM, IPsec kurulumunu 4 çekirdekte "
  f"normal ağda {f1(su('ipsec','normal'))}→{f1(su('ipsec+mlkem768','normal'))} ms, kayıplı ağda {f0(su('ipsec','kayipli'))}→"
  f"{f0(su('ipsec+mlkem768','kayipli'))} ms'ye uzatır (2 çekirdekte {f1(su('ipsec','normal',2))}→{f1(su('ipsec+mlkem768','normal',2))} ve {f0(su('ipsec','kayipli',2))}→{f0(su('ipsec+mlkem768','kayipli',2))} ms; 1 çekirdekte {f1(su('ipsec','normal',1))}→{f1(su('ipsec+mlkem768','normal',1))} ve {f0(su('ipsec','kayipli',1))}→{f0(su('ipsec+mlkem768','kayipli',1))} ms); "
  f"ek süre IKEv2'ye eklenen IKE_INTERMEDIATE mesaj turundan kaynaklanır ve "
  f"gecikmeyle büyür. WireGuard'daki {f0(su('wireguard','normal'))}→{f0(su('wireguard+mlkem768','normal'))} ms artışın çoğu, PSK'yı "
  "dış süreçlerle aktaran uygulamamızın maliyetidir.", rect_top=.97)

# ---------------- S8 oturum
fig, axs = plt.subplots(1, 3, figsize=(15, 4.3), sharey=True)
eff = {}
for j, n in enumerate(CPUS):
    ax = axs[j]
    for p, (a, b, colr) in enumerate([("wireguard", "wireguard+mlkem768", WG), ("ipsec", "ipsec+mlkem768", IP)]):
        for mi, m in enumerate(MTUS):
            for k, s in enumerate(["1M", "10M", "100M"]):
                d = ot[(ot.cpus == n) & (ot.mtu == m) & (ot["size"] == s) & (ot.condition == "normal")]
                md, lo, hi = diff_ci(d[d.test == a].effective_mbps, d[d.test == b].effective_mbps); eff.setdefault((b, s), []).append(md)
                x = k + (p - .5) * .44 + (mi - 1) * .13
                ax.bar(x, md, .12, color=colr, alpha=[.45, .7, 1][mi], lw=0)
                ax.errorbar(x, md, yerr=[[md - lo], [hi - md]], fmt="none", ecolor=TXT, lw=.5, capsize=1)
    ax.axhline(0, color="#52514e", lw=.8); ax.set_xticks(range(3)); ax.set_xticklabels(["1 MB", "10 MB", "100 MB"])
    ax.set_title(f"A {n} çekirdek", loc="left", fontsize=10, color=TXT); panel(ax, j)
axs[0].set_ylabel("ML-KEM etkisi: etkin hız değişimi (%)")
axs[0].legend([Patch(color=WG), Patch(color=IP)] + [Patch(color="#52514e", alpha=a) for a in (.45, .7, 1)],
              ["WireGuard", "IPsec", "MTU 400", "MTU 800", "MTU 1500"], loc="lower right", fontsize=8, ncol=2)
def rg(b, s):
    lo, hi = sorted(int(round(x)) + 0 for x in eff[(b, s)])[0], sorted(int(round(x)) + 0 for x in eff[(b, s)])[-1]
    fm = lambda v: ("−" if v < 0 else "") + str(abs(v))
    return f"{fm(lo)} ile {fm(hi)}" if lo != hi else fm(lo)
finish(fig, "Sekil_S8_oturum_boyutu", "S8", "Oturum boyutuna göre ML-KEM-768'in etkin aktarım hızına etkisi.",
  "Her oturumda tünel sıfırdan kurulmuş, belirtilen miktarda veri 20 paralel TCP bağlantısıyla B'ye aktarılmış ve tünel kapatılmıştır "
  "(normal ağ, her çubuk için n = 20). Etkin hız = veri / (kurulum + aktarım süresi). Çubuk, ML-KEM'li yapılandırmanın klasik "
  "yapılandırmaya göre medyan etkin hız değişimidir; renk tonu MTU'yu, hata çubukları %95 bootstrap güven aralığını gösterir. "
  "(a) A'da 4, (b) 2, (c) 1 çekirdek. Kurulumun sabit ek maliyeti kısa oturumlarda baskındır ve oturum büyüdükçe söner: IPsec'te "
  f"değişim 1 MB'de %{rg('ipsec+mlkem768','1M')}, 10 MB'de %{rg('ipsec+mlkem768','10M')}, 100 MB'de %{rg('ipsec+mlkem768','100M')} "
  f"arasındadır; WireGuard'da (dış PSK uygulaması) sırasıyla %{rg('wireguard+mlkem768','1M')}, %{rg('wireguard+mlkem768','10M')} ve "
  f"%{rg('wireguard+mlkem768','100M')} arasındadır.", rect_top=.97)

with open(f"{OUT}/SI_aciklamalar.md", "w") as fh:
    for no, t, b in CAPS:
        fh.write(f"**{'Tablo S1' if no == 'Tablo S1' else 'Şekil ' + no}. {t}** {b}\n\n".replace("Şekil Tablo S1", "Tablo S1"))
print("md yazıldı")

import json
json.dump([dict(no=n, title=t, body=b) for n, t, b in CAPS], open(f"{OUT}/captions.json", "w"), ensure_ascii=False, indent=1)
