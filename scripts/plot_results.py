import json
import math
from pathlib import Path

import keysight.ads.dataset as ds
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

# Configure matplotlib for crisp Chinese + math typography
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 300

ROOT = Path(__file__).resolve().parent.parent
SIM_DIR = ROOT / "ads_sim"
FIG_DIR = ROOT / "figures"
RES_DIR = ROOT / "results"
THEORY_PATH = RES_DIR / "theory_summary.json"

F0 = 2.4e9
Z0 = 50.0


def load_ds(name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    with ds.open(str(SIM_DIR / f"{name}.ds")) as d:
        df = d.varblocks["SP1.SP"].to_dataframe().reset_index()
        freqs = df["freq"].to_numpy(dtype=float)
        s11 = df["S[1,1]"].to_numpy(dtype=complex)
        z11 = df["Z[1,1]"].to_numpy(dtype=complex)
    return freqs, s11, z11


def s11_db(s11: np.ndarray) -> np.ndarray:
    return 20.0 * np.log10(np.maximum(np.abs(s11), 1e-12))


def find_bw(freqs: np.ndarray, db_vals: np.ndarray, thresh: float = -10.0) -> dict:
    idx_min = int(np.argmin(db_vals))
    if db_vals[idx_min] >= thresh:
        return {"f_low_GHz": None, "f_high_GHz": None, "bw_MHz": 0.0, "rel_bw_pct": 0.0}

    f_low = freqs[0]
    hit_low = False
    for i in range(idx_min, 0, -1):
        if db_vals[i] < thresh and db_vals[i - 1] >= thresh:
            t = (thresh - db_vals[i - 1]) / (db_vals[i] - db_vals[i - 1])
            f_low = freqs[i - 1] + t * (freqs[i] - freqs[i - 1])
            hit_low = True
            break

    f_high = freqs[-1]
    hit_high = False
    for i in range(idx_min, len(freqs) - 1):
        if db_vals[i] < thresh and db_vals[i + 1] >= thresh:
            t = (thresh - db_vals[i]) / (db_vals[i + 1] - db_vals[i])
            f_high = freqs[i] + t * (freqs[i + 1] - freqs[i])
            hit_high = True
            break

    bw = f_high - f_low
    return {
        "f_low_GHz": float(f_low / 1e9),
        "f_high_GHz": float(f_high / 1e9),
        "hit_low": hit_low,
        "hit_high": hit_high,
        "bw_MHz": float(bw / 1e6),
        "rel_bw_pct": float(bw / F0 * 100.0),
    }


def extract_metrics(name: str, freqs: np.ndarray, s11: np.ndarray, z11: np.ndarray) -> dict:
    db = s11_db(s11)
    idx24 = int(np.argmin(np.abs(freqs - F0)))
    idx_min = int(np.argmin(db))
    mag24 = float(abs(s11[idx24]))
    vswr24 = float((1.0 + mag24) / max(1.0 - mag24, 1e-12))
    bw10 = find_bw(freqs, db, -10.0)
    return {
        "name": name,
        "s11_24_dB": float(db[idx24]),
        "gamma_24_mag": mag24,
        "gamma_24_deg": float(np.degrees(np.angle(s11[idx24]))),
        "zin_24_real": float(z11[idx24].real),
        "zin_24_imag": float(z11[idx24].imag),
        "vswr_24": vswr24,
        "f_res_GHz": float(freqs[idx_min] / 1e9),
        "s11_min_dB": float(db[idx_min]),
        **bw10,
    }


def draw_smith_grid(ax, show_admittance_g1: bool = True):
    """Draw a clean RF Smith chart grid (impedance circles + optional g=1 circle)."""
    theta = np.linspace(0, 2 * np.pi, 500)
    # Outer unit circle r=0
    ax.plot(np.cos(theta), np.sin(theta), color="#222222", lw=1.2)
    ax.axhline(0, color="#666666", lw=0.8)

    # Constant resistance circles: r / (r+1), radius 1/(r+1)
    for r in [0.2, 0.5, 1.0, 2.0, 5.0]:
        cx = r / (1.0 + r)
        rad = 1.0 / (1.0 + r)
        lw = 1.0 if r == 1.0 else 0.5
        col = "#4a7ebb" if r == 1.0 else "#cccccc"
        ls = "--" if r == 1.0 else "-"
        ax.plot(cx + rad * np.cos(theta), rad * np.sin(theta), color=col, lw=lw, ls=ls)

    # Constant reactance arcs clipped inside unit circle
    for x in [0.2, 0.5, 1.0, 2.0, -0.2, -0.5, -1.0, -2.0]:
        cy = 1.0 / x
        rad = abs(1.0 / x)
        ang = np.linspace(0, 2 * np.pi, 1000)
        gx = 1.0 + rad * np.cos(ang)
        gy = cy + rad * np.sin(ang)
        mask = (gx ** 2 + gy ** 2) <= 1.0005
        gx_m = np.where(mask, gx, np.nan)
        gy_m = np.where(mask, gy, np.nan)
        ax.plot(gx_m, gy_m, color="#d8d8d8", lw=0.45)

    # g = 1 normalized conductance circle (in Gamma_Z plane: centered at (-0.5, 0), radius 0.5)
    if show_admittance_g1:
        ax.plot(-0.5 + 0.5 * np.cos(theta), 0.5 * np.sin(theta), color="#e07b39", lw=1.1, ls="-.", label=r"$g=1$ 圆")

    # Label r values along real axis
    for r in [0.5, 1.0, 2.0]:
        gx = (r - 1.0) / (r + 1.0)
        ax.text(gx + 0.02, -0.06, f"{r:g}", fontsize=7.5, color="#555555")

    ax.set_aspect("equal")
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-1.12, 1.12)
    ax.axis("off")


