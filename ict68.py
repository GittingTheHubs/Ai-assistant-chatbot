"""
ict68.py
--------
ICT68 Assistant: answers questions about the DE Ministry's
"เกณฑ์ราคากลางและคุณลักษณะพื้นฐานการจัดหาอุปกรณ์และระบบคอมพิวเตอร์
ฉบับเดือนธันวาคม 2568" and points to MON products that meet an item.

Deterministic on purpose, like the comparison engine: the answer is
built in Python from two CSV files, so the LLM cannot invent a price
or a spec.

    data/ict68/ict68_items.csv        70 items: price + minimum specs
<<<<<<< HEAD
    data/ict68/ict68_product_map.csv  item -> MON product title,
                                      only where it is confirmed
=======
    data/ict68/ict68_items_en.csv     our English translation of the same
    data/ict68/ict68_checks.csv       minimums ict68_specs.py can check
    data/ict68/ict68_product_map.csv  item -> MON product title,
                                      likely matches, not yet
                                      verified by MON sales
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23

shortcut: ict68_items.csv was transcribed by hand from the PDF in
data/ict68/, re-transcribe (or add a PDF parser) when the next
edition comes out.
"""

import os
import re
from typing import List, Optional

import pandas as pd

<<<<<<< HEAD

HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS_CSV = os.path.join(HERE, "data", "ict68", "ict68_items.csv")
=======
import ict68_specs


HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS_CSV = os.path.join(HERE, "data", "ict68", "ict68_items.csv")
ITEMS_EN_CSV = os.path.join(HERE, "data", "ict68", "ict68_items_en.csv")
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
MAP_CSV = os.path.join(HERE, "data", "ict68", "ict68_product_map.csv")

ITEMS = pd.read_csv(ITEMS_CSV, encoding="utf-8").to_dict("records")
BY_NO = {item["item"]: item for item in ITEMS}
<<<<<<< HEAD
=======
BY_NO_EN = {
    item["item"]: item
    for item in pd.read_csv(ITEMS_EN_CSV, encoding="utf-8").to_dict("records")
}
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
PRODUCT_MAP = pd.read_csv(MAP_CSV, encoding="utf-8")

SOURCE = (
    "เกณฑ์ราคากลางและคุณลักษณะพื้นฐานการจัดหาอุปกรณ์และระบบคอมพิวเตอร์ "
    "ฉบับเดือนธันวาคม 2568 (กระทรวงดิจิทัลเพื่อเศรษฐกิจและสังคม)"
)

<<<<<<< HEAD
=======
SOURCE_EN = (
    "Reference Prices and Basic Specifications for Computer Equipment and Systems, "
    "December 2568 (2025) edition, Ministry of Digital Economy and Society"
)

DISCLAIMER_EN = (
    f"_Source: {SOURCE_EN}, announced 1 Dec 2568. Reference prices include 7% VAT, delivery, "
    "installation and at least 1 year of warranty. Specifications are shortened minimums in an "
    "unofficial translation: the Thai document prevails. Check the original and our sales "
    "team before using them in a TOR._"
)

CONTACT_EN = (
    "Contact our sales team for a matching product: Line @monsteronline, "
    "Tel 02-026-6664, sales@mon.co.th"
)

>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
DISCLAIMER = (
    f"_อ้างอิง: {SOURCE} ประกาศ 1 ธ.ค. 2568 ราคากลางรวม VAT 7% "
    "ค่าขนส่งและติดตั้ง และรับประกันอย่างน้อย 1 ปี สเปคที่แสดงเป็น"
    "คุณลักษณะขั้นต่ำแบบย่อ กรุณาตรวจกับเอกสารฉบับจริงและฝ่ายขาย"
    "ก่อนนำไปใช้ใน TOR_"
)

CONTACT = (
    "ติดต่อฝ่ายขายเพื่อเสนอสินค้าที่เข้าเกณฑ์: Line @monsteronline, "
    "โทร 02-026-6664, sales@mon.co.th"
)


# ============================================================
# INTENT
# ============================================================

