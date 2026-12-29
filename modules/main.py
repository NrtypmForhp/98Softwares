# **********************************************
# ---------------- 98 SOFTWARES ----------------
# ---------------- MAIN MODULE -----------------
# **********************************************

import subprocess, unicodedata, textwrap
from sys import platform

# Get printer dict
def get_printers_dict() -> dict:
    printers_list = []
    printers_dict = {}

    # Linux OS
    if platform in ["linux", "linux2"]:
        printers_list = subprocess.check_output(["lpstat", "-e"], encoding="utf-8")
        printers_list = printers_list.split("\n")[:-1]
        for printer in printers_list:
            printers_dict[printer] = printer.upper()

    # Windows OS
    if platform == "win32":
        list_count = 0
        printers = subprocess.check_output(["wmic", "printer", "get", "name"], encoding="utf-8")
        for line in printers.splitlines():
            line = line.strip()
            if len(line) > 0 and list_count !=0: printers_list.append(line)
            list_count += 1
        for printer in printers_list:
            printers_dict[printer] = printer.upper()

    return printers_dict

# Sanitize text for thermal printing
def sanitize_thermal_text(text: str) -> str:
    special_replacements = {
        "€": "EUR",
        "£": "GBP",
        "§": "S.",
        "°": " deg",
        "–": "-",
        "—": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
    }

    if not text: return ""

    for src, dst in special_replacements.items():
        text = text.replace(src, dst)
    normalized = unicodedata.normalize("NFKD", text)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    return " ".join(ascii_only.split())

# Get line width for thermal printing
def get_line_width_for_thermal_printing(paper_width_mm: int, font: str = "A") -> int:
    font_key = font.upper()
    presets = {
        58: {"A": 32, "B": 42},
        80: {"A": 48, "B": 64}
    }
    if paper_width_mm in presets:
        return presets[paper_width_mm].get(font_key, presets[paper_width_mm]["A"])

    # Fallback proportional for non common width (ex 76mm or 112mm)
    base_cols = max(20, round(paper_width_mm * 0.6))
    return base_cols if font_key == "A" else round(base_cols * 1.3)

# Center text for thermal printing
def center_thermal_block(text: str, width: int, sanitize_fn=None) -> str:
    if width <= 0:
        return text or ""

    centered_lines: list[str] = []
    for raw_line in (text or "").splitlines():
        line = sanitize_fn(raw_line) if sanitize_fn else raw_line.strip()
        if not line:
            centered_lines.append("")
            continue

        wrapped = textwrap.wrap(line, width=width) or [line]
        for part in wrapped:
            centered_lines.append(part.center(width))

    return "\n".join(centered_lines)

# Format item text for thermal printing
def format_item_lines(name:str, price:float | None = -1, quantity:float | int = 0, additions:list[str] | None = None, width: int = 32) -> str:
    clean_name = sanitize_thermal_text(name)
    quantity_str = f"{quantity:g}x " if quantity != 0 else ""
    left_title = f"{quantity_str}{clean_name}"

    show_price = price is not None and price != -1
    lines: list[str] = []

    if show_price:
        price_str = f"{price:.2f}".strip()
        price_col_width = max(len(price_str), 6)
        gap = 1
        desc_width = max(10, width - price_col_width - gap)

        wrapped_title = textwrap.wrap(left_title, width=desc_width) or [left_title]

        # First row: title + price (aligned to right)
        first_left = wrapped_title[0].ljust(desc_width)
        lines.append(f"{first_left}{' ' * gap}{price_str.rjust(price_col_width)}")
    else:
        wrapped_title = textwrap.wrap(left_title, width=max(10, width)) or [left_title]
        lines.append(wrapped_title[0])

    # Eventual extra lines in item name
    for extra in wrapped_title[1:]:
        lines.append(extra)

    # Additions under item
    if additions:
        for addition in additions:
            if isinstance(addition, dict):
                add_text = addition.get("addition") or ""
            else:
                add_text = "" if addition is None else str(addition)

            clean_addition = sanitize_thermal_text(add_text)
            if not clean_addition:
                continue

            add_lines = textwrap.wrap(
                f"- {clean_addition}",
                width=max(12, width - 2),
                initial_indent="  ",
                subsequent_indent="    ",
            )
            lines.extend(add_lines)

    return "\n".join(lines)