# ---- Schematic Drawing Helpers ----
def draw_resistor(ax, x0, y0, x1, y1, label="", label_offset=(0, 0.2)):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    lead = (L - 0.8) / 2.0
    pts = [(x0, y0), (x0 + ux * lead, y0 + uy * lead)]
    n_zig = 6
    step = 0.8 / n_zig
    for i in range(n_zig):
        s = lead + (i + 0.5) * step
        amp = 0.14 if i % 2 == 0 else -0.14
        pts.append((x0 + ux * s + nx * amp, y0 + uy * s + ny * amp))
    pts.append((x0 + ux * (L - lead), y0 + uy * (L - lead)))
    pts.append((x1, y1))
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color="#1a1a1a", lw=1.6)
    ax.text((x0 + x1) / 2 + label_offset[0], (y0 + y1) / 2 + label_offset[1], label,
            ha="center", va="center", fontsize=8.5, color="#111111")


def draw_capacitor(ax, x0, y0, x1, y1, label="", label_offset=(0, 0.25)):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    gap = 0.14
    mid = L / 2.0
    ax.plot([x0, x0 + ux * (mid - gap / 2)], [y0, y0 + uy * (mid - gap / 2)], color="#1a1a1a", lw=1.6)
    ax.plot([x0 + ux * (mid + gap / 2), x1], [y0 + uy * (mid + gap / 2), y1], color="#1a1a1a", lw=1.6)
    p1x, p1y = x0 + ux * (mid - gap / 2), y0 + uy * (mid - gap / 2)
    p2x, p2y = x0 + ux * (mid + gap / 2), y0 + uy * (mid + gap / 2)
    w = 0.22
    ax.plot([p1x - nx * w, p1x + nx * w], [p1y - ny * w, p1y + ny * w], color="#1a1a1a", lw=2.0)
    ax.plot([p2x - nx * w, p2x + nx * w], [p2y - ny * w, p2y + ny * w], color="#1a1a1a", lw=2.0)
    ax.text((x0 + x1) / 2 + label_offset[0], (y0 + y1) / 2 + label_offset[1], label,
            ha="center", va="center", fontsize=8.5, color="#111111")


def draw_inductor(ax, x0, y0, x1, y1, label="", label_offset=(0, 0.28)):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    body = 0.9
    lead = (L - body) / 2.0
    ax.plot([x0, x0 + ux * lead], [y0, y0 + uy * lead], color="#1a1a1a", lw=1.6)
    ax.plot([x0 + ux * (L - lead), x1], [y0 + uy * (L - lead), y1], color="#1a1a1a", lw=1.6)
    n_arc = 4
    r_arc = body / (2 * n_arc)
    for i in range(n_arc):
        cx = x0 + ux * (lead + (2 * i + 1) * r_arc)
        cy = y0 + uy * (lead + (2 * i + 1) * r_arc)
        t = np.linspace(0, np.pi, 40)
        ax.plot(cx + ux * r_arc * np.cos(t) + nx * r_arc * np.sin(t),
                cy + uy * r_arc * np.cos(t) + ny * r_arc * np.sin(t), color="#1a1a1a", lw=1.6)
    ax.text((x0 + x1) / 2 + label_offset[0], (y0 + y1) / 2 + label_offset[1], label,
            ha="center", va="center", fontsize=8.5, color="#111111")


def draw_ground(ax, x, y):
    ax.plot([x, x], [y, y - 0.18], color="#1a1a1a", lw=1.5)
    for i, w in enumerate([0.26, 0.17, 0.08]):
        yy = y - 0.18 - i * 0.08
        ax.plot([x - w, x + w], [yy, yy], color="#1a1a1a", lw=1.5)