INTENT = re.compile(
    r"ict\s*-?\s*6\d"
<<<<<<< HEAD
    r"|ราคากลาง|คุณลักษณะพื้นฐาน|งบราชการ|ราชการ|ภาครัฐ|หน่วยงานรัฐ"
    r"|\btor\b|กระทรวงดิจิทัล|กระทรวง\s*de\b"
    r"|(?:spec|สเปค|สเปก|เกณฑ์|ตาม|เข้า)\s*ict"
=======
    r"|ราคากลาง|คุณลักษณะพื้นฐาน|งบราชการ|(?:สเปค|สเปก)ราชการ"
    r"|(?<![a-z])tor(?![a-z])|กระทรวงดิจิทัล|กระทรวง\s*de(?![a-z])"
    r"|(?:spec|สเปค|สเปก|เกณฑ์|ตาม|เข้า)\s*ict|ict\s*แบบ"
    r"|government\s+(?:price|spec|procurement)"
    r"|(?:reference|median)\s+price"
)

# Only a criteria question when it also names equipment:
# "มีส่วนลดสำหรับหน่วยงานรัฐไหม" is not one.
GOVERNMENT = re.compile(
    r"ราชการ|ภาครัฐ|หน่วยงานรัฐ|(?<![a-z])government(?![a-z])|public sector"
)

# "ข้อ 24", "แบบที่ 2", "งบ 20,000", "1.5 kVA": narrows the last answer.
REFINEMENT = re.compile(
    r"ข้อ(?:ที่)?\s*\d|แบบ(?:ที่)?\s*\d|งบ[^\d]{0,12}\d"
    r"|\d\s*(?:kva|va|u|นิ้ว|ช่อง|หน้า|inch|ports?)(?![a-z])"
    r"|(?<![a-z])(?:item|type|tier)\s*\d|(?<![a-z])(?:budget|under|below)[^\d]{0,12}\d"
)

PRODUCT_CHECK = re.compile(
    r"(?:เข้า|ตรง|ผ่าน|ตาม)\s*(?:เกณฑ์|สเปค|สเปก|ict)"
    r"|(?<![a-z])(?:meet|meets|pass|passes|comply|complies|compliant|qualify|qualifies)(?![a-z])"
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
)


def is_ict68_query(question: str) -> bool:
<<<<<<< HEAD
    return bool(INTENT.search(question.lower()))
=======
    q = question.lower()
    return bool(
        INTENT.search(q)
        or (GOVERNMENT.search(q) and _group(q) is not None)
    )


def with_context(question: str, memory: List[dict]) -> Optional[str]:
    """
    The question to answer from the criteria, or None when this turn is
    not about ICT68. A refinement is joined to the questions it narrows.
    """
    if is_ict68_query(question):
        return question

    q = question.lower()

    # Naming equipment again without ราคากลาง/ICT68 is a catalog question.
    if not REFINEMENT.search(q) or _group(q) is not None:
        return None

    parts = [question]
    explicit = re.search(r"ข้อ(?:ที่)?\s*\d|(?<![a-z])item\s*\d", q)
    for turn in reversed(memory or []):
        previous = turn.get("assistant", "")
        if DISCLAIMER not in previous and DISCLAIMER_EN not in previous:
            return None
        # Newest text first, so its tier, size and budget win.
        parts.append(turn["user"])
        if explicit:
            return question
        if is_ict68_query(turn["user"]):
            return " ".join(parts)
    return None
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23


# ============================================================
# ITEM DETECTION
# ============================================================

<<<<<<< HEAD
=======
# "ups สำหรับ server" is about the UPS.
PURPOSE = re.compile(r"สำหรับ|เพื่อ|ใช้กับ|(?<![a-z])for(?![a-z])")

