import json
import os
import shutil
from pathlib import Path

import keysight.ads.de as de
from keysight.ads.de import db_uu as db
from keysight.edatoolbox import ads
import keysight.ads.dataset as ds

ROOT = Path(__file__).resolve().parent.parent
WRK_DIR = ROOT / "RF_Matching_wrk"
DATA_DIR = WRK_DIR / "data"
ADS_DIR = os.environ.get("HPEESOF_DIR", r"C:\Program Files\Keysight\ADS2026")
THEORY_PATH = ROOT / "results" / "theory_summary.json"


def setup_sp(design: db.Design, x: float, y: float, name: str = "SP1") -> db.Instance:
    sp = design.add_instance(("ads_simulation", "S_Param", "symbol"), (x, y), name=name, angle=0)
    sp.parameters["Start"].value = "1.0 GHz"
    sp.parameters["Stop"].value = "4.0 GHz"
    sp.parameters["Step"].value = "1 MHz"
    sp.parameters["CalcZ"].value = "yes"
    return sp


def setup_param_sweep(design: db.Design, x: float, y: float, sweep_var: str, start: str, stop: str, step: str) -> db.Instance:
    ps = design.add_instance(("ads_simulation", "ParamSweep", "symbol"), (x, y), name="Sweep1", angle=0)
    ps.parameters["SweepVar"].value = f'"{sweep_var}"'
    ps.parameters["Start"].value = start
    ps.parameters["Stop"].value = stop
    ps.parameters["Step"].value = step
    # Repeatable parameter SimInstanceName
    param = ps.parameters["SimInstanceName"]
    if hasattr(param, "repeats"):
        param.repeats[0].value = '"SP1"'
    else:
        param.value = ['"SP1"']
    return ps


def add_l_match_branch(design: db.Design, y: float, port_num: int, l_val: str, c_val: str, prefix: str = ""):
    t = design.add_instance(("ads_simulation", "Term", "symbol"), (0.0, y), name=f"Term{port_num}", angle=-90)
    t.parameters["Num"].value = str(port_num)
    t.parameters["Z"].value = "50 Ohm"
    design.add_instance(("ads_rflib", "GROUND", "symbol"), (0.0, y - 1.0), angle=-90)

    cm = design.add_instance(("ads_rflib", "C", "symbol"), (1.5, y), name=f"Cm{prefix}", angle=-90)
    cm.parameters["C"].value = c_val
    design.add_instance(("ads_rflib", "GROUND", "symbol"), (1.5, y - 1.0), angle=-90)

    lm = design.add_instance(("ads_rflib", "L", "symbol"), (2.5, y), name=f"Lm{prefix}", angle=0)
    lm.parameters["L"].value = l_val

    r1 = design.add_instance(("ads_rflib", "R", "symbol"), (4.25, y), name=f"RL{prefix}", angle=0)
    r1.parameters["R"].value = "30 Ohm"

    cl = design.add_instance(("ads_rflib", "C", "symbol"), (6.0, y), name=f"CL{prefix}", angle=-90)
    cl.parameters["C"].value = "1.658 pF"
    design.add_instance(("ads_rflib", "GROUND", "symbol"), (6.0, y - 1.0), angle=-90)

    design.add_wire([(0.0, y), (2.5, y)])
    design.add_wire([(3.5, y), (4.25, y)])
    design.add_wire([(5.25, y), (6.0, y)])


def add_stub_match_branch(design: db.Design, y: float, port_num: int, d_val: str, l_val: str, prefix: str = ""):
    t = design.add_instance(("ads_simulation", "Term", "symbol"), (0.0, y), name=f"Term{port_num}", angle=-90)
    t.parameters["Num"].value = str(port_num)
    t.parameters["Z"].value = "50 Ohm"
    design.add_instance(("ads_rflib", "GROUND", "symbol"), (0.0, y - 1.0), angle=-90)

    tl_stub = design.add_instance(("ads_tlines", "TLIN", "symbol"), (1.5, y), name=f"TL_stub{prefix}", angle=-90)
    tl_stub.parameters["Z"].value = "50 Ohm"
    tl_stub.parameters["E"].value = l_val
    tl_stub.parameters["F"].value = "2.4 GHz"

    tl_main = design.add_instance(("ads_tlines", "TLIN", "symbol"), (2.5, y), name=f"TL_main{prefix}", angle=0)
    tl_main.parameters["Z"].value = "50 Ohm"
    tl_main.parameters["E"].value = d_val
    tl_main.parameters["F"].value = "2.4 GHz"

    r1 = design.add_instance(("ads_rflib", "R", "symbol"), (4.25, y), name=f"RL{prefix}", angle=0)
    r1.parameters["R"].value = "30 Ohm"

    cl = design.add_instance(("ads_rflib", "C", "symbol"), (6.0, y), name=f"CL{prefix}", angle=-90)
    cl.parameters["C"].value = "1.658 pF"
    design.add_instance(("ads_rflib", "GROUND", "symbol"), (6.0, y - 1.0), angle=-90)

    design.add_wire([(0.0, y), (2.5, y)])
    design.add_wire([(3.5, y), (4.25, y)])
    design.add_wire([(5.25, y), (6.0, y)])