def draw_port(ax, x, y, label="Term1\n50 Ω"):
    circ = patches.Circle((x, y), 0.18, facecolor="#e8f1fa", edgecolor="#1f5a99", lw=1.6, zorder=4)
    ax.add_patch(circ)
    ax.text(x, y, "P1", ha="center", va="center", fontsize=8, fontweight="bold", color="#1f5a99", zorder=5)
    ax.text(x, y - 0.42, label, ha="center", va="top", fontsize=8, color="#1f5a99")


def draw_fig1_circuits(theory: dict):
    l_sol = theory["task1_l_network_solutions"][0]
    stub_sol2 = theory["task2_single_stub_solutions"][1]

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))
    titles = [
        "(a) 原始负载电路 (未匹配)",
        "(b) 任务一：L 型集总参数匹配网络",
        "(c) 任务二：理想传输线单支节匹配网络",
    ]

    # (a) Original Load
    ax = axes[0]
    ax.set_xlim(-0.5, 5.5)
    ax.set_ylim(-1.6, 2.2)
    ax.axis("off")
    ax.set_title(titles[0], fontsize=10.5, fontweight="bold", pad=8)
    draw_port(ax, 0.6, 0.8)
    ax.plot([0.78, 1.4], [0.8, 0.8], color="#1a1a1a", lw=1.6)
    draw_resistor(ax, 1.4, 0.8, 3.0, 0.8, "$R_L = 30\\,\\Omega$", (0, 0.34))
    ax.plot([3.0, 3.6], [0.8, 0.8], color="#1a1a1a", lw=1.6)
    draw_capacitor(ax, 3.6, 0.8, 3.6, -0.6, "$C_L = 1.658\\text{ pF}$", (1.12, 0.0))
    draw_ground(ax, 3.6, -0.6)
    ax.add_patch(patches.FancyBboxPatch((1.25, -1.15), 3.7, 2.55, boxstyle="round,pad=0.1",
                                        facecolor="none", edgecolor="#888888", ls="--", lw=1.0))
    ax.text(3.1, 1.55, "负载 $Z_L \\approx 30 - j40\\,\\Omega$ (@2.4 GHz)", ha="center", fontsize=8.5, color="#555555")

    # (b) Task 1: L-match (Shunt Cm + Series Lm)
    ax = axes[1]
    ax.set_xlim(-0.4, 6.6)
    ax.set_ylim(-1.6, 2.2)
    ax.axis("off")
    ax.set_title(titles[1], fontsize=10.5, fontweight="bold", pad=8)
    draw_port(ax, 0.4, 0.8)
    ax.plot([0.58, 2.6], [0.8, 0.8], color="#1a1a1a", lw=1.6)
    ax.scatter([1.6], [0.8], color="#1a1a1a", s=22, zorder=5)
    draw_capacitor(ax, 1.6, 0.8, 1.6, -0.6, f"$C_m = {l_sol['C_pF']:.3f}\\text{{ pF}}$", (1.08, 0.05))
    draw_ground(ax, 1.6, -0.6)
    draw_inductor(ax, 2.6, 0.8, 4.1, 0.8, f"$L_m = {l_sol['L_nH']:.3f}\\text{{ nH}}$", (0, 0.38))
    draw_resistor(ax, 4.1, 0.8, 5.5, 0.8, "$R_L = 30\\,\\Omega$", (0, 0.34))
    ax.plot([5.5, 5.7], [0.8, 0.8], color="#1a1a1a", lw=1.6)
    draw_capacitor(ax, 5.7, 0.8, 5.7, -0.6, "$C_L$\n$1.658\\text{ pF}$", (0.76, 0.0))
    draw_ground(ax, 5.7, -0.6)
    ax.add_patch(patches.FancyBboxPatch((1.15, -1.15), 2.95, 2.55, boxstyle="round,pad=0.1",
                                        facecolor="none", edgecolor="#1f77b4", ls="--", lw=1.1))
    ax.text(2.6, 1.6, "L 型匹配网络", ha="center", fontsize=8.5, color="#1f77b4", fontweight="bold")

    # (c) Task 2: Single-stub ideal TL match
    ax = axes[2]
    ax.set_xlim(-0.4, 6.8)
    ax.set_ylim(-1.6, 2.2)
    ax.axis("off")
    ax.set_title(titles[2], fontsize=10.5, fontweight="bold", pad=8)
    draw_port(ax, 0.4, 0.8)
    ax.plot([0.58, 2.0], [0.8, 0.8], color="#1a1a1a", lw=1.6)
    ax.scatter([1.4], [0.8], color="#1a1a1a", s=22, zorder=5)
    # Shunt open stub downwards
    ax.plot([1.4, 1.4], [0.8, 0.45], color="#1a1a1a", lw=1.6)
    ax.add_patch(patches.Rectangle((1.18, -0.65), 0.44, 1.1, facecolor="#fff2e6", edgecolor="#d95f02", lw=1.5))
    ax.text(1.4, -0.1, "开路\n支节", ha="center", va="center", fontsize=7.5, color="#a63603")
    ax.text(2.38, -0.1, f"$Z_0=50\\,\\Omega$\n$l={stub_sol2['l_deg']:.2f}^\\circ$\n(@2.4 GHz)",
            ha="center", va="center", fontsize=8, color="#a63603")
    ax.text(1.4, -0.9, "开路端 (OC)", ha="center", va="top", fontsize=7.5, color="#666666")
    # Main transmission line
    ax.add_patch(patches.Rectangle((2.0, 0.58), 1.85, 0.44, facecolor="#e8f5e9", edgecolor="#2ca02c", lw=1.5))
    ax.text(2.92, 0.8, f"$Z_0=50\\,\\Omega$", ha="center", va="center", fontsize=8, color="#1b5e20")
    ax.text(2.92, 1.25, f"主传输线 $d={stub_sol2['d_deg']:.2f}^\\circ$", ha="center", va="bottom", fontsize=8.5, color="#1b5e20")
    ax.plot([3.85, 4.3], [0.8, 0.8], color="#1a1a1a", lw=1.6)
    draw_resistor(ax, 4.3, 0.8, 5.7, 0.8, "$R_L = 30\\,\\Omega$", (0, 0.34))
    ax.plot([5.7, 5.9], [0.8, 0.8], color="#1a1a1a", lw=1.6)
    draw_capacitor(ax, 5.9, 0.8, 5.9, -0.6, "$C_L$\n$1.658\\text{ pF}$", (0.76, 0.0))
    draw_ground(ax, 5.9, -0.6)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig1_circuits.png", bbox_inches="tight")
    plt.close(fig)


