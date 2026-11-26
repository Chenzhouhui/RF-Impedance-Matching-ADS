import json
import os
from pathlib import Path
import numpy as np
from keysight.edatoolbox import ads
import keysight.ads.dataset as ds

ROOT = Path(__file__).resolve().parent.parent
ADS_DIR = os.environ.get("HPEESOF_DIR", r"C:\Program Files\Keysight\ADS2026")
SIM_DIR = ROOT / "ads_sim"
THEORY_PATH = ROOT / "results" / "theory_summary.json"


def run_net(sim: ads.CircuitSimulator, name: str, netlist: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    SIM_DIR.mkdir(parents=True, exist_ok=True)
    net_file = SIM_DIR / f"{name}.net"
    out_file = SIM_DIR / f"{name}.log"
    net_file.write_text(netlist, encoding="utf-8")
    sim.run_netlist(
        netlist,
        output_dir=str(SIM_DIR),
        working_dir=str(SIM_DIR),
        netlist_file=str(net_file),
        output_file=str(out_file),
        dataset_name=name,
    )
    ds_file = SIM_DIR / f"{name}.ds"
    with ds.open(str(ds_file)) as d:
        df = d.varblocks["SP1.SP"].to_dataframe().reset_index()
        freqs = df["freq"].to_numpy(dtype=float)
        s11 = df["S[1,1]"].to_numpy(dtype=complex)
        z11 = df["Z[1,1]"].to_numpy(dtype=complex)
    return freqs, s11, z11


def build_orig_load_net() -> str:
    return """Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no TopDesignName="orig_load"
Port:Term1 n1 0 Num=1 Z=50 Ohm
R:R1 n1 n2 R=30 Ohm
C:C1 n2 0 C=1.658 pF
SweepPlan:SP_Plan Start=1.0 GHz Stop=4.0 GHz Step=1 MHz
S_Param:SP1 SweepVar="freq" SweepPlan="SP_Plan" CalcS=yes CalcZ=yes
"""


def build_l_match_net(name: str, l_nh: float, c_pf: float) -> str:
    return f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no TopDesignName="{name}"
Port:Term1 n1 0 Num=1 Z=50 Ohm
C:Cm n1 0 C={c_pf:.8f} pF
L:Lm n1 n2 L={l_nh:.8f} nH
R:R1 n2 n3 R=30 Ohm
C:C1 n3 0 C=1.658 pF
SweepPlan:SP_Plan Start=1.0 GHz Stop=4.0 GHz Step=1 MHz
S_Param:SP1 SweepVar="freq" SweepPlan="SP_Plan" CalcS=yes CalcZ=yes
"""


def build_stub_match_net(name: str, d_deg: float, l_deg: float) -> str:
    return f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no TopDesignName="{name}"
Port:Term1 n1 0 Num=1 Z=50 Ohm
TLIN:TL_stub n1 n_open Z=50 Ohm E={l_deg:.8f} deg F=2.4 GHz
R:R_open n_open 0 R=1e12 Ohm
TLIN:TL_main n1 n2 Z=50 Ohm E={d_deg:.8f} deg F=2.4 GHz
R:R1 n2 n3 R=30 Ohm
C:C1 n3 0 C=1.658 pF
SweepPlan:SP_Plan Start=1.0 GHz Stop=4.0 GHz Step=1 MHz
S_Param:SP1 SweepVar="freq" SweepPlan="SP_Plan" CalcS=yes CalcZ=yes
"""


def main():
    theory = json.loads(THEORY_PATH.read_text(encoding="utf-8"))
    l_sol = theory["task1_l_network_solutions"][0]
    stub_sol1 = theory["task2_single_stub_solutions"][0]
    stub_sol2 = theory["task2_single_stub_solutions"][1]

    l0 = l_sol["L_nH"]
    c0 = l_sol["C_pF"]
    d0 = stub_sol2["d_deg"]
    st0 = stub_sol2["l_deg"]

    sim = ads.CircuitSimulator(hpeesof_dir=ADS_DIR)

    # 1. Core simulations
    cases = [
        ("orig_load", build_orig_load_net()),
        ("task1_l_match", build_l_match_net("task1_l_match", l0, c0)),
        ("task2_stub_match", build_stub_match_net("task2_stub_match", d0, st0)),
        ("task2_stub_sol1", build_stub_match_net("task2_stub_sol1", stub_sol1["d_deg"], stub_sol1["l_deg"])),
    ]

    # 2. Task 1 parameter tuning sweeps (L and C +/-10%, +/-20%)
    for factor, tag in [(0.8, "m20"), (0.9, "m10"), (1.1, "p10"), (1.2, "p20")]:
        cases.append((f"task1_L_{tag}", build_l_match_net(f"task1_L_{tag}", l0 * factor, c0)))
        cases.append((f"task1_C_{tag}", build_l_match_net(f"task1_C_{tag}", l0, c0 * factor)))

    # 3. Task 2 electrical length sweeps (d and l +/-5 deg, +/-10 deg)
    for delta, tag in [(-10.0, "m10"), (-5.0, "m5"), (5.0, "p5"), (10.0, "p10")]:
        cases.append((f"task2_d_{tag}", build_stub_match_net(f"task2_d_{tag}", d0 + delta, st0)))
        cases.append((f"task2_l_{tag}", build_stub_match_net(f"task2_l_{tag}", d0, st0 + delta)))

    print(f"Running {len(cases)} ADS hpeesofsim simulations...")
    for name, net in cases:
        freqs, s11, z11 = run_net(sim, name, net)
        idx24 = int(np.argmin(np.abs(freqs - 2.4e9)))
        s11_24_db = 20.0 * np.log10(max(abs(s11[idx24]), 1e-15))
        print(f"  {name:20s}: N={len(freqs)}, f0={freqs[idx24]/1e9:.3f} GHz, S11={s11_24_db:7.2f} dB, Zin={z11[idx24].real:.4f}{z11[idx24].imag:+.4f}j")


if __name__ == "__main__":
    main()
