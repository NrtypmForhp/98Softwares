# **********************************************
# ---------------- 98 SOFTWARES ----------------
# -------------- PRINTING MODULE ---------------
# **********************************************

import importlib
import subprocess
from datetime import datetime
from sys import platform
from typing import TYPE_CHECKING, Any

# Session import
from modules.session import session

if TYPE_CHECKING:
    win32print: Any = None
else: # Windows OS
    win32print = importlib.import_module("win32print") if platform == "win32" else None


ESC = b"\x1b"
GS = b"\x1d"
CUT_PARTIAL = GS + b"V\x01"

def feed_lines_cmd(lines: int) -> bytes:
    clamped = max(0, min(int(lines), 255))
    return ESC + b"d" + bytes([clamped])

def _print_windows(printer: str, payload: bytes) -> None:
    if win32print is None:
        raise RuntimeError("win32print is not available on this platform")

    date_time = datetime.now()
    date = date_time.strftime("%Y%m%d")
    time = date_time.strftime("%H%M%S")

    windows_printer = win32print.OpenPrinter(printer)
    try:
        printer_job = win32print.StartDocPrinter(
            windows_printer, 1, (f"job {date} {time}", None, "RAW")
        )
        try:
            win32print.StartPagePrinter(windows_printer)
            win32print.WritePrinter(windows_printer, payload)
            win32print.EndPagePrinter(windows_printer)
        finally:
            win32print.EndDocPrinter(windows_printer)
    finally:
        win32print.ClosePrinter(windows_printer)


def print_receipt(string_to_print:str, printer_string:str = "default_printer") -> None:
    settings = session.get("settings") or {}

    printer = settings.get(printer_string, "")
    autocut = settings.get(f"{printer_string}_autocut", "no")

    payload = string_to_print.encode("ascii", errors="replace")

    # Add autocut to string
    if autocut == "yes": payload += feed_lines_cmd(11) + CUT_PARTIAL
    else: payload += feed_lines_cmd(11)

    # Send string to printer
    if platform == "linux" or platform == "linux2": # Linux OS
        cmd = ["lpr", "-o", "raw"]
        if printer:
            cmd.extend(["-P", printer])

        print_cmd = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        if print_cmd.stdin is None:
            raise RuntimeError("Impossible to open stdin for lpr process")

        try:
            print_cmd.stdin.write(payload)
        finally:
            print_cmd.stdin.close()

        return_code = print_cmd.wait(timeout=15)
        if return_code != 0:
            raise RuntimeError(f"lpr stopped with code {return_code}")

    if platform == "win32": # Windows OS
        _print_windows(printer, payload)