def plot_s11_panel(ax, freqs_ghz, curves, bw_info=None, title="", y_min=-45):
    for label, db, color, ls, lw in curves:
        ax.plot(freqs_ghz, db, label=label, color=color, linestyle=ls, linewidth=lw)

    ax.axhline(-10.0, color="#d62728", ls="--", lw=1.0, alpha=0.8, label="-10 dB 带宽判据")
    ax.axhline(-20.0, color="#2ca02c", ls=":", lw=1.1, alpha=0.85, label="-20 dB 中心指标")
    ax.axvline(2.4, color="#666666", ls="-.", lw=0.8, alpha=0.7)

    if bw_info and bw_info.get("f_low_GHz") is not None:
        fl, fh = bw_info["f_low_GHz"], bw_info["f_high_GHz"]
        ax.axvspan(fl, fh, color="#1f77b4", alpha=0.10)
        ax.plot([fl, fh], [-10.0, -10.0], "o", color="#d62728", markersize=5, zorder=5)
        ax.annotate(f"$f_L={fl:.3f}$ GHz", xy=(fl, -10), xytext=(fl - 0.62, -14.8),
                    fontsize=8.2, color="#b22222", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8),
                    arrowprops=dict(arrowstyle="->", color="#b22222", lw=0.8))
        ax.annotate(f"$f_H={fh:.3f}$ GHz", xy=(fh, -10), xytext=(fh + 0.12, -14.8),
                    fontsize=8.2, color="#b22222", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8),
                    arrowprops=dict(arrowstyle="->", color="#b22222", lw=0.8))
        ax.text(2.43, y_min + 3.0, f"-10 dB 带宽: {bw_info['bw_MHz']:.1f} MHz\n(相对带宽: {bw_info['rel_bw_pct']:.2f}%)",
                fontsize=8.5, color="#1f4e79", bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#1f77b4", alpha=0.9))

    ax.set_xlim(1.0, 4.0)
    ax.set_ylim(y_min, 1.5)
    ax.set_xlabel("频率 (GHz)", fontsize=10)
    ax.set_ylabel("$|S_{11}|$ (dB)", fontsize=10)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.grid(True, which="both", linestyle=":", alpha=0.5)
    ax.legend(loc="lower left" if y_min <= -40 else "best", fontsize=8.3, framealpha=0.92)


def draw_fig2_task1(freqs_ghz, s11_orig, s11_l, m_l, theory):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.2), gridspec_kw={"width_ratios": [1.25, 1.0]})

    plot_s11_panel(
        ax1,
        freqs_ghz,
        [
            ("原始负载 (未匹配)", s11_db(s11_orig), "#7f7f7f", "--", 1.5),
            ("L 型集总参数匹配网络", np.maximum(s11_db(s11_l), -50.0), "#1f77b4", "-", 2.0),
        ],
        bw_info=m_l,
        title="(a) 任务一：L 型匹配前后 $S_{11}$ 频率响应 (ADS 仿真)",
        y_min=-45,
    )

    # Smith chart trajectory
    draw_smith_grid(ax2, show_admittance_g1=True)
    ax2.plot(s11_orig.real, s11_orig.imag, color="#7f7f7f", ls="--", lw=1.4, label="原始负载轨迹 (1~4 GHz)")
    ax2.plot(s11_l.real, s11_l.imag, color="#1f77b4", ls="-", lw=1.8, label="匹配后 $S_{11}$ 轨迹 (1~4 GHz)")

    # Key points at 2.4 GHz
    z0_norm = (30.0 - 1j * 39.99671871) / 50.0
    l_sol = theory["task1_l_network_solutions"][0]
    z_mid = z0_norm + 1j * (l_sol["Xs_Ohm"] / 50.0)
    g_load = (z0_norm - 1) / (z0_norm + 1)
    g_mid = (z_mid - 1) / (z_mid + 1)

    # Arc 1: constant r=0.6 from z_load to z_mid
    xs_arc = np.linspace(z0_norm.imag, z_mid.imag, 80)
    z_arc1 = z0_norm.real + 1j * xs_arc
    g_arc1 = (z_arc1 - 1) / (z_arc1 + 1)
    ax2.plot(g_arc1.real, g_arc1.imag, color="#d62728", lw=2.3, label="路径① 串联电感 $L_m$")

    # Arc 2: constant g=1 from y_mid to y=1
    y_mid = 1.0 / z_mid
    bs_arc = np.linspace(y_mid.imag, 0.0, 80)
    y_arc2 = 1.0 + 1j * bs_arc
    z_arc2 = 1.0 / y_arc2
    g_arc2 = (z_arc2 - 1) / (z_arc2 + 1)
    ax2.plot(g_arc2.real, g_arc2.imag, color="#2ca02c", lw=2.3, label="路径② 并联电容 $C_m$")

    ax2.scatter([g_load.real, g_mid.real, 0.0], [g_load.imag, g_mid.imag, 0.0],
                color=["#d62728", "#ff7f0e", "#2ca02c"], s=48, zorder=6)
    ax2.text(g_load.real - 0.05, g_load.imag - 0.12, "$z_L=0.6-j0.8$", fontsize=8.5, color="#b22222", ha="center")
    ax2.text(g_mid.real + 0.05, g_mid.imag + 0.08, "$z_1=0.6+j0.49$", fontsize=8.5, color="#d95f02", ha="left")
    ax2.text(0.05, 0.06, "$z_{\\mathrm{in}}=1.0$", fontsize=8.5, color="#1b5e20", fontweight="bold")

    ax2.set_title("(b) 任务一：L 型匹配 Smith 圆图阻抗变换路径", fontsize=11, fontweight="bold")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2, fontsize=7.8, framealpha=0.95)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig2_task1_s11_smith.png", bbox_inches="tight")
    plt.close(fig)


