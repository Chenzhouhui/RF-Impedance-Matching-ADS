import ctypes
import os
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WRK_DIR = ROOT / "RF_Matching_wrk"
FIG_DIR = ROOT / "figures"
ADS_DIR = os.environ.get("HPEESOF_DIR", r"C:\Program Files\Keysight\ADS2026")
DDS_EXE = str(Path(ADS_DIR) / "bin" / "dds.exe")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
SW_MAXIMIZE = 3


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


def capture_window(hwnd: int, out_path: Path):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    hwndDC = user32.GetWindowDC(hwnd)
    mfcDC = gdi32.CreateCompatibleDC(hwndDC)
    bmp = gdi32.CreateCompatibleBitmap(hwndDC, w, h)
    old = gdi32.SelectObject(mfcDC, bmp)
    user32.PrintWindow(hwnd, mfcDC, 2)

    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth = w
    bmi.biHeight = -h
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    bmi.biCompression = 0
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mfcDC, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1)
    img.save(str(out_path))

    gdi32.SelectObject(mfcDC, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mfcDC)
    user32.ReleaseDC(hwnd, hwndDC)
    return img.size


def find_window_by_substring(substr: str, timeout: float = 15.0) -> list[tuple[int, str]]:
    found = []

    def enum_cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, buf, 256)
            if substr in buf.value:
                found.append((hwnd, buf.value))
        return True

    cb = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(enum_cb)
    t0 = time.time()
    while time.time() - t0 < timeout:
        found.clear()
        user32.EnumWindows(cb, 0)
        if found:
            return found
        time.sleep(0.4)
    return []


def kill_dds():
    subprocess.run(["taskkill", "/F", "/IM", "hpeesofdds.exe"], capture_output=True)
    subprocess.run(["taskkill", "/F", "/IM", "dds.exe"], capture_output=True)
    time.sleep(0.4)


def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["HPEESOF_DIR"] = r"C:\Program Files\Keysight\ADS2026"
    env["PATH"] = r"C:\Program Files\Keysight\ADS2026\bin;" + env["PATH"]

    targets = [
        ("Task1_L_Match", "ads_dds_task1.png"),
        ("Task1_Sweep_L", "ads_dds_task1_sweepL.png"),
        ("Task1_Sweep_C", "ads_dds_task1_sweepC.png"),
        ("Task2_Stub_Match", "ads_dds_task2.png"),
        ("Task2_Sweep_d", "ads_dds_task2_sweepD.png"),
        ("Task2_Sweep_l", "ads_dds_task2_sweepL.png"),
        ("Task3_Compare", "ads_dds_task3.png"),
    ]

    kill_dds()
    for stem, out_name in targets:
        dds_path = WRK_DIR / f"{stem}.dds"
        subprocess.Popen([DDS_EXE, str(dds_path)], env=env)
        wins = find_window_by_substring(stem, timeout=15.0)
        if not wins:
            raise RuntimeError(f"Window not found for {stem}")
        hwnd, title = wins[0]
        user32.ShowWindow(hwnd, SW_MAXIMIZE)
        time.sleep(3.2)
        sz = capture_window(hwnd, FIG_DIR / out_name)
        print(f"Captured {out_name}: title='{title}', size={sz}")
        kill_dds()


if __name__ == "__main__":
    main()