def add_orig_load_branch(design: db.Design, y: float, port_num: int, prefix: str = ""):
    t = design.add_instance(("ads_simulation", "Term", "symbol"), (0.0, y), name=f"Term{port_num}", angle=-90)
    t.parameters["Num"].value = str(port_num)
    t.parameters["Z"].value = "50 Ohm"
    design.add_instance(("ads_rflib", "GROUND", "symbol"), (0.0, y - 1.0), angle=-90)

    r1 = design.add_instance(("ads_rflib", "R", "symbol"), (2.0, y), name=f"RL{prefix}", angle=0)
    r1.parameters["R"].value = "30 Ohm"

    cl = design.add_instance(("ads_rflib", "C", "symbol"), (4.0, y), name=f"CL{prefix}", angle=-90)
    cl.parameters["C"].value = "1.658 pF"
    design.add_instance(("ads_rflib", "GROUND", "symbol"), (4.0, y - 1.0), angle=-90)

    design.add_wire([(0.0, y), (2.0, y)])
    design.add_wire([(3.0, y), (4.0, y)])


def save_and_sim(sim: ads.CircuitSimulator, design: db.Design, cell_name: str):
    design.save_design()
    netlist = design.generate_netlist()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    net_path = DATA_DIR / f"{cell_name}.net"
    log_path = DATA_DIR / f"{cell_name}.log"
    net_path.write_text(netlist, encoding="utf-8")
    sim.run_netlist(
        netlist,
        output_dir=str(DATA_DIR),
        working_dir=str(DATA_DIR),
        netlist_file=str(net_path),
        output_file=str(log_path),
        dataset_name=cell_name,
    )