def draw_fig3_task1_tuning(freqs_ghz, datasets, theory):
    l_sol = theory["task1_l_network_solutions"][0]
    l0, c0 = l_sol["L_nH"], l_sol["C_pF"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.8))
    colors = ["#8c564b", "#ff7f0e", "#1f77b4", "#2ca02c", "#9467bd"]

    tags = [("m20", "-20%", 0.8), ("m10", "-10%", 0.9), ("nom", "标称值", 1.0), ("p10", "+10%", 1.1), ("p20", "+20%", 1.2)]
    for (tag, desc, fac), col in zip(tags, colors):
        name = "task1_l_match" if tag == "nom" else f"task1_L_{tag}"
        lw = 2.2 if tag == "nom" else 1.4
        ls = "-" if tag == "nom" else "--"
        ax1.plot(freqs_ghz, np.maximum(s11_db(datasets[name][1]), -45.0),
                 label=f"$L_m={l0*fac:.3f}$ nH ({desc})", color=col, lw=lw, ls=ls)

    ax1.axhline(-10.0, color="#d62728", ls=":", lw=1.0)
    ax1.axvline(2.4, color="#666666", ls="-.", lw=0.8)
    ax1.set_xlim(1.0, 4.0)
    ax1.set_ylim(-45, 1.5)
    ax1.set_xlabel("频率 (GHz)", fontsize=10)
    ax1.set_ylabel("$|S_{11}|$ (dB)", fontsize=10)
    ax1.set_title("(a) 串联电感 $L_m$ 参数调谐对匹配特性的影响", fontsize=10.5, fontweight="bold")
    ax1.grid(True, ls=":", alpha=0.5)
    ax1.legend(loc="lower left", fontsize=8.2)

    for (tag, desc, fac), col in zip(tags, colors):
        name = "task1_l_match" if tag == "nom" else f"task1_C_{tag}"
        lw = 2.2 if tag == "nom" else 1.4
        ls = "-" if tag == "nom" else "--"
        ax2.plot(freqs_ghz, np.maximum(s11_db(datasets[name][1]), -45.0),
                 label=f"$C_m={c0*fac:.3f}$ pF ({desc})", color=col, lw=lw, ls=ls)

    ax2.axhline(-10.0, color="#d62728", ls=":", lw=1.0)
    ax2.axvline(2.4, color="#666666", ls="-.", lw=0.8)
    ax2.set_xlim(1.0, 4.0)
    ax2.set_ylim(-45, 1.5)
    ax2.set_xlabel("频率 (GHz)", fontsize=10)
    ax2.set_ylabel("$|S_{11}|$ (dB)", fontsize=10)
    ax2.set_title("(b) 并联电容 $C_m$ 参数调谐对匹配特性的影响", fontsize=10.5, fontweight="bold")
    ax2.grid(True, ls=":", alpha=0.5)
    ax2.legend(loc="lower left", fontsize=8.2)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig3_task1_tuning.png", bbox_inches="tight")
    plt.close(fig)


