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

# Modules import
from modules.main import sanitize_thermal_text, get_line_width_for_thermal_printing, center_thermal_block, format_item_lines

if TYPE_CHECKING:
    win32print: Any = None
else: # Windows OS
    win32print = importlib.import_module("win32print") if platform == "win32" else None


ESC = b"\x1b"
GS = b"\x1d"
CUT_PARTIAL = GS + b"V\x01"

# Format text for printing receipt
def _format_receipt_text_for_thermal_printing(receipt_data:dict, printer:str = "default_printer") -> str:
    settings = session.get("settings") or {}
    paper_width = settings.get(f"{printer}_paper_width", 57)
    line_width = get_line_width_for_thermal_printing(paper_width)
    divider_line = "-" * line_width

    receipt_text = ""

    # Set header text
    raw_header = settings.get("header", "")
    centered_header = center_thermal_block(
        raw_header,
        width=line_width,
        sanitize_fn=sanitize_thermal_text
    )

    header_section = f"{centered_header}\n{divider_line}\n" if centered_header else f"{divider_line}\n"
    receipt_text += header_section

    # Receipt number
    raw_receipt_number = f"""{session.get('msg')['orders_view']['receipt-info']}: {receipt_data['receipt_number']}/{receipt_data['progressive_receipts_number']}
{receipt_data['date']} - {receipt_data['time']}"""
    centered_receipt_number = center_thermal_block(
        raw_receipt_number,
        width=line_width,
        sanitize_fn=sanitize_thermal_text
    )
    receipt_number_section = f"{centered_receipt_number}\n{divider_line}\n" if centered_receipt_number else f"{divider_line}\n"
    receipt_text += receipt_number_section

    # Customer data
    raw_customer_data = ""
    if receipt_data["customer"]:
        raw_customer_data += f"{session.get('msg')['orders_view']['customer-name']}: {receipt_data['customer']}"
    if receipt_data["table"] != -1:
        if raw_customer_data: raw_customer_data += "\n"
        raw_customer_data += f"{session.get('msg')['orders_view']['customer-table-number']}: {receipt_data['table']}"
    if raw_customer_data:
        centered_customer_data = center_thermal_block(
            raw_customer_data,
            width=line_width,
            sanitize_fn=sanitize_thermal_text
        )
        customer_data_section = f"{centered_customer_data}\n{divider_line}\n" if centered_customer_data else f"{divider_line}\n"
        receipt_text += customer_data_section

    # Products
    for product in receipt_data["products"]:
        product_name = product["product"]
        price = product["total_price"]
        quantity = product["quantity"]
        additions = product["additions"]

        product_str = format_item_lines(product_name, price, quantity, additions, line_width)
        receipt_text += f"{product_str}\n\n"

    receipt_text += f"{divider_line}\n"

    # Grand total
    grand_total_section = format_item_lines(str(session.get('msg')['orders_view']['grand-total']).upper(), receipt_data["grand_total"], width=line_width)
    receipt_text += f"{grand_total_section}"

    return receipt_text

# Format text for printing order
def _format_order_text_for_thermal_printing(receipt_data:dict, printer:str = "default_printer") -> str:
    settings = session.get("settings") or {}
    paper_width = settings.get(f"{printer}_paper_width", 57)
    line_width = get_line_width_for_thermal_printing(paper_width)
    divider_line = "-" * line_width

    order_text = ""

    # Set header text
    raw_header = settings.get("header", "")
    centered_header = center_thermal_block(
        raw_header,
        width=line_width,
        sanitize_fn=sanitize_thermal_text
    )

    header_section = f"{centered_header}\n{divider_line}\n" if centered_header else f"{divider_line}\n"
    order_text += header_section

    # Receipt number
    raw_receipt_number = f"""{session.get('msg')['orders_view']['receipt-info']}: {receipt_data['receipt_number']}/{receipt_data['progressive_receipts_number']}
{receipt_data['date']} - {receipt_data['time']}"""
    centered_receipt_number = center_thermal_block(
        raw_receipt_number,
        width=line_width,
        sanitize_fn=sanitize_thermal_text
    )
    receipt_number_section = f"{centered_receipt_number}\n{divider_line}\n" if centered_receipt_number else f"{divider_line}\n"
    order_text += receipt_number_section

    # Customer data
    raw_customer_data = ""
    if receipt_data["customer"]:
        raw_customer_data += f"{session.get('msg')['orders_view']['customer-name']}: {receipt_data['customer']}"
    if receipt_data["table"] != -1:
        if raw_customer_data: raw_customer_data += "\n"
        raw_customer_data += f"{session.get('msg')['orders_view']['customer-table-number']}: {receipt_data['table']}"
    if raw_customer_data:
        centered_customer_data = center_thermal_block(
            raw_customer_data,
            width=line_width,
            sanitize_fn=sanitize_thermal_text
        )
        customer_data_section = f"{centered_customer_data}\n{divider_line}\n" if centered_customer_data else f"{divider_line}\n"
        order_text += customer_data_section

    # Products
    for product in receipt_data["products"]:
        product_name = product["product"]
        quantity = product["quantity"]
        additions = product["additions"]

        product_str = format_item_lines(product_name, quantity=quantity, additions=additions, width=line_width)
        order_text += f"{product_str}\n\n"

    order_text += f"{divider_line}\n"

    return order_text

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