# ASCII lookarounds instead of \b: Thai letters are \w, so \b would
# miss "ราคากลางups".
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
# First match wins, so the specific groups come before the
# generic ones ("multifunction" before "printer", "load balancer"
# and "OS" before "server").
GROUPS = [
<<<<<<< HEAD
    (r"load\s*balanc|กระจายการทำงาน", [38]),
    (r"co-?location|เช่าพื้นที่", [64]),
    (r"ระบบปฏิบัติการ|\bos\b", [65, 66]),
    (r"แอนตี้ไวรัส|anti-?virus|ไวรัส", [70]),
    (r"e-?mail|อีเมล|spam|สแปม", [28]),
    (r"โปรแกรม\S*สำนักงาน|office\s*(?:suite|software|365)|microsoft office|\bword\b|excel", [67, 68, 69]),
    (r"multi\s*-?function|มัลติฟังก์ชั่?น", [48, 49, 50]),
    (r"all\s*-?in\s*-?one|\baio\b|ออลอินวัน", [7, 8]),
    (r"แท็บเล็ต|แท็ปเล็ต|tablet|ipad", [14, 15]),
    (r"โน้?๊?ตบุ๊[กค]|โน๊ตบุ๊[กค]|notebook|laptop|แล็?ปท็อป|chromebook", [9, 10, 11, 12, 13]),
    (r"แม่ข่าย|server|เซิร์ฟเวอร์", [1, 2, 3]),
    (r"\bnas\b", [16]),
    (r"\bsan\b", [17]),
    (r"\blog\b|ล็อก|log\s*file", [18, 19, 20, 21, 22, 23]),
    (r"firewall|ไฟร์วอลล์|ngfw", [24, 25]),
    (r"\bips\b|intrusion|บุกรุก", [26, 27]),
    (r"rack|ตู้", [29, 30]),
    (r"\bl3\b|layer\s*3", [34]),
    (r"switch|สวิตช์|สวิทช์", [31, 32, 33, 34]),
    (r"access\s*point|\bap\b|wi-?fi|ไวไฟ|ไร้สาย", [35, 36]),
    (r"router|เราเตอร์", [37]),
    (r"dot\s*-?matrix|ดอทเมทริกซ์|แคร่", [39, 40]),
    (r"\b3d\b|3\s*มิติ", [51]),
    (r"thermal|ความร้อน|บาร์โค้ด|barcode|label|ฉลาก", [52]),
    (r"ink\s*-?tank|อิงค์แทงค์|ฉีดหมึก", [41, 48]),
    (r"เลเซอร์|laser|\bled\b|\ba3\b", [42, 43, 44, 45, 46, 47]),
    (r"printer|ปริ้น|พริ้น|เครื่องพิมพ์", list(range(39, 53))),
    (r"สแกน|scanner", [53, 54, 55]),
    (r"smart\s*card|เครื่องอ่านบัตร|บัตรประชาชน", [56]),
    (r"\bups\b|สำรองไฟ", [59, 60, 61, 62, 63]),
    (r"คอมพิวเตอร์|คอม|\bpc\b|desktop", [4, 5, 6]),
    (r"จอ|monitor", [57, 58]),
=======
    (r"windows\s*server", [66]),
    (r"จอ\s*(?:แสดง)?(?:ภาพ)?\s*(?:คอม|pc)", [57, 58]),
    (r"load\s*balanc|กระจายการทำงาน", [38]),
    (r"co-?location|เช่าพื้นที่", [64]),
    (r"ระบบปฏิบัติการ|operating\s*system|(?<![a-z0-9])os(?![a-z0-9])", [65, 66]),
    (r"แอนตี้ไวรัส|anti-?virus|ไวรัส", [70]),
    (r"e-?mail|อีเมล|spam|สแปม", [28]),
    (r"โปรแกรม\S*สำนักงาน|office\s*(?:suite|software|365)|microsoft office|(?<![a-z0-9])word(?![a-z0-9])|excel", [67, 68, 69]),
    (r"multi\s*-?function|มัลติฟังก์ชั่?น", [48, 49, 50]),
    (r"all\s*-?in\s*-?one|(?<![a-z0-9])aio(?![a-z0-9])|ออลอินวัน", [7, 8]),
    (r"แท็บเล็ต|แท็ปเล็ต|tablet|ipad", [14, 15]),
    (r"โน้?๊?ตบุ๊[กค]|โน๊ตบุ๊[กค]|notebook|laptop|แล็?ปท็อป|chromebook", [9, 10, 11, 12, 13]),
    (r"แม่ข่าย|server|เซิร์ฟเวอร์", [1, 2, 3]),
    (r"(?<![a-z0-9])nas(?![a-z0-9])", [16]),
    (r"(?<![a-z0-9])san(?![a-z0-9])", [17]),
    (r"(?<![a-z0-9])log(?![a-z0-9])|ล็อก|log\s*file", [18, 19, 20, 21, 22, 23]),
    (r"firewall|ไฟร์วอลล์|ngfw", [24, 25]),
    (r"(?<![a-z0-9])ips(?![a-z0-9])|intrusion|บุกรุก", [26, 27]),
    (r"rack|cabinet|ตู้", [29, 30]),
    (r"(?<![a-z0-9])l3(?![a-z0-9])|layer\s*3", [34]),
    (r"switch|สวิตช์|สวิทช์", [31, 32, 33, 34]),
    (r"access\s*point|(?<![a-z0-9])ap(?![a-z0-9])|wi-?fi|ไวไฟ|ไร้สาย", [35, 36]),
    (r"router|เราเตอร์", [37]),
    (r"dot\s*-?matrix|ดอทเมทริกซ์|แคร่", [39, 40]),
    (r"(?<![a-z0-9])3d(?![a-z0-9])|3\s*มิติ", [51]),
    (r"thermal|ความร้อน|บาร์โค้ด|barcode|label|ฉลาก", [52]),
    (r"ink\s*-?tank|อิงค์แทงค์|ฉีดหมึก", [41, 48]),
    (r"เลเซอร์|laser|(?<![a-z0-9])led(?![a-z0-9])|(?<![a-z0-9])a3(?![a-z0-9])", [42, 43, 44, 45, 46, 47]),
    (r"printer|ปริ้น|พริ้น|เครื่องพิมพ์", list(range(39, 53))),
    (r"สแกน|scanner", [53, 54, 55]),
    (r"smart\s*card|เครื่องอ่านบัตร|บัตรประชาชน", [56]),
    (r"(?<![a-z0-9])ups(?![a-z0-9])|สำรองไฟ", [59, 60, 61, 62, 63]),
    (r"คอมพิวเตอร์|คอม|computer|(?<![a-z0-9])pc(?![a-z0-9])|desktop", [4, 5, 6]),
    (r"จอ|monitor", [57, 58]),
    (r"windows", [65, 66]),
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
]