def draw_fig4_task2(freqs_ghz, s11_orig, s11_stub, m_stub, theory):
    stub_sol2 = theory["task2_single_stub_solutions"][1]
    d0 = stub_sol2["d_deg"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.2), gridspec_kw={"width_ratios": [1.25, 1.0]})

    plot_s11_panel(
        ax1,
        freqs_ghz,
        [
            ("原始负载 (未匹配)", s11_db(s11_orig), "#7f7f7f", "--", 1.5),
            (f"单支节匹配 ($d={d0:.2f}^\\circ, l={stub_sol2['l_deg']:.2f}^\\circ$)", np.maximum(s11_db(s11_stub), -50.0), "#d95f02", "-", 2.0),
        ],
        bw_info=m_stub,
        title="(a) 任务二：单支节匹配前后 $S_{11}$ 频率响应 (ADS 仿真)",
        y_min=-45,
    )

    # Smith chart in Admittance-friendly view (still Gamma_Z plane, or plot y points)
    # Wait: in standard Smith chart (Gamma_Z plane), Gamma_Y = -Gamma_Z.
    # Let's plot everything consistently in the Gamma_Z plane so S11 trajectory aligns with center & load!
    draw_smith_grid(ax2, show_admittance_g1=True)
    ax2.plot(s11_orig.real, s11_orig.imag, color="#7f7f7f", ls="--", lw=1.3, label="原始负载轨迹 (1~4 GHz)")
    ax2.plot(s11_stub.real, s11_stub.imag, color="#d95f02", ls="-", lw=1.8, label="单支节匹配轨迹 (1~4 GHz)")

    z0_norm = (30.0 - 1j * 39.99671871) / 50.0
    g_load = (z0_norm - 1) / (z0_norm + 1)

    # Constant |Gamma| = 0.5 rotation from g_load clockwise by 2*d0 radians
    phi0 = math.atan2(g_load.imag, g_load.real)
    phis = np.linspace(phi0, phi0 - math.radians(2.0 * d0), 100)
    r_g = abs(g_load)
    ax2.plot(r_g * np.cos(phis), r_g * np.sin(phis), color="#d62728", lw=2.3,
             label=f"路径① 主线旋转 $d={d0:.2f}^\\circ$")

    # End point on g=1 circle (in Gamma_Z plane)
    phi1 = phi0 - math.radians(2.0 * d0)
    g_d = r_g * complex(math.cos(phi1), math.sin(phi1))
    z_d = (1 + g_d) / (1 - g_d)
    y_d = 1.0 / z_d

    # Shunt open stub adds +jB along g=1 circle in Gamma_Z plane
    bs = np.linspace(y_d.imag, 0.0, 80)
    y_arc = 1.0 + 1j * bs
    z_arc = 1.0 / y_arc
    g_arc = (z_arc - 1.0) / (z_arc + 1.0)
    ax2.plot(g_arc.real, g_arc.imag, color="#2ca02c", lw=2.3,
             label=f"路径② 开路支节 $l={stub_sol2['l_deg']:.2f}^\\circ$")

    ax2.scatter([g_load.real, g_d.real, 0.0], [g_load.imag, g_d.imag, 0.0],
                color=["#d62728", "#ff7f0e", "#2ca02c"], s=48, zorder=6)
    ax2.text(g_load.real - 0.05, g_load.imag - 0.12, "$z_L=0.6-j0.8$", fontsize=8.3, color="#b22222", ha="center")
    ax2.text(g_d.real - 0.06, g_d.imag + 0.10, "$y_d=1-j1.155$", fontsize=8.3, color="#d95f02", ha="center")
    ax2.text(0.06, 0.06, "匹配点 $y_{\\mathrm{in}}=1$", fontsize=8.3, color="#1b5e20", fontweight="bold")

    ax2.set_title("(b) 任务二：单支节匹配 Smith 圆图轨迹 ($Z$ 平面含 $g=1$ 圆)", fontsize=11, fontweight="bold")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2, fontsize=7.6, framealpha=0.95)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig4_task2_s11_smith.png", bbox_inches="tight")
    plt.close(fig)


