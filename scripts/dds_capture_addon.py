import time
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMainWindow

LOG = Path(r"c:\Users\chen\Desktop\RF\scripts\dds_addon.log")
WRK_DIR = Path(r"c:\Users\chen\Desktop\RF\RF_Matching_wrk")
FIG_DIR = Path(r"c:\Users\chen\Desktop\RF\figures")
_TIMER = None


def log(msg: str):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(msg + "\n")


def pump(n: int = 8, delay: float = 0.08):
    for _ in range(n):
        QApplication.processEvents()
        time.sleep(delay)


def run_capture():
    import keysight.ads.dds as dds
    import keysight.ads.dds.app as app

    try:
        log("dds run_capture started")
        targets = [
            ("Task1_L_Match.dds", "ads_dds_task1.png"),
            ("Task1_Sweep_L.dds", "ads_dds_task1_sweepL.png"),
            ("Task1_Sweep_C.dds", "ads_dds_task1_sweepC.png"),
            ("Task2_Stub_Match.dds", "ads_dds_task2.png"),
            ("Task2_Sweep_d.dds", "ads_dds_task2_sweepD.png"),
            ("Task2_Sweep_l.dds", "ads_dds_task2_sweepL.png"),
            ("Task3_Compare.dds", "ads_dds_task3.png"),
        ]
        for dds_name, out_name in targets:
            stem = dds_name.replace(".dds", "")
            f = dds.open_dds_file(str(WRK_DIR / dds_name))
            pump(6)
            win = f.windows[0]
            mw = app.get_pyside_main_window(win)
            if mw is None:
                for w in QApplication.topLevelWidgets():
                    if isinstance(w, QMainWindow) and stem in w.windowTitle():
                        mw = w
                        break
            if mw is None:
                log(f"NOT FOUND mw for {dds_name}")
                continue
            mw.showMaximized()
            pump(8)
            # Try View All QAction and win.zoom_all()
            triggered = False
            for act in mw.findChildren(QAction):
                txt = act.text().replace("&", "").strip().lower()
                if txt in ("view all", "zoom to fit", "fit"):
                    act.trigger()
                    triggered = True
                    log(f"Triggered QAction '{act.text()}' for {dds_name}")
                    break
            if not triggered:
                win.zoom_all()
            pump(10)
            mw.grab().save(str(FIG_DIR / out_name))
            log(f"Saved {out_name} size={mw.size().width()}x{mw.size().height()}")
            mw.close()
            pump(4)
    except Exception:
        import traceback
        log(f"EXCEPTION: {traceback.format_exc()}")
    finally:
        log("DONE")
        QTimer.singleShot(300, lambda: app.exit_application(0))


def setup_addon(addon):
    global _TIMER
    LOG.write_text("dds setup_addon called\n", encoding="utf-8")
    _TIMER = QTimer()
    _TIMER.setSingleShot(True)
    _TIMER.timeout.connect(run_capture)
    _TIMER.start(2500)
