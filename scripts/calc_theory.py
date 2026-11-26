import json
import math
from pathlib import Path
import numpy as np

# Experiment parameters
F0 = 2.4e9          # 2.4 GHz
Z0 = 50.0           # 50 Ohm
RL = 30.0           # 30 Ohm
CL = 1.658e-12      # 1.658 pF
FREQS = np.linspace(1.0e9, 4.0e9, 3001)  # 1.0 ~ 4.0 GHz, 1 MHz step

OMEGA0 = 2.0 * math.pi * F0


def z_load(f: np.ndarray | float) -> np.ndarray | complex:
    omega = 2.0 * math.pi * f
    return RL - 1j / (omega * CL)


def gamma_from_z(z: np.ndarray | complex, z0: float = Z0) -> np.ndarray | complex:
    return (z - z0) / (z + z0)


def s11_db(gamma: np.ndarray | complex) -> np.ndarray | float:
    return 20.0 * np.log10(np.maximum(np.abs(gamma), 1e-15))


def find_10db_bandwidth(freqs: np.ndarray, s11_db_vals: np.ndarray) -> dict:
    """Find the -10 dB bandwidth around F0 using linear interpolation."""
    idx_f0 = int(np.argmin(np.abs(freqs - F0)))
    if s11_db_vals[idx_f0] >= -10.0:
        return {"f_low_GHz": None, "f_high_GHz": None, "bw_MHz": 0.0, "rel_bw_pct": 0.0}

    # Search downward from f0
    f_low = freqs[0]
    for i in range(idx_f0, 0, -1):
        if s11_db_vals[i] < -10.0 and s11_db_vals[i - 1] >= -10.0:
            t = (-10.0 - s11_db_vals[i - 1]) / (s11_db_vals[i] - s11_db_vals[i - 1])
            f_low = freqs[i - 1] + t * (freqs[i] - freqs[i - 1])
            break

    # Search upward from f0
    f_high = freqs[-1]
    for i in range(idx_f0, len(freqs) - 1):
        if s11_db_vals[i] < -10.0 and s11_db_vals[i + 1] >= -10.0:
            t = (-10.0 - s11_db_vals[i]) / (s11_db_vals[i + 1] - s11_db_vals[i])
            f_high = freqs[i] + t * (freqs[i + 1] - freqs[i])
            break

    bw = f_high - f_low
    return {
        "f_low_GHz": float(f_low / 1e9),
        "f_high_GHz": float(f_high / 1e9),
        "bw_MHz": float(bw / 1e6),
        "rel_bw_pct": float(bw / F0 * 100.0),
    }


def eval_series_then_shunt(freqs: np.ndarray, xs_func, bp_func):
    """Series element on load side, shunt element on source side."""
    zl = z_load(freqs)
    z1 = zl + 1j * xs_func(freqs)
    y_in = 1.0 / z1 + 1j * bp_func(freqs)
    z_in = 1.0 / y_in
    g = gamma_from_z(z_in)
    return z_in, g, s11_db(g)


def eval_shunt_then_series(freqs: np.ndarray, bp_func, xs_func):
    """Shunt element on load side, series element on source side."""
    zl = z_load(freqs)
    y1 = 1.0 / zl + 1j * bp_func(freqs)
    z_in = 1.0 / y1 + 1j * xs_func(freqs)
    g = gamma_from_z(z_in)
    return z_in, g, s11_db(g)


def eval_stub_match(freqs: np.ndarray, d_deg: float, l_deg: float):
    """Main TL (Z0, electrical length d_deg at F0) + shunt open stub (Z0, l_deg at F0)."""
    zl = z_load(freqs)
    theta_d = np.deg2rad(d_deg) * (freqs / F0)
    theta_l = np.deg2rad(l_deg) * (freqs / F0)
    # Input impedance after main TL of length d
    z_d = Z0 * (zl + 1j * Z0 * np.tan(theta_d)) / (Z0 + 1j * zl * np.tan(theta_d))
    y_d = 1.0 / z_d
    # Shunt open stub admittance: Y_stub = j * Y0 * tan(theta_l)
    y_stub = 1j * (1.0 / Z0) * np.tan(theta_l)
    y_in = y_d + y_stub
    z_in = 1.0 / y_in
    g = gamma_from_z(z_in)
    return z_in, g, s11_db(g)