# Words in the question -> text that must appear in the item name.
USAGE = [
    (r"สำนักงาน|office|เอกสาร", "สำนักงาน"),
<<<<<<< HEAD
    (r"ประมวลผล|กราฟิก|ตัดต่อ|render|วิศว", "ประมวลผล"),
    (r"\bai\b|ปัญญาประดิษฐ์", "ปัญญาประดิษฐ์"),
=======
    (r"ประมวลผล|กราฟิก|ตัดต่อ|render|วิศว|processing|graphics|engineering", "ประมวลผล"),
    (r"(?<![a-z0-9])ai(?![a-z0-9])|ปัญญาประดิษฐ์", "ปัญญาประดิษฐ์"),
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    (r"เว็บ|browser|chromebook|ออนไลน์", "เว็บเบราว์เซอร์"),
    (r"cloud|คลาวด์|เช่า|รายเดือน", "Cloud"),
    (r"appliance|อุปกรณ์จัดเก็บ", "อุปกรณ์จัดเก็บ"),
    # Thai tone marks are not \w, so "สี่" (four) would pass \bสี\b.
    (r"สี(?![ก-๙])|colou?r", " สี "),
<<<<<<< HEAD
    (r"ขาวดำ|mono", "ขาวดำ"),
=======
    (r"ขาวดำ|mono|black and white", "ขาวดำ"),
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    (r"แม่ข่าย|server", "แม่ข่าย"),
]

THAI_UNITS = {"k": 1e3, "พัน": 1e3, "หมื่น": 1e4, "แสน": 1e5, "ล้าน": 1e6}


def _narrow(items: List[dict], keep) -> List[dict]:
    """Apply a filter only if something survives it."""
    kept = [item for item in items if keep(item)]
    return kept or items


<<<<<<< HEAD
def find_items(question: str) -> List[dict]:
=======
def _group(q: str) -> Optional[List[int]]:
    for text in (PURPOSE.split(q)[0], q):
        for pattern, numbers in GROUPS:
            if re.search(pattern, text):
                return numbers
    return None


def _budget(q: str) -> Optional[float]:
    match = re.search(
        r"(?:งบ|(?<![a-z])(?:budget|under|below))[^\d]{0,12}(\d[\d,]*(?:\.\d+)?)\s*(k|พัน|หมื่น|แสน|ล้าน)?", q
    )
    if not match:
        return None
    return float(match.group(1).replace(",", "")) * THAI_UNITS.get(
        match.group(2) or "", 1
    )


def find_items(question: str, use_budget: bool = True) -> List[dict]:
    """Matching items. [] when nothing matches or nothing fits the budget."""
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    q = question.lower()

    explicit = re.search(r"ข้อ(?:ที่)?\s*(\d{1,2})\b|item\s*(\d{1,2})\b", q)
    if explicit:
        number = int(explicit.group(1) or explicit.group(2))
        if number in BY_NO:
            return [BY_NO[number]]

<<<<<<< HEAD
    numbers = next(
        (nums for pattern, nums in GROUPS if re.search(pattern, q)),
        None,
    )
=======
    numbers = _group(q)
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    if numbers is None:
        return []

    items = [BY_NO[n] for n in numbers]

    for pattern, needle in USAGE:
        if re.search(pattern, q):
            items = _narrow(items, lambda i, n=needle: n in f" {i['name']} ")

