"""
ict68_specs.py
--------------
Checks catalog products against the ICT68 minimum specs that can be read
from their text. Every check is True, False or None (the catalog does not
say). None is never counted as a pass.

    data/ict68/ict68_checks.csv   item, check, min

shortcut: a check only reads what the product page states in plain text,
replace with structured specs when MON can provide them.
"""

import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = pd.read_csv(os.path.join(HERE, "data", "ict68", "ict68_checks.csv"), encoding="utf-8")

VAT = 1.07

# item -> which catalog rows can be that kind of product
AIO = r"all-in-one|\baio\b"
KINDS = {
    "desktop": ([4, 5, 6], lambda r: r["Product_Type"] == "Desktop Computer" and not re.search(AIO, _text(r), re.I)),
    "aio": ([7, 8], lambda r: r["Product_Type"] == "Desktop Computer" and re.search(AIO, _text(r), re.I)),
    "laptop": ([9, 10, 11], lambda r: r["Product_Type"] == "Laptop"),
    "firewall": ([24, 25], lambda r: r["Product_Type"] == "Firewall" and not re.search(
        r"renewal|license|bundle|subscription|\bMA\b|service", r["Title"], re.I)),
    "access point": ([35, 36], lambda r: re.search(r"^ruckus [a-z]\d|instant on ap\d", r["Title"], re.I)),
    "monitor": ([57, 58], lambda r: r["Product_Type"] == "Monitor"),
    "ups": ([59, 60, 61, 62], lambda r: re.search(r"\bups\b", r["Title"], re.I)),
    "client os": ([65], lambda r: re.search(r"^windows 1[01] pro", r["Title"], re.I)),
    "server os": ([66], lambda r: re.search(r"^windows server (?:standard|datacenter)", r["Title"], re.I)),
    "office suite": ([67, 68, 69], lambda r: re.search(
        r"^(?:microsoft 365 (?:f3|e\d|apps|business)|office 365 e\d|microsoft office|"
        r"google workspace|zoho workplace|lark )", r["Title"], re.I)),
    "antivirus": ([70], lambda r: r["Product_Type"] == "Antivirus" and not re.search(
        "server|office 365|virtualization|managed|hybrid|hybird", r["Title"], re.I)),
}

# Rented per year: not comparable with a price per set.
SUBSCRIPTION = re.compile(r"^(?:microsoft 365|office 365|google workspace|zoho workplace|lark )", re.I)

LABELS = {
    "word": "โปรแกรมเอกสาร", "sheet": "ตารางคำนวณ", "slide": "นำเสนอข้อมูล",
    "mail": "อีเมล", "admin": "บริหารสิทธิ์จากส่วนกลาง",
    "price": "ราคาไม่เกินราคากลาง (รวม VAT)",
    "ram_type": "RAM DDR", "ram_gb": "RAM (GB)", "ssd_gb": "SSD (GB)",
    "cores": "CPU core", "threads": "CPU thread", "boost_ghz": "ความเร็วสูงสุด (GHz)",
    "cache_mb": "Cache (MB)", "screen_in": "จอ (นิ้ว)", "res_w": "ความละเอียดแนวกว้าง",
    "camera": "กล้อง 720p", "video_port": "HDMI/VGA", "lan": "LAN",
    "wifi_ax": "Wi-Fi 802.11ax", "npu": "NPU", "refresh_hz": "Refresh rate (Hz)",
    "contrast": "Contrast ratio", "va": "VA", "watt": "Watt", "ngfw_gbps": "NGFW throughput (Gbps)",
    "poe": "PoE", "dual_band": "2.4 และ 5 GHz", "mimo4": "4x4 MIMO", "os_cores": "รองรับ CPU (core)",
}


LABELS_EN = {
    **{c: label for c, label in LABELS.items() if label.isascii()},
    "price": "price within the reference price (with VAT)",
    "word": "word processor", "sheet": "spreadsheet", "slide": "presentation",
    "mail": "e-mail", "admin": "central administration",
    "boost_ghz": "maximum speed (GHz)", "screen_in": "screen (inch)",
    "res_w": "horizontal resolution", "camera": "720p camera",
    "dual_band": "2.4 and 5 GHz", "os_cores": "supported CPU (core)",
}

# Marks an answer that contains check results, by language.
CHECKED = {False: "ข้อที่ระบบตรวจได้", True: "checks the system can read"}


def _text(row):
    return f"{row['Title']}\n{row['Description']}"


def _one(values):
    """The single value the text states; None when absent or conflicting."""
    values = set(values)
    return values.pop() if len(values) == 1 else None