def draw_fig5_task2_tuning(freqs_ghz, datasets, theory):
    stub_sol2 = theory["task2_single_stub_solutions"][1]
    d0, st0 = stub_sol2["d_deg"], stub_sol2["l_deg"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.8))
    colors = ["#8c564b", "#ff7f0e", "#d95f02", "#2ca02c", "#9467bd"]

    tags = [("m10", "-10°", -10.0), ("m5", "-5°", -5.0), ("nom", "标称值", 0.0), ("p5", "+5°", 5.0), ("p10", "+10°", 10.0)]
    for (tag, desc, delta), col in zip(tags, colors):
        name = "task2_stub_match" if tag == "nom" else f"task2_d_{tag}"
        lw = 2.2 if tag == "nom" else 1.4
        ls = "-" if tag == "nom" else "--"
        ax1.plot(freqs_ghz, np.maximum(s11_db(datasets[name][1]), -45.0),
                 label=f"$d={d0+delta:.2f}^\\circ$ ({desc})", color=col, lw=lw, ls=ls)

    ax1.axhline(-10.0, color="#d62728", ls=":", lw=1.0)
    ax1.axvline(2.4, color="#666666", ls="-.", lw=0.8)
    ax1.set_xlim(1.0, 4.0)
    ax1.set_ylim(-45, 1.5)
    ax1.set_xlabel("频率 (GHz)", fontsize=10)
    ax1.set_ylabel("$|S_{11}|$ (dB)", fontsize=10)
    ax1.set_title("(a) 主传输线电长度 $d$ 变化对匹配特性的影响", fontsize=10.5, fontweight="bold")
    ax1.grid(True, ls=":", alpha=0.5)
    ax1.legend(loc="lower left", fontsize=8.2)

    for (tag, desc, delta), col in zip(tags, colors):
        name = "task2_stub_match" if tag == "nom" else f"task2_l_{tag}"
        lw = 2.2 if tag == "nom" else 1.4
        ls = "-" if tag == "nom" else "--"
        ax2.plot(freqs_ghz, np.maximum(s11_db(datasets[name][1]), -45.0),
                 label=f"$l={st0+delta:.2f}^\\circ$ ({desc})", color=col, lw=lw, ls=ls)

    ax2.axhline(-10.0, color="#d62728", ls=":", lw=1.0)
    ax2.axvline(2.4, color="#666666", ls="-.", lw=0.8)
    ax2.set_xlim(1.0, 4.0)
    ax2.set_ylim(-45, 1.5)
    ax2.set_xlabel("频率 (GHz)", fontsize=10)
    ax2.set_ylabel("$|S_{11}|$ (dB)", fontsize=10)
    ax2.set_title("(b) 并联开路支节电长度 $l$ 变化对匹配特性的影响", fontsize=10.5, fontweight="bold")
    ax2.grid(True, ls=":", alpha=0.5)
    ax2.legend(loc="lower left", fontsize=8.2)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig5_task2_tuning.png", bbox_inches="tight")
    plt.close(fig)