<<<<<<< HEAD
    tier = re.search(r"(?:แบบที่|แบบ|type|tier|ict)\s*([1-3])\b", q)
    if tier:
        items = _narrow(items, lambda i: f"แบบที่ {tier.group(1)}" in i["name"])

    size = re.search(r"(\d+(?:\.\d+)?)\s*(kva|va|u\b|นิ้ว|ช่อง|หน้า)", q)
    if size:
        token = (size.group(1) + size.group(2)).replace(" ", "")
=======
    tier = re.search(r"(?:แบบที่|แบบ|type|tier|ict)\s*([1-3])(?!\d)", q)
    if tier:
        items = _narrow(items, lambda i: f"แบบที่ {tier.group(1)}" in i["name"])

    size = re.search(r"(\d+(?:\.\d+)?)[\s-]*(kva|va|u(?![a-z])|นิ้ว|ช่อง|หน้า|inch|ports?)", q)
    if size:
        unit = {"inch": "นิ้ว", "port": "ช่อง", "ports": "ช่อง"}.get(size.group(2), size.group(2))
        token = size.group(1) + unit
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
        items = _narrow(
            items,
            lambda i: token in i["name"].lower().replace(" ", ""),
        )

<<<<<<< HEAD
    budget = re.search(r"งบ[^\d]{0,12}([\d,]+(?:\.\d+)?)\s*(k|พัน|หมื่น|แสน|ล้าน)?", q)
    if budget:
        amount = float(budget.group(1).replace(",", ""))
        amount *= THAI_UNITS.get(budget.group(2) or "", 1)
        items = _narrow(items, lambda i: i["price"] <= amount)
=======
    budget = _budget(q)
    if use_budget and budget is not None:
        items = [i for i in items if i["price"] <= budget]
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23

    return items


<<<<<<< HEAD
=======
def _mapped(catalog: pd.DataFrame) -> pd.DataFrame:
    """The mapped products that are in the catalog."""
    return PRODUCT_MAP[PRODUCT_MAP["title"].isin(catalog["Title"])]


>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
def items_for_product(title: str) -> List[dict]:
    rows = PRODUCT_MAP[PRODUCT_MAP["title"] == title]
    return [BY_NO[n] for n in rows["item"]]


# ============================================================
# FORMATTING
# ============================================================

<<<<<<< HEAD
def _price(item: dict) -> str:
    return f"{item['price']:,} {item['unit']}"