def _numbers(pattern, text):
    return [
        float(next(g for g in m.groups() if g).replace(",", ""))
        for m in re.finditer(pattern, text, re.I)
    ]


def _ram_lines(text):
    """Lines about fitted memory, not what the board could take."""
    lines = [
        line for line in text.split("\n")
        if not re.search(r"max|up to|support|รองรับ|gddr|geforce|radeon|card", line, re.I)
    ]
    total = re.search(r"total system memory\s*:?\s*\n?\s*\n?([^\n]+)", text, re.I)
    return total.group(1) if total else "\n".join(lines)


def ram_gb(row):
    return _one(_numbers(
        r"(?:(?<![\d.])(\d{1,3})\s*GB[^\n/+]{0,18}(?<!G)DDR\d|DDR\d\w*\s*(\d{1,3})\s*GB"
        r"|RAM\s*:?\s*(?:\d\s*x\s*)?(\d{1,3})\s*GB)", _ram_lines(_text(row))))


def ram_type(row):
    return _one(_numbers(r"(?<!G)DDR(\d)", _ram_lines(_text(row))))


def ssd_gb(row):
    found = [
        float(size) * (1000 if unit.upper() == "TB" else 1)
        for size, unit in re.findall(
            r"(?<![\d.])(\d{1,4})\s*(GB|TB)(?:(?!\d\s*(?:GB|TB)|rpm|HDD|\+|/|\n).){0,40}(?:SSD|Solid State|NVMe)",
            _text(row), re.I)
    ]
    return _one(found)


def screen_in(row):
    sizes = [s for s in _numbers(r"(?<![\d.])(\d{2}(?:\.\d+)?)\s*-?\s*(?:\"|”|''|inch|นิ้ว)", _text(row)) if 10 <= s <= 35]
    if row["Product_Type"] == "Monitor":
        sizes += _numbers(r"panel size \(inch\)\s*:\s*(\d{2}(?:\.\d+)?)", _text(row))
    return _one(sizes)


def res_w(row):
    widths = _numbers(r"(\d{4})\s*[x×*]\s*\d{3,4}", _text(row))
    if not widths and re.search(r"\bFHD\b|full hd", _text(row), re.I):
        return 1920
    return _one(widths)


def wifi_ax(row):
    if re.search(r"wi-?fi\s*6|802\.11\s*\w*ax|\bax2\d\d\b|\bwifi6", _text(row), re.I):
        return 1
    return 0 if re.search(r"wi-?fi\s*5\b|802\.11\s*ac", _text(row), re.I) else None


def _stated(pattern):
    return lambda row: 1 if re.search(pattern, _text(row), re.I) else None


def _program(pattern):
    """A named program. Pages that say Office apps are excluded stay unknown."""
    def read(row):
        if re.search(r"ไม่รวมแอป Office", _text(row)):
            return None
        return 1 if re.search(pattern, row["Description"], re.I) else None
    return read


def admin(row):
    # A boxed key for one PC has no central administration.
    if "Product Key อยู่ภายในกล่อง" in _text(row):
        return 0
    return _stated(r"admin (?:console|center)|ศูนย์การจัดการ|บริหารสิทธิ์")(row)


def _number(pattern):
    return lambda row: _one(_numbers(pattern, _text(row)))


READERS = {
    "ram_gb": ram_gb, "ram_type": ram_type, "ssd_gb": ssd_gb,
    "screen_in": screen_in, "res_w": res_w, "wifi_ax": wifi_ax,
    "word": _program(r"(?<![a-z])(?:word|docs)(?![a-z])"),
    "sheet": _program(r"(?<![a-z])(?:excel|sheets)(?![a-z])"),
    "slide": _program(r"powerpoint|(?<![a-z])slides(?![a-z])"),
    "mail": _stated(r"outlook|gmail|อีเมล|(?<![a-z])e-?mail"),
    "admin": admin,
    "cores": _number(r"(\d{1,2})\s*cores?\b"),
    "threads": _number(r"(\d{1,2})\s*threads?\b|/(\d{1,2})T/"),
    "boost_ghz": _number(r"up to\s*(\d\.\d+)\s*GHz"),
    "cache_mb": _number(r"(\d{1,2})\s*MB?\s*cache|cores?/(\d{1,2})MB"),
    "camera": _stated(r"720p|1080p|\b(?:hd|fhd) camera"),
    "video_port": _stated(r"hdmi|\bvga\b"),
    "lan": _stated(r"rj-?45|gigabit ethernet|10/100/1000|2\.5g ethernet"),
    "npu": _stated(r"\bnpu\b"),
    "refresh_hz": _number(r"(\d{2,3})\s*Hz"),
    "contrast": _number(r"([\d,]{3,6})\s*:\s*0?1(?!\d)"),
    "va": _number(r"(\d{3,5})\s*VA\b"),
    "watt": _number(r"(\d{3,5})\s*W(?:att)?s?\b"),
    "ngfw_gbps": _number(r"NGFW[^\n]{0,24}?([\d.]+)\s*Gbps"),
    "poe": _stated(r"\bpoe\b"),
    "dual_band": _stated(r"dual[- ]band|2\.4\s*GHz.*5\s*GHz"),
    "mimo4": _stated(r"4x4"),
    "os_cores": _number(r"(\d{2})\s*(?:Lic\b|core)"),
}


