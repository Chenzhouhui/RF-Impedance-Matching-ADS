import re
from pathlib import Path
import keysight.ads.dds as dds

WRK_DIR = Path(__file__).resolve().parent.parent / "RF_Matching_wrk"


def set_plot_axes(plot, title: str, ymin: float = -45.0, ymax: float = 0.0, ystep: float = 5.0):
    plot.title = title
    try:
        plot.axes[0].set_range(1.0e9, 4.0e9, 0.5e9)
    except Exception:
        pass
    try:
        plot.axes[1].set_range(ymin, ymax, ystep)
    except Exception:
        pass


def move_top_left(obj, x: int, y: int):
    b = obj.bbox
    obj.move((x - b.left, y - b.top))


def patch_dds_file(
    dds_name: str,
    view_rect: tuple[int, int, int, int],
    mkr_boxes: dict[str, tuple[int, int]] | None = None,
):
    dds_path = WRK_DIR / dds_name
    txt = dds_path.read_text(encoding="utf-8")
    x0, y0, x1, y1 = view_rect
    txt = re.sub(
        r'set\(ddWinId,\s*"PageViewRect_(\d+)",\s*list\([^)]+\)\);',
        rf'set(ddWinId, "PageViewRect_\1", list({x0}, {y1}, {x1}, {y0}));',
        txt,
    )
    txt = txt.replace('set(ddWinId, "Maximized", FALSE);', 'set(ddWinId, "Maximized", TRUE);')

    if mkr_boxes:
        parts = txt.split('markerID = get_new(traceID, "MarkerNew", ')
        for i in range(1, len(parts)):
            m_name = re.match(r'"([^"]+)"', parts[i])
            if m_name and m_name.group(1) in mkr_boxes:
                nx, ny = mkr_boxes[m_name.group(1)]
                ml = re.search(r'set\(markerID,\s*"MkrReadoutLeft",\s*(-?\d+)\);', parts[i])
                mr = re.search(r'set\(markerID,\s*"MkrReadoutRight",\s*(-?\d+)\);', parts[i])
                mt = re.search(r'set\(markerID,\s*"MkrReadoutTop",\s*(-?\d+)\);', parts[i])
                mb = re.search(r'set\(markerID,\s*"MkrReadoutBottom",\s*(-?\d+)\);', parts[i])
                if ml and mr and mt and mb:
                    w = int(mr.group(1)) - int(ml.group(1))
                    h = int(mb.group(1)) - int(mt.group(1))
                    parts[i] = re.sub(r'set\(markerID,\s*"MkrReadoutLeft",\s*-?\d+\);', f'set(markerID, "MkrReadoutLeft", {nx});', parts[i])
                    parts[i] = re.sub(r'set\(markerID,\s*"MkrReadoutRight",\s*-?\d+\);', f'set(markerID, "MkrReadoutRight", {nx + w});', parts[i])
                    parts[i] = re.sub(r'set\(markerID,\s*"MkrReadoutTop",\s*-?\d+\);', f'set(markerID, "MkrReadoutTop", {ny});', parts[i])
                    parts[i] = re.sub(r'set\(markerID,\s*"MkrReadoutBottom",\s*-?\d+\);', f'set(markerID, "MkrReadoutBottom", {ny + h});', parts[i])
        txt = 'markerID = get_new(traceID, "MarkerNew", '.join(parts)

    dds_path.write_text(txt, encoding="utf-8")


def build_task1_dds():
    f = dds.new_dds_file("Task3_Compare", WRK_DIR)
    page = f.pages[0]

    p1 = page.add_plot()
    t_orig = p1.add_trace("dB(S(1,1))")
    t_orig.color = dds.Color(15)
    t_orig.line_type = "short_dash"
    t_orig.width = 2.0

    t_match = p1.add_trace("dB(S(2,2))")
    t_match.color = dds.Color(1)
    t_match.width = 2.5

    t_match.add_marker("m1", "2.4 GHz")
    t_match.add_marker("m2", "1.926 GHz")
    t_match.add_marker("m3", "2.853 GHz")
    set_plot_axes(p1, "Task 1: L-Match S22 vs Unmatched S11 (dB)", -50.0, 0.0, 10.0)

    p2 = page.add_smith_chart()
    ts_orig = p2.add_trace("S(1,1)")
    ts_orig.color = dds.Color(15)
    ts_orig.line_type = "short_dash"
    ts_orig.width = 1.8

    ts = p2.add_trace("S(2,2)")
    ts.color = dds.Color(1)
    ts.width = 2.2
    ts_orig.add_marker("m_ZL", "2.4 GHz")
    ts.add_marker("m4", "2.4 GHz")
    p2.title = "Task 1: Smith Chart (S11=Load, S22=Matched)"

    move_top_left(p1, 200, 1850)
    move_top_left(p2, 4450, 1850)
    f.save("Task1_L_Match.dds")
    patch_dds_file(
        "Task1_L_Match.dds",
        view_rect=(-450, -150, 10800, 6750),
        mkr_boxes={"m2": (150, 80), "m1": (1850, 80), "m3": (3550, 80), "m_ZL": (5250, 80), "m4": (150, 740)},
    )