def _products(item: dict, catalog: pd.DataFrame) -> List[str]:
    lines = []
    for _, mapped in PRODUCT_MAP[PRODUCT_MAP["item"] == item["item"]].iterrows():
        row = catalog[catalog["Title"] == mapped["title"]]
        if row.empty:
            continue
        row = row.iloc[0]
        lines.append(
            f"- [{row['Title']}]({row['URL']}) ราคา {row['Price_Display']} "
            f"({mapped['basis']})"
=======
def is_english(question: str) -> bool:
    return not re.search(r"[ก-๙]", question)


UNITS_EN = {
    "บาท": "THB",
    "บาท/เดือน": "THB/month",
    "บาท/ชุด": "THB/set",
    "บาท/ปี/เครื่อง": "THB/year/device",
}


def _price(item: dict, en: bool = False) -> str:
    return f"{item['price']:,} {UNITS_EN[item['unit']] if en else item['unit']}"


def _name(item: dict, en: bool) -> str:
    return BY_NO_EN[item["item"]]["name"] if en else item["name"]


def _link(row, en: bool) -> str:
    shown = row["Price_Display"]
    if en:
        shown = shown.split(" / ")[-1]
    return f"[{row['Title']}]({row['URL']}) {'price' if en else 'ราคา'} {shown}"


def _products(item: dict, catalog: pd.DataFrame, en: bool) -> List[str]:
    lines = []
    live = _mapped(catalog)
    for _, mapped in live[live["item"] == item["item"]].iterrows():
        row = catalog[catalog["Title"] == mapped["title"]].iloc[0]
        lines.append(f"- {_link(row, en)} ({mapped['basis_en' if en else 'basis']})")
    return lines


def _checked_products(item: dict, catalog: pd.DataFrame, en: bool) -> List[str]:
    """Up to three products whose page shows nothing below the minimum."""
    mapped = set(_mapped(catalog)[_mapped(catalog)["item"] == item["item"]]["title"])
    good, near = ict68_specs.candidates(item, catalog)
    lines = [
        f"- {_link(row, en)} ({ict68_specs.describe(results, en)})"
        for row, results in good
        if row["Title"] not in mapped
    ][:3]
    if not lines and not mapped and near:
        row, results = near
        lines.append(
            (
                "- No product on the website passes this item. The nearest is "
                if en
                else "- ยังไม่พบสินค้าบนเว็บที่ผ่านข้อนี้ ใกล้ที่สุดคือ "
            )
            + f"{_link(row, en)} ({ict68_specs.describe(results, en)})"
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
        )
    return lines


<<<<<<< HEAD
def _item_block(item: dict, catalog: pd.DataFrame) -> str:
    specs = "\n".join(f"- {s.strip()}" for s in item["specs"].split(" | "))
    products = _products(item, catalog)
    product_text = (
        "\n".join(products)
        if products
        else "- ยังไม่มีสินค้าในระบบที่ยืนยันว่าเข้าเกณฑ์ข้อนี้ " + CONTACT
    )
=======
# Note under item 69 of the criteria.
OFFICE_NOTE = (
    "**หมายเหตุของเกณฑ์:** ให้พิจารณาโปรแกรมทางเลือก Open Source หรือบริการบน Cloud ก่อน "
    "หากจะจัดหาชุดโปรแกรมสำนักงานที่มีลิขสิทธิ์ ต้องระบุเหตุผลอันสมควรและเพียงพอ\n\n"
    "ราคากลางเป็นราคาต่อชุด ส่วน Microsoft 365, Office 365, Google Workspace, Zoho และ Lark "
    "เป็นการเช่าใช้ ระบบจึงไม่ตัดสินราคาของกลุ่มนี้"
)
OFFICE_NOTE_EN = (
    "**Note in the criteria:** consider alternative, Open Source or Cloud programs first. "
    "Buying a licensed office suite needs a reasonable and sufficient justification.\n\n"
    "The reference price is per set. Microsoft 365, Office 365, Google Workspace, Zoho and "
    "Lark are subscriptions, so their price is not judged."
)


def _item_block(item: dict, catalog: pd.DataFrame, en: bool) -> str:
    source = BY_NO_EN[item["item"]] if en else item
    specs = "\n".join(f"- {s.strip()}" for s in source["specs"].split(" | "))
    products = _products(item, catalog, en) + _checked_products(item, catalog, en)
    office = item["item"] in (67, 68, 69)
    if en:
        return (
            f"### Item {item['item']}: {_name(item, en)}\n"
            f"**Reference price:** {_price(item, en)}\n\n"
            f"**Minimum specification:**\n{specs}\n\n"
            "**Related MON products (specs to be confirmed by sales):**\n"
            + ("\n".join(products) or f"- No product on the website matches this item yet. {CONTACT_EN}")
            + (f"\n\n{OFFICE_NOTE_EN}" if office else "")
        )
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    return (
        f"### ข้อ {item['item']}: {item['name']}\n"
        f"**ราคากลาง:** {_price(item)}\n\n"
        f"**คุณลักษณะพื้นฐาน (ขั้นต่ำ):**\n{specs}\n\n"
<<<<<<< HEAD
        f"**สินค้า MON ที่ตรงเกณฑ์ข้อนี้:**\n{product_text}"
    )


def _item_line(item: dict) -> str:
    mapped = (PRODUCT_MAP["item"] == item["item"]).sum()
    note = f" (มีสินค้า MON {mapped} รุ่น)" if mapped else ""
    return f"- ข้อ {item['item']}: {item['name']} ราคากลาง {_price(item)}{note}"


def _overview() -> str:
    mapped = sorted(set(PRODUCT_MAP["item"]))
=======
        "**สินค้า MON ที่เกี่ยวข้อง (รอฝ่ายขายยืนยันสเปค):**\n"
        + ("\n".join(products) or "- ยังไม่มีสินค้าบนเว็บที่จับคู่กับข้อนี้ " + CONTACT)
        + (f"\n\n{OFFICE_NOTE}" if office else "")
    )


def _item_line(item: dict, catalog: pd.DataFrame, en: bool) -> str:
    mapped = (_mapped(catalog)["item"] == item["item"]).sum()
    if en:
        note = f" ({mapped} likely MON products)" if mapped else ""
        return f"- Item {item['item']}: {_name(item, en)}, reference price {_price(item, en)}{note}"
    note = f" (มีสินค้า MON ที่น่าจะเข้าเกณฑ์ {mapped} รุ่น)" if mapped else ""
    return f"- ข้อ {item['item']}: {item['name']} ราคากลาง {_price(item)}{note}"