def draw_fig6_task3_comparison(freqs_ghz, datasets, metrics):
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    s_orig = s11_db(datasets["orig_load"][1])
    s_l = np.maximum(s11_db(datasets["task1_l_match"][1]), -55.0)
    s_stub = np.maximum(s11_db(datasets["task2_stub_match"][1]), -55.0)

    m_l = metrics["task1_l_match"]
    m_stub = metrics["task2_stub_match"]

    ax.plot(freqs_ghz, s_orig, color="#7f7f7f", ls="--", lw=1.8, label="原始负载 ($Z_L=30-j40\\,\\Omega$ @2.4 GHz)")
    ax.plot(freqs_ghz, s_l, color="#1f77b4", ls="-", lw=2.2,
            label=f"任务一：L 型集总匹配 (BW={m_l['bw_MHz']:.1f} MHz, {m_l['rel_bw_pct']:.2f}%)")
    ax.plot(freqs_ghz, s_stub, color="#d95f02", ls="-.", lw=2.2,
            label=f"任务二：单支节匹配 (BW={m_stub['bw_MHz']:.1f} MHz, {m_stub['rel_bw_pct']:.2f}%)")

    ax.axhline(-10.0, color="#d62728", ls=":", lw=1.2, label="-10 dB 带宽判据线")
    ax.axhline(-20.0, color="#2ca02c", ls=":", lw=1.2, label="-20 dB 中心指标线")
    ax.axvline(2.4, color="#444444", ls="--", lw=0.9, alpha=0.7)

    ax.axvspan(m_l["f_low_GHz"], m_l["f_high_GHz"], color="#1f77b4", alpha=0.07)
    ax.axvspan(m_stub["f_low_GHz"], m_stub["f_high_GHz"], color="#d95f02", alpha=0.09)

    ax.scatter([2.4], [metrics["orig_load"]["s11_24_dB"]], color="#555555", s=40, zorder=5)
    ax.annotate(f"2.4 GHz 原始: {metrics['orig_load']['s11_24_dB']:.2f} dB",
                xy=(2.4, metrics["orig_load"]["s11_24_dB"]), xytext=(2.55, -3.5),
                fontsize=8.5, color="#444444", arrowprops=dict(arrowstyle="->", color="#444444", lw=0.8))

    ax.set_xlim(1.0, 4.0)
    ax.set_ylim(-55, 1.5)
    ax.set_xlabel("频率 (GHz)", fontsize=10.5)
    ax.set_ylabel("$|S_{11}|$ (dB)", fontsize=10.5)
    ax.set_title("任务三：原始负载、L 型匹配与单支节匹配网络 $S_{11}$ 频率响应对比 (ADS 仿真)", fontsize=11.5, fontweight="bold")
    ax.grid(True, which="both", ls=":", alpha=0.5)
    ax.legend(loc="lower left", fontsize=8.8, framealpha=0.93)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig6_task3_comparison.png", bbox_inches="tight")
    plt.close(fig)


def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    RES_DIR.mkdir(parents=True, exist_ok=True)
    theory = json.loads(THEORY_PATH.read_text(encoding="utf-8"))

    names = [
        "orig_load", "task1_l_match", "task2_stub_match", "task2_stub_sol1",
        "task1_L_m20", "task1_L_m10", "task1_L_p10", "task1_L_p20",
        "task1_C_m20", "task1_C_m10", "task1_C_p10", "task1_C_p20",
        "task2_d_m10", "task2_d_m5", "task2_d_p5", "task2_d_p10",
        "task2_l_m10", "task2_l_m5", "task2_l_p5", "task2_l_p10",
    ]
    datasets = {}
    metrics = {}
    for n in names:
        f, s, z = load_ds(n)
        datasets[n] = (f, s, z)
        metrics[n] = extract_metrics(n, f, s, z)

    # Cross-verify ADS simulation vs analytical calculation
    freqs = datasets["orig_load"][0]
    from calc_theory import z_load, gamma_from_z, eval_series_then_shunt, eval_stub_match
    g_orig_ana = gamma_from_z(z_load(freqs))
    l_sol = theory["task1_l_network_solutions"][0]
    lm, cm = l_sol["L_nH"] * 1e-9, l_sol["C_pF"] * 1e-12
    _, g_l_ana, _ = eval_series_then_shunt(freqs, lambda ff: 2 * math.pi * ff * lm, lambda ff: 2 * math.pi * ff * cm)
    s2 = theory["task2_single_stub_solutions"][1]
    _, g_stub_ana, _ = eval_stub_match(freqs, s2["d_deg"], s2["l_deg"])

    diff_orig = float(np.max(np.abs(datasets["orig_load"][1] - g_orig_ana)))
    diff_l = float(np.max(np.abs(datasets["task1_l_match"][1] - g_l_ana)))
    diff_stub = float(np.max(np.abs(datasets["task2_stub_match"][1] - g_stub_ana)))
    print(f"Cross-verification max |Delta S11| vs analytical:")
    print(f"  orig_load       : {diff_orig:.3e}")
    print(f"  task1_l_match   : {diff_l:.3e}")
    print(f"  task2_stub_match: {diff_stub:.3e}")

    metrics["verification_max_diff"] = {
        "orig_load": diff_orig,
        "task1_l_match": diff_l,
        "task2_stub_match": diff_stub,
    }
    (RES_DIR / "sim_metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    freqs_ghz = freqs / 1e9
    draw_fig1_circuits(theory)
    draw_fig2_task1(freqs_ghz, datasets["orig_load"][1], datasets["task1_l_match"][1], metrics["task1_l_match"], theory)
    draw_fig3_task1_tuning(freqs_ghz, datasets, theory)
    draw_fig4_task2(freqs_ghz, datasets["orig_load"][1], datasets["task2_stub_match"][1], metrics["task2_stub_match"], theory)
    draw_fig5_task2_tuning(freqs_ghz, datasets, theory)
    draw_fig6_task3_comparison(freqs_ghz, datasets, metrics)
    print("Generated all 6 figures in figures/ and metrics in results/sim_metrics.json")


if __name__ == "__main__":
    main()