def main():
    theory = json.loads(THEORY_PATH.read_text(encoding="utf-8"))
    l_sol = theory["task1_l_network_solutions"][0]
    stub_sol2 = theory["task2_single_stub_solutions"][1]

    l0 = l_sol["L_nH"]
    c0 = l_sol["C_pF"]
    d0 = stub_sol2["d_deg"]
    st0 = stub_sol2["l_deg"]

    if de.workspace_is_open():
        de.close_workspace()
    if WRK_DIR.exists():
        shutil.rmtree(WRK_DIR)

    ws = de.create_workspace(str(WRK_DIR))
    ws.open()
    lib_dir = WRK_DIR / "RF_Matching_lib"
    de.create_new_library("RF_Matching_lib", str(lib_dir))
    ws.add_library("RF_Matching_lib", str(lib_dir), de.LibraryMode.NON_SHARED)

    sim = ads.CircuitSimulator(hpeesof_dir=ADS_DIR)

    # 1. Task1_L_Match
    d1 = db.create_schematic("RF_Matching_lib:Task1_L_Match:schematic")
    tr = de.db.Transaction(d1, "Task1_L_Match")
    add_l_match_branch(d1, 0.0, 1, f"{l0:.4f} nH", f"{c0:.4f} pF")
    setup_sp(d1, 0.0, 2.2)
    tr.commit()
    save_and_sim(sim, d1, "Task1_L_Match")

    # 2. Task1_Sweep_L
    d1l = db.create_schematic("RF_Matching_lib:Task1_Sweep_L:schematic")
    tr = de.db.Transaction(d1l, "Task1_Sweep_L")
    add_l_match_branch(d1l, 0.0, 1, "Lm_val nH", f"{c0:.4f} pF")
    setup_sp(d1l, 0.0, 2.2)
    v = d1l.add_instance(("ads_datacmps", "VAR", "symbol"), (5.0, 2.2), name="VAR1", angle=-90)
    v.vars["Lm_val"] = f"{l0:.4f}"
    setup_param_sweep(d1l, 2.5, 2.2, "Lm_val", f"{l0*0.8:.4f}", f"{l0*1.2:.4f}", f"{l0*0.1:.4f}")
    tr.commit()
    save_and_sim(sim, d1l, "Task1_Sweep_L")

    # 3. Task1_Sweep_C
    d1c = db.create_schematic("RF_Matching_lib:Task1_Sweep_C:schematic")
    tr = de.db.Transaction(d1c, "Task1_Sweep_C")
    add_l_match_branch(d1c, 0.0, 1, f"{l0:.4f} nH", "Cm_val pF")
    setup_sp(d1c, 0.0, 2.2)
    v = d1c.add_instance(("ads_datacmps", "VAR", "symbol"), (5.0, 2.2), name="VAR1", angle=-90)
    v.vars["Cm_val"] = f"{c0:.4f}"
    setup_param_sweep(d1c, 2.5, 2.2, "Cm_val", f"{c0*0.8:.4f}", f"{c0*1.2:.4f}", f"{c0*0.1:.4f}")
    tr.commit()
    save_and_sim(sim, d1c, "Task1_Sweep_C")

    # 4. Task2_Stub_Match
    d2 = db.create_schematic("RF_Matching_lib:Task2_Stub_Match:schematic")
    tr = de.db.Transaction(d2, "Task2_Stub_Match")
    add_stub_match_branch(d2, 0.0, 1, f"{d0:.2f} deg", f"{st0:.2f} deg")
    setup_sp(d2, 0.0, 2.2)
    tr.commit()
    save_and_sim(sim, d2, "Task2_Stub_Match")

    # 5. Task2_Sweep_d
    d2d = db.create_schematic("RF_Matching_lib:Task2_Sweep_d:schematic")
    tr = de.db.Transaction(d2d, "Task2_Sweep_d")
    add_stub_match_branch(d2d, 0.0, 1, "d_deg deg", f"{st0:.2f} deg")
    setup_sp(d2d, 0.0, 2.2)
    v = d2d.add_instance(("ads_datacmps", "VAR", "symbol"), (5.0, 2.2), name="VAR1", angle=-90)
    v.vars["d_deg"] = f"{d0:.2f}"
    setup_param_sweep(d2d, 2.5, 2.2, "d_deg", f"{d0-10:.2f}", f"{d0+10:.2f}", "5.0")
    tr.commit()
    save_and_sim(sim, d2d, "Task2_Sweep_d")

    # 6. Task2_Sweep_l
    d2l = db.create_schematic("RF_Matching_lib:Task2_Sweep_l:schematic")
    tr = de.db.Transaction(d2l, "Task2_Sweep_l")
    add_stub_match_branch(d2l, 0.0, 1, f"{d0:.2f} deg", "l_deg deg")
    setup_sp(d2l, 0.0, 2.2)
    v = d2l.add_instance(("ads_datacmps", "VAR", "symbol"), (5.0, 2.2), name="VAR1", angle=-90)
    v.vars["l_deg"] = f"{st0:.2f}"
    setup_param_sweep(d2l, 2.5, 2.2, "l_deg", f"{st0-10:.2f}", f"{st0+10:.2f}", "5.0")
    tr.commit()
    save_and_sim(sim, d2l, "Task2_Sweep_l")

    # 7. Task3_Compare (3 ports in one schematic: P1=Original, P2=L-match, P3=Stub-match)
    d3 = db.create_schematic("RF_Matching_lib:Task3_Compare:schematic")
    tr = de.db.Transaction(d3, "Task3_Compare")
    add_orig_load_branch(d3, 3.0, 1, "_orig")
    add_l_match_branch(d3, 0.5, 2, f"{l0:.4f} nH", f"{c0:.4f} pF", "_L")
    add_stub_match_branch(d3, -2.0, 3, f"{d0:.2f} deg", f"{st0:.2f} deg", "_stub")
    setup_sp(d3, 0.0, 5.0)
    tr.commit()
    save_and_sim(sim, d3, "Task3_Compare")

    de.close_workspace()

    # Verify all datasets
    for cell in ["Task1_L_Match", "Task1_Sweep_L", "Task1_Sweep_C", "Task2_Stub_Match", "Task2_Sweep_d", "Task2_Sweep_l", "Task3_Compare"]:
        ds_path = DATA_DIR / f"{cell}.ds"
        with ds.open(str(ds_path)) as d:
            print(f"{cell:18s}: varblocks={list(d.varblocks.keys())}")
            for k, vb in d.varblocks.items():
                df = vb.to_dataframe().reset_index()
                print(f"   {k}: rows={len(df)}, cols={df.columns.tolist()[:6]}")


if __name__ == "__main__":
    main()