def _overview(catalog: pd.DataFrame, en: bool) -> str:
    mapped = ", ".join(str(n) for n in sorted(set(_mapped(catalog)["item"])))
    if en:
        return (
            f"**{SOURCE_EN}** has {len(ITEMS)} items: servers, computers, notebooks, tablets, "
            "storage, log systems, firewall, IPS, e-mail security, switches, access points, "
            "routers, printers, scanners, monitors, UPS and software.\n\n"
            "You can ask: \"ICT68 office notebook\", \"ICT68 log type 2\", "
            "\"ICT68 UPS 1.5 kVA\" or \"ICT68 item 24\"\n\n"
            f"Items with likely MON products: {mapped}"
        )
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    return (
        f"**{SOURCE}** มีทั้งหมด {len(ITEMS)} รายการ ครอบคลุมเครื่องแม่ข่าย, "
        "คอมพิวเตอร์/โน้ตบุ๊ก/แท็บเล็ต, Storage, ระบบจัดเก็บ Log, Firewall, IPS, "
        "e-Mail Security, Switch, Access Point, Router, เครื่องพิมพ์, สแกนเนอร์, "
        "จอ, UPS และซอฟต์แวร์\n\n"
<<<<<<< HEAD
        "ถามได้เช่น \"โน้ตบุ๊กสำนักงานตามเกณฑ์ ICT68\", \"Log ICT แบบที่ 2\", "
        "\"UPS 1.5 kVA ราคากลางเท่าไหร่\" หรือ \"ข้อ 24\"\n\n"
        f"ข้อที่ MON มีสินค้ายืนยันว่าเข้าเกณฑ์: "
        f"{', '.join(str(n) for n in mapped)}"
    )


=======
        "ถามได้เช่น \"โน้ตบุ๊กสำนักงานตามเกณฑ์ ICT68\", \"ราคากลาง Log แบบที่ 2\", "
        "\"UPS 1.5 kVA ราคากลางเท่าไหร่\" หรือ \"ราคากลางข้อ 24\"\n\n"
        f"ข้อที่ MON มีสินค้าที่น่าจะเข้าเกณฑ์: {mapped}"
    )


def _check_product(title: str, catalog: pd.DataFrame, en: bool) -> str:
    """Check one product against every item it could be bought under."""
    rows = catalog[catalog["Title"] == title]
    kind = None if rows.empty else ict68_specs.kind_of(rows.iloc[0])
    if kind is None:
        return (
            f"We cannot confirm which item of the Dec 2568 edition **{title}** falls under. {CONTACT_EN}"
            if en
            else f"ยังไม่มีข้อมูลยืนยันว่า **{title}** เข้าเกณฑ์ข้อใด"
            f"ในฉบับ ธ.ค. 2568 {CONTACT}"
        )
    row = rows.iloc[0]
    lines = []
    for number in ict68_specs.items_of_kind(kind):
        item = BY_NO[number]
        results = ict68_specs.evaluate(row, item)
        failed = any(ok is False for _, ok, _ in results)
        if en:
            verdict = "fails" if failed else "not fully confirmed"
            head = f"- Item {number}: {_name(item, en)}, reference price {_price(item, en)}"
        else:
            verdict = "ไม่ผ่าน" if failed else "ยังยืนยันไม่ได้ครบ"
            head = f"- ข้อ {number}: {item['name']} ราคากลาง {_price(item)}"
        lines.append(f"{head} **{verdict}** ({ict68_specs.describe(results, en)})")
    return (
        (
            f"Website data of {_link(row, en)} against the criteria:\n"
            if en
            else f"ตรวจ {_link(row, en)} จากข้อมูลบนเว็บเทียบกับเกณฑ์:\n"
        )
        + "\n".join(lines)
        + f"\n\n{CONTACT_EN if en else CONTACT}"
    )


CHECK_NOTE = (
    "_ผลตรวจอ่านจากหน้าสินค้าเท่าที่ระบุไว้ ไม่ครบทุกบรรทัดของเกณฑ์ "
    "\"ไม่ยืนยัน\" คือหน้าเว็บไม่บอก และนับราคาว่าผ่านเมื่อบวก VAT 7% แล้วยังไม่เกิน_"
)
CHECK_NOTE_EN = (
    "_The check reads what the product page states and does not cover every line of the "
    "criteria. \"Not stated\" means the page does not say. A price passes only if it stays "
    "within the limit after adding 7% VAT._"
)


