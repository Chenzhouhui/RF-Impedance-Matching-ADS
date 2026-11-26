from pathlib import Path
from PySide6.QtCore import QTimer

LOG = Path(r"c:\Users\chen\Desktop\RF\scripts\addon_debug.log")
FIG_DIR = Path(r"c:\Users\chen\Desktop\RF\figures")
_STARTED = False
_TIMER = None


def log(msg: str):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(msg + "\n")


def run_capture():
    import time
    import keysight.ads.de as de
    import keysight.ads.de.app as app
    from keysight.ads import ael
    from PySide6.QtWidgets import QApplication, QMainWindow

    try:
        log("run_capture started")
        try:
            wrk = de.active_workspace()
        except RuntimeError:
            wrk = de.open_workspace(r"c:\Users\chen\Desktop\RF\RF_Matching_wrk")
        log(f"workspace: {wrk.path}")

        for cell, out_name in [
            ("Task1_L_Match", "ads_sch_task1.png"),
            ("Task2_Stub_Match", "ads_sch_task2.png"),
            ("Task3_Compare", "ads_sch_task3.png"),
        ]:
            try:
                ael.call.de_bring_view_to_top_or_open_new_window("RF_Matching_lib", cell, "schematic")
                log(f"opened {cell} via bring_view")
            except Exception as e:
                log(f"bring_view({cell}) err: {e}")
                d = de.db_uu.open_design(f"RF_Matching_lib:{cell}:schematic")
                ael.call.de_show_context_in_new_window(d)

            for _ in range(10):
                QApplication.processEvents()
                time.sleep(0.1)

            captured = False
            for w in QApplication.topLevelWidgets():
                if isinstance(w, QMainWindow) and cell in w.windowTitle():
                    w.showMaximized()
                    for _ in range(10):
                        QApplication.processEvents()
                        time.sleep(0.08)
                    try:
                        ael.call.de_view_all()
                    except Exception as e:
                        log(f"de_view_all err: {e}")
                    for _ in range(12):
                        QApplication.processEvents()
                        time.sleep(0.08)
                    w.grab().save(str(FIG_DIR / out_name))
                    log(f"Saved {out_name} size={w.size().width()}x{w.size().height()}")
                    w.close()
                    QApplication.processEvents()
                    captured = True
                    break
            if not captured:
                log(f"NOT FOUND window for {cell}; titles={[w.windowTitle() for w in QApplication.topLevelWidgets() if isinstance(w, QMainWindow)]}")
    except Exception:
        import traceback
        log(f"EXCEPTION: {traceback.format_exc()}")
    finally:
        log("DONE")
        QTimer.singleShot(300, QApplication.quit)


def setup_addon(addon):
    LOG.write_text("setup_addon called\n", encoding="utf-8")


def generate_menu(addon, win_def):
    global _STARTED, _TIMER
    import keysight.ads.de.app as app
    log(f"generate_menu: {win_def.window_type}")
    if not _STARTED and win_def.window_type == app.WindowType.MAIN_WINDOW:
        _STARTED = True
        _TIMER = QTimer()
        _TIMER.setSingleShot(True)
        _TIMER.timeout.connect(run_capture)
        _TIMER.start(2500)