def build_task2_dds():
    f = dds.new_dds_file("Task3_Compare", WRK_DIR)
    page = f.pages[0]

    p1 = page.add_plot()
    t_orig = p1.add_trace("dB(S(1,1))")
    t_orig.color = dds.Color(15)
    t_orig.line_type = "short_dash"
    t_orig.width = 2.0

    t_match = p1.add_trace("dB(S(3,3))")
    t_match.color = dds.Color(5)
    t_match.width = 2.5

    t_match.add_marker("m1", "2.4 GHz")
    t_match.add_marker("m2", "2.123 GHz")
    t_match.add_marker("m3", "2.647 GHz")
    set_plot_axes(p1, "Task 2: Single-Stub S33 vs Unmatched S11 (dB)", -50.0, 0.0, 10.0)

    p2 = page.add_smith_chart()
    ts_orig = p2.add_trace("S(1,1)")
    ts_orig.color = dds.Color(15)
    ts_orig.line_type = "short_dash"
    ts_orig.width = 1.8

    ts = p2.add_trace("S(3,3)")
    ts.color = dds.Color(5)
    ts.width = 2.2
    ts_orig.add_marker("m_ZL", "2.4 GHz")
    ts.add_marker("m4", "2.4 GHz")
    p2.title = "Task 2: Smith Chart (S11=Load, S33=Matched)"

    move_top_left(p1, 200, 1850)
    move_top_left(p2, 4450, 1850)
    f.save("Task2_Stub_Match.dds")
    patch_dds_file(
        "Task2_Stub_Match.dds",
        view_rect=(-450, -150, 10800, 6750),
        mkr_boxes={"m2": (150, 80), "m1": (1850, 80), "m3": (3550, 80), "m_ZL": (5250, 80), "m4": (150, 740)},
    )


def build_single_sweep_dds(ds_name: str, dds_name: str, title: str):
    f = dds.new_dds_file(ds_name, WRK_DIR)
    page = f.pages[0]
    p1 = page.add_plot()
    t1 = p1.add_trace("dB(S(1,1))")
    t1.width = 2.0
    t1.add_marker("m1", "2.4 GHz")
    set_plot_axes(p1, title, -45.0, 0.0, 5.0)
    move_top_left(p1, 450, 1150)
    f.save(dds_name)
    patch_dds_file(
        dds_name,
        view_rect=(-500, -150, 7800, 5100),
        mkr_boxes={"m1": (450, 120)},
    )


def build_task3_dds():
    f = dds.new_dds_file("Task3_Compare", WRK_DIR)
    page = f.pages[0]

    p1 = page.add_plot()
    t1 = p1.add_trace("dB(S(1,1))")
    t1.color = dds.Color(15)
    t1.line_type = "short_dash"
    t1.width = 2.0

    t2 = p1.add_trace("dB(S(2,2))")
    t2.color = dds.Color(1)
    t2.width = 2.5

    t3 = p1.add_trace("dB(S(3,3))")
    t3.color = dds.Color(5)
    t3.width = 2.5

    t1.add_marker("m_orig", "2.4 GHz")
    t2.add_marker("m_L", "2.4 GHz")
    t3.add_marker("m_stub", "2.4 GHz")
    leg = p1.add_legend()
    set_plot_axes(p1, "Task 3: Comparison (S11=Original, S22=L-Match, S33=Single-Stub)", -110.0, 0.0, 10.0)

    move_top_left(p1, 350, 1200)
    move_top_left(leg, 4750, 1400)
    f.save("Task3_Compare.dds")
    patch_dds_file(
        "Task3_Compare.dds",
        view_rect=(-500, -150, 8200, 5200),
        mkr_boxes={"m_orig": (200, 120), "m_L": (2200, 120), "m_stub": (4200, 120)},
    )


def main():
    build_task1_dds()
    build_single_sweep_dds("Task1_Sweep_L", "Task1_Sweep_L.dds", "Task 1 Tuning: Series Inductor Lm (3.421 ~ 5.132 nH)")
    build_single_sweep_dds("Task1_Sweep_C", "Task1_Sweep_C.dds", "Task 1 Tuning: Shunt Capacitor Cm (0.866 ~ 1.299 pF)")
    build_task2_dds()
    build_single_sweep_dds("Task2_Sweep_d", "Task2_Sweep_d.dds", "Task 2 Tuning: Main Line d (65 ~ 85 deg)")
    build_single_sweep_dds("Task2_Sweep_l", "Task2_Sweep_l.dds", "Task 2 Tuning: Open Stub l (39.10 ~ 59.10 deg)")
    build_task3_dds()
    print("Rebuilt all 7 ADS .dds files with full wide PageViewRect")


if __name__ == "__main__":
    main()