def _finish(body: str, en: bool) -> str:
    """Every answer carries a link and the disclaimer."""
    if ict68_specs.CHECKED[en] in body:
        body += f"\n\n{CHECK_NOTE_EN if en else CHECK_NOTE}"
    if "https://mon.co.th" not in body:
        body += "\n\n" + ("All products" if en else "ดูสินค้าทั้งหมด") + ": https://mon.co.th"
    return f"{body}\n\n{DISCLAIMER_EN if en else DISCLAIMER}"


>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
def answer(
    question: str,
    catalog: pd.DataFrame,
    product_title: Optional[str] = None,
) -> str:
    """Build the full ICT68 answer. Always ends with the disclaimer."""

<<<<<<< HEAD
=======
    en = is_english(question)

>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    # main.resolve_product misses short model names ("SRAN NG100"),
    # so also look for the model part of every mapped title.
    if not product_title:
        q = question.lower()
        product_title = next(
<<<<<<< HEAD
            (t for t in PRODUCT_MAP["title"] if t.split(" - ")[0].lower() in q),
=======
            (t for t in _mapped(catalog)["title"] if t.split(" - ")[0].lower() in q),
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
            None,
        )

    if product_title:
        items = items_for_product(product_title)
        if items:
            body = (
<<<<<<< HEAD
                f"**{product_title}** ตรงกับเกณฑ์ "
                + ", ".join(f"ข้อ {i['item']}" for i in items)
                + "\n\n"
                + "\n\n".join(_item_block(i, catalog) for i in items)
            )
        else:
            body = (
                f"ยังไม่มีข้อมูลยืนยันว่า **{product_title}** เข้าเกณฑ์ข้อใด"
                f"ในฉบับ ธ.ค. 2568 {CONTACT}"
            )
        return f"{body}\n\n{DISCLAIMER}"

    items = find_items(question)

    if not items:
        body = _overview()
    elif len(items) <= 2:
        body = "\n\n".join(_item_block(i, catalog) for i in items)
    else:
        body = (
            f"เกณฑ์ที่เกี่ยวข้องมี {len(items)} ข้อ:\n"
            + "\n".join(_item_line(i) for i in items)
            + "\n\nระบุแบบที่ ขนาด การใช้งาน หรืองบประมาณ "
            "(เช่น \"แบบที่ 2\" หรือ \"งบ 20,000\") เพื่อดูสเปคขั้นต่ำเต็ม"
        )

    return f"{body}\n\n{DISCLAIMER}"
=======
                (
                    f"**{product_title}** likely falls under (specs to be confirmed by sales): "
                    + ", ".join(f"item {i['item']}" for i in items)
                    if en
                    else f"**{product_title}** น่าจะเข้าเกณฑ์ (รอฝ่ายขายยืนยันสเปค) "
                    + ", ".join(f"ข้อ {i['item']}" for i in items)
                )
                + "\n\n"
                + "\n\n".join(_item_block(i, catalog, en) for i in items)
            )
        else:
            body = _check_product(product_title, catalog, en)
        return _finish(body, en)

    items = find_items(question)

    budget = _budget(question.lower())
    over_budget = (
        find_items(question, use_budget=False)
        if not items and budget is not None
        else []
    )

    if over_budget:
        cheapest = min(over_budget, key=lambda i: i["price"])
        body = (
            f"No item has a reference price within {budget:,.0f} THB. The lowest in this group is:\n"
            if en
            else f"ไม่มีข้อเกณฑ์ที่ราคากลางไม่เกิน {budget:,.0f} บาท "
            "ราคาต่ำสุดในหมวดนี้คือ:\n"
        ) + _item_line(cheapest, catalog, en)
    elif not items:
        body = _overview(catalog, en)
    elif len(items) <= 2:
        body = "\n\n".join(_item_block(i, catalog, en) for i in items)
    else:
        lines = "\n".join(_item_line(i, catalog, en) for i in items)
        body = (
            f"{len(items)} related items:\n{lines}\n\n"
            "Add the type, size, use or budget (such as \"type 2\" or \"budget 20,000\") "
            "to see the full minimum specification."
            if en
            else f"เกณฑ์ที่เกี่ยวข้องมี {len(items)} ข้อ:\n{lines}\n\n"
            "ระบุแบบที่ ขนาด การใช้งาน หรืองบประมาณ "
            "(เช่น \"แบบที่ 2\" หรือ \"งบ 20,000\") เพื่อดูสเปคขั้นต่ำเต็ม"
        )

    return _finish(body, en)
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