def main():
    zl0 = z_load(F0)
    z_norm = zl0 / Z0
    y_norm = 1.0 / z_norm
    gamma0 = gamma_from_z(zl0)
    s11_orig_0 = float(s11_db(gamma0))
    vswr0 = float((1.0 + abs(gamma0)) / (1.0 - abs(gamma0)))

    # Task 1: All 4 L-network analytical solutions
    x_l = zl0.imag  # negative (~ -39.997 Ohm)
    x_prime_mag = math.sqrt(RL * (Z0 - RL))  # sqrt(600)

    l_solutions = []

    # 1A: Series L + Shunt C (X' = +sqrt(600))
    xs_1a = x_prime_mag - x_l
    bp_1a = x_prime_mag / (RL * Z0)
    lm_1a = xs_1a / OMEGA0
    cm_1a = bp_1a / OMEGA0
    _, _, s11_1a = eval_series_then_shunt(FREQS, lambda f: 2 * math.pi * f * lm_1a, lambda f: 2 * math.pi * f * cm_1a)
    l_solutions.append({
        "id": "1A_seriesL_shuntC",
        "topology": "串联电感(负载侧) + 并联电容(源侧) [低通型]",
        "L_nH": lm_1a * 1e9,
        "C_pF": cm_1a * 1e12,
        "Xs_Ohm": xs_1a,
        "Bp_S": bp_1a,
        "s11_24_dB": float(s11_1a[np.argmin(np.abs(FREQS - F0))]),
        **find_10db_bandwidth(FREQS, s11_1a),
    })

    # 1B: Series L1 + Shunt L2 (X' = -sqrt(600))
    xs_1b = -x_prime_mag - x_l
    bp_1b = -x_prime_mag / (RL * Z0)
    l1_1b = xs_1b / OMEGA0
    l2_1b = -1.0 / (OMEGA0 * bp_1b)
    _, _, s11_1b = eval_series_then_shunt(FREQS, lambda f: 2 * math.pi * f * l1_1b, lambda f: -1.0 / (2 * math.pi * f * l2_1b))
    l_solutions.append({
        "id": "1B_seriesL_shuntL",
        "topology": "串联电感(负载侧) + 并联电感(源侧)",
        "L_series_nH": l1_1b * 1e9,
        "L_shunt_nH": l2_1b * 1e9,
        "Xs_Ohm": xs_1b,
        "Bp_S": bp_1b,
        "s11_24_dB": float(s11_1b[np.argmin(np.abs(FREQS - F0))]),
        **find_10db_bandwidth(FREQS, s11_1b),
    })

    # Shunt-first solutions
    yl0 = 1.0 / zl0
    gl = yl0.real
    bl = yl0.imag
    y0 = 1.0 / Z0
    b_prime_mag = math.sqrt(gl * (y0 - gl))

    # 2A: Shunt L + Series L (B' = +b_prime_mag)
    bp_2a = b_prime_mag - bl
    z1_2a = 1.0 / (gl + 1j * b_prime_mag)
    xs_2a = -z1_2a.imag
    lp_2a = -1.0 / (OMEGA0 * bp_2a)
    ls_2a = xs_2a / OMEGA0
    _, _, s11_2a = eval_shunt_then_series(FREQS, lambda f: -1.0 / (2 * math.pi * f * lp_2a), lambda f: 2 * math.pi * f * ls_2a)
    l_solutions.append({
        "id": "2A_shuntL_seriesL",
        "topology": "并联电感(负载侧) + 串联电感(源侧)",
        "L_shunt_nH": lp_2a * 1e9,
        "L_series_nH": ls_2a * 1e9,
        "Xs_Ohm": xs_2a,
        "Bp_S": bp_2a,
        "s11_24_dB": float(s11_2a[np.argmin(np.abs(FREQS - F0))]),
        **find_10db_bandwidth(FREQS, s11_2a),
    })

    # 2B: Shunt L + Series C (B' = -b_prime_mag)
    bp_2b = -b_prime_mag - bl
    z1_2b = 1.0 / (gl - 1j * b_prime_mag)
    xs_2b = -z1_2b.imag
    lp_2b = -1.0 / (OMEGA0 * bp_2b)
    cs_2b = -1.0 / (OMEGA0 * xs_2b)
    _, _, s11_2b = eval_shunt_then_series(FREQS, lambda f: -1.0 / (2 * math.pi * f * lp_2b), lambda f: -1.0 / (2 * math.pi * f * cs_2b))
    l_solutions.append({
        "id": "2B_shuntL_seriesC",
        "topology": "并联电感(负载侧) + 串联电容(源侧) [高通型]",
        "L_shunt_nH": lp_2b * 1e9,
        "C_series_pF": cs_2b * 1e12,
        "Xs_Ohm": xs_2b,
        "Bp_S": bp_2b,
        "s11_24_dB": float(s11_2b[np.argmin(np.abs(FREQS - F0))]),
        **find_10db_bandwidth(FREQS, s11_2b),
    })

    # Task 2: Single-stub matching analytical solutions (exact Pozar formula)
    rl_norm = z_norm.real
    xl_norm = z_norm.imag
    disc = math.sqrt(rl_norm * ((1.0 - rl_norm) ** 2 + xl_norm ** 2))
    t_vals = [
        (xl_norm + disc) / (rl_norm - 1.0),
        (xl_norm - disc) / (rl_norm - 1.0),
    ]
    stub_solutions = []
    for idx, t in enumerate(t_vals, start=1):
        d_rad = math.atan(t)
        if d_rad < 0:
            d_rad += math.pi
        d_deg = math.degrees(d_rad)
        d_lam = d_deg / 360.0

        # Admittance at distance d
        z_d_norm = (z_norm + 1j * t) / (1.0 + 1j * z_norm * t)
        y_d_norm = 1.0 / z_d_norm
        b_d = y_d_norm.imag  # g should be 1.0
        b_stub = -b_d
        l_rad = math.atan(b_stub)
        if l_rad < 0:
            l_rad += math.pi
        l_deg = math.degrees(l_rad)
        l_lam = l_deg / 360.0

        _, _, s11_stub = eval_stub_match(FREQS, d_deg, l_deg)
        stub_solutions.append({
            "id": f"Stub_Sol{idx}",
            "t": t,
            "y_d_real": float(y_d_norm.real),
            "y_d_imag": float(b_d),
            "d_deg": float(d_deg),
            "d_lambda": float(d_lam),
            "l_deg": float(l_deg),
            "l_lambda": float(l_lam),
            "total_deg": float(d_deg + l_deg),
            "s11_24_dB": float(s11_stub[np.argmin(np.abs(FREQS - F0))]),
            **find_10db_bandwidth(FREQS, s11_stub),
        })

    summary = {
        "parameters": {
            "f0_GHz": F0 / 1e9,
            "Z0_Ohm": Z0,
            "RL_Ohm": RL,
            "CL_pF": CL * 1e12,
        },
        "original_load_at_f0": {
            "ZL_real": float(zl0.real),
            "ZL_imag": float(zl0.imag),
            "z_norm_real": float(z_norm.real),
            "z_norm_imag": float(z_norm.imag),
            "y_norm_real": float(y_norm.real),
            "y_norm_imag": float(y_norm.imag),
            "Gamma_real": float(gamma0.real),
            "Gamma_imag": float(gamma0.imag),
            "Gamma_mag": float(abs(gamma0)),
            "Gamma_angle_deg": float(math.degrees(math.atan2(gamma0.imag, gamma0.real))),
            "S11_dB": s11_orig_0,
            "VSWR": vswr0,
        },
        "task1_l_network_solutions": l_solutions,
        "task2_single_stub_solutions": stub_solutions,
    }

    out_path = Path(__file__).resolve().parent.parent / "results" / "theory_summary.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