def price_check(row, limit):
    """Web prices may or may not include VAT, so a pass must survive adding it."""
    low = pd.to_numeric(row["Price_Min"], errors="coerce")
    high = pd.to_numeric(row["Price_Max"], errors="coerce")
    if pd.isna(low):
        return None
    if low > limit:
        return False
    return True if high * VAT <= limit else None


def evaluate(row, item):
    """[(label, True/False/None, text)] for one product and one item dict."""
    if item["unit"] == "บาท/ชุด" and SUBSCRIPTION.search(row["Title"]):
        results = [("price", None, row["Price_Display"])]
    else:
        results = [("price", price_check(row, item["price"]), row["Price_Display"])]
    for _, check in CHECKS[CHECKS["item"] == item["item"]].iterrows():
        value = READERS[check["check"]](row)
        ok = None if value is None else value >= check["min"]
        # min 1 is a yes/no check
        shown = f"{value:g} (ต้อง ≥ {check['min']:g})" if value is not None and check["min"] != 1 else ""
        results.append((check["check"], ok, shown))
    return results


def kind_of(row):
    return next((k for k, (_, match) in KINDS.items() if match(row)), None)


def items_of_kind(kind):
    return KINDS[kind][0] if kind else []


def candidates(item, catalog):
    """
    (rows that fail nothing, best first; the nearest failing row or None).
    Each entry is (row, results).
    """
    kind = next((k for k, (items, _) in KINDS.items() if item["item"] in items), None)
    if kind is None:
        return [], None
    scored = [
        (row, evaluate(row, item)) for _, row in catalog.iterrows() if KINDS[kind][1](row)
    ]

    def passed(entry):
        return sum(ok is True for _, ok, _ in entry[1])

    def failed(entry):
        return sum(ok is False for _, ok, _ in entry[1])

    def evidence(entry):
        return any(ok is True and c != "price" for c, ok, _ in entry[1])

    # A price alone proves nothing, unless price is all the item asks.
    price_only = not (CHECKS["item"] == item["item"]).any()
    good = [e for e in scored if not failed(e) and (price_only or evidence(e))]

    def price(entry):
        value = float(pd.to_numeric(entry[0]["Price_Min"], errors="coerce"))
        return value if value == value else float("inf")

    def size(entry):
        """First measured value: the smallest that passes fits best."""
        shown = next((s for c, ok, s in entry[1] if c != "price" and ok is True and s), "0")
        return float(shown.split()[0])

    # Most checks passed, then the cheapest (no price last), then the smallest.
    good.sort(key=lambda e: (-passed(e), price(e), size(e)))

    # A product far over the price is not "near", whatever its specs.
    def far_over(entry):
        return price(entry) != float("inf") and price(entry) > item["price"] * 1.2

    bad = sorted(
        (e for e in scored if failed(e)),
        key=lambda e: (far_over(e), failed(e), -passed(e)),
    )
    return good, (bad[0] if bad else None)


def describe(results, en=False):
    labels = LABELS_EN if en else LABELS

    def names(wanted):
        return ", ".join(
            labels[c] + (f" {shown}" if wanted is False and shown else "")
            for c, ok, shown in results if ok is wanted
        )

    score = f"{sum(ok is True for _, ok, _ in results)}/{len(results)}"
    parts = [f"passes {score} {CHECKED[True]}" if en else f"ผ่าน {score} {CHECKED[False]}"]
    if names(False):
        failing = names(False).replace("ต้อง ≥", "needs ≥") if en else names(False)
        parts.append(f"{'fails' if en else 'ไม่ผ่าน'}: {failing}")
    if names(None):
        parts.append(f"{'not stated' if en else 'ไม่ยืนยัน'}: {names(None)}")
    return "; ".join(parts)
