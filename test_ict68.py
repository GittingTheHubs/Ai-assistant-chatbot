"""
test_ict68.py
-------------
Offline tests for the ICT68 engine (ict68.py + its route in main.py).
Reuses test_recommend's Ollama stubs, so no model is needed.

Run:
    python test_ict68.py
"""

<<<<<<< HEAD
=======
import re
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
import sys

from test_recommend import bot, check, section, FAILURES  # installs stubs
import test_recommend
import ict68


def ask(question, memory=None):
    answer, _, _, kind = bot.process_question(
        question, None, None, memory or [], False
    )
    return answer, kind


<<<<<<< HEAD
=======
class Session:
    """Several turns through the real router, like chat_app.py."""

    def __init__(self, product=None):
        self.product, self.category, self.memory = product, None, []

    def ask(self, question):
        answer, self.product, self.category, kind = bot.process_question(
            question, self.product, self.category, self.memory, False
        )
        bot.add_memory(self.memory, question, answer, self.product)
        return answer, kind


>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
def nums(question):
    return [i["item"] for i in ict68.find_items(question)]


def test_data():
    section("ICT68 data matches the PDF")

    check(len(ict68.ITEMS) == 70, "70 items")
    check([i["item"] for i in ict68.ITEMS] == list(range(1, 71)), "items numbered 1..70")
    check(all(i["price"] > 0 for i in ict68.ITEMS), "every item has a price")
    check(all(str(i["specs"]).strip() for i in ict68.ITEMS), "every item has specs")

<<<<<<< HEAD
    # Every ราคากลาง, read a second time from the PDF headings.
=======
    # Every ราคากลาง, typed separately from ict68_items.csv.
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    pdf_prices = [
        130000, 330000, 780000, 20000, 24000, 34000, 20000, 26000, 19000, 24000,
        30000, 17000, 21000, 10000, 22000, 35000, 590000, 8000, 13000, 18000,
        50000, 400000, 850000, 220000, 1000000, 330000, 1400000, 350000, 18000, 22000,
        2400, 3500, 13000, 100000, 4000, 22000, 33000, 200000, 24000, 27000,
        4100, 3400, 8900, 16000, 12000, 25000, 53000, 8000, 11000, 16000,
        40000, 11000, 15000, 23000, 33000, 700, 3000, 4300, 2500, 6000,
        12000, 29000, 260000, 40000, 5500, 45500, 18500, 11000, 4500, 700,
    ]
    for n, price in enumerate(pdf_prices, 1):
        check(ict68.BY_NO[n]["price"] == price, f"item {n} price {price:,}")

    titles = set(bot.df["Title"])
    missing = set(ict68.PRODUCT_MAP["title"]) - titles
    check(not missing, f"every mapped product exists in the catalog {missing or ''}")

    for _, row in ict68.PRODUCT_MAP.iterrows():
        price = bot.df.loc[bot.df["Title"] == row["title"], "Price_num"].iloc[0]
        limit = ict68.BY_NO[row["item"]]["price"]
        check(price <= limit, f"{row['title']} ({price:,.0f}) within item {row['item']} ({limit:,})")


def test_intent():
    section("ICT68 intent")

    for q in [
        "โน้ตบุ๊กตามเกณฑ์ ICT68", "ราคากลาง firewall", "สเปคราชการ UPS",
        "ict 68 คืออะไร", "ต้องการจัดซื้อตาม spec ict", "หน่วยงานรัฐซื้อ switch",
    ]:
        check(ict68.is_ict68_query(q), f"ICT68: {q}")

    for q in [
        "zcrLog ICT1 ราคาเท่าไหร่", "Recommend me a laptop", "แนะนำ firewall",
        "Compare Safetica and Safetica Pro", "ราคา SRAN NG50",
<<<<<<< HEAD
=======
        "มีส่วนลดสำหรับหน่วยงานรัฐไหม", "แบบที่ 2", "งบ 20,000", "store policy",
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    ]:
        check(not ict68.is_ict68_query(q), f"not ICT68: {q}")


def test_item_detection():
    section("ICT68 item detection")

    cases = {
        "ข้อ 24": [24],
        "โน้ตบุ๊กสำนักงานตามเกณฑ์ ICT68": [9],
        "notebook ai ict68": [11],
        "โน้ตบุ๊ก office ตามเกณฑ์ ict68": [9],
        "Log ICT แบบที่ 2": [19, 22],
        "log cloud ราคากลาง": [18, 19, 20],
        "อุปกรณ์จัดเก็บ log แบบที่ 3 ราคากลาง": [23],
        "UPS 1.5 kVA ราคากลางเท่าไหร่": [60],
        "ราคากลาง firewall": [24, 25],
        "ราคากลางเครื่องพิมพ์เลเซอร์สี": [45, 46],
        "ราคากลาง multifunction สี": [50],
        "ราคากลาง ตู้ rack 42U": [30],
        "ราคากลางคอมพิวเตอร์ จอ 27 นิ้ว": [6],
        "ราคากลางจอ 23 นิ้ว": [57],
        "ราคากลาง os server": [66],
        "โปรแกรมสำนักงาน ราคากลาง": [67, 68, 69],
        "โน้ตบุ๊ก งบ 20,000 ict68": [9, 12],
<<<<<<< HEAD
=======
        "โน้ตบุ๊ก งบ 5,000 ict68": [],
        "ราคากลางups": [59, 60, 61, 62, 63],
        "ราคากลางnas": [16],
        "สเปคราชการ จัดเก็บlog": [18, 19, 20, 21, 22, 23],
        "ราคากลางเครื่องips": [26, 27],
        "ราคากลางจอคอมพิวเตอร์": [57, 58],
        "ราคากลางตู้ rack สำหรับ server": [29, 30],
        "ราคากลาง ups สำหรับ server": [59, 60, 61, 62, 63],
        "ราคากลาง windows server": [66],
        "ราคากลางโปรแกรม windows": [65, 66],
        "ราคากลางโน้ตบุ๊ก windows": [9, 10, 11, 12, 13],
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
        "ict68 คืออะไร": [],
    }
    for q, expected in cases.items():
        got = nums(q)
        check(got == expected, f"{q!r} -> {expected} (got {got})")


def test_answers():
    section("ICT68 answers through process_question")

    answer, kind = ask("Log ICT แบบที่ 1 ราคากลาง")
    check(kind == "ICT68 Engine", "routed to ICT68 Engine")
    check("ข้อ 18" in answer and "ข้อ 21" in answer, "shows both tier-1 log items")
    check("50,000 บาท" in answer and "8,000 บาท/เดือน" in answer, "exact ราคากลาง")
<<<<<<< HEAD
    for title in ["zcrLog ICT1 - Log พรบ. ICT 1", "SRAN NG50 - Log ICT 1", "NetEvid V110 ICT 1"]:
=======
    for title in ["zcrLog ICT1 - Log พรบ. ICT 1", "SRAN NG50 - Log ICT 1"]:
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
        check(title in answer, f"links {title}")
    check("https://mon.co.th/products/" in answer, "has a product link")
    check("ธันวาคม 2568" in answer, "has the disclaimer")

    answer, kind = ask("ราคากลาง firewall ict68 แบบที่ 1")
    check(kind == "ICT68 Engine", "firewall routed to ICT68 Engine")
    check("220,000 บาท" in answer, "firewall ราคากลาง")
<<<<<<< HEAD
    check("sales@mon.co.th" in answer, "no confirmed product -> sales contact")
=======

    answer, _ = ask("ราคากลาง NAS")
    check("sales@mon.co.th" in answer, "no product -> sales contact")
    check("https://mon.co.th" in answer, "no product -> still has a link")
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
    check("ธันวาคม 2568" in answer, "disclaimer on unmapped item")

    answer, kind = ask("SRAN NG100 เข้าเกณฑ์ ict68 ข้อไหน")
    check(kind == "ICT68 Engine", "product question routed to ICT68 Engine")
    check("ข้อ 22" in answer, "SRAN NG100 -> item 22")

    answer, _ = ask("ict68 คืออะไร")
    check("70 รายการ" in answer, "overview for a general question")

    answer, _ = ask("ราคากลางเครื่องพิมพ์")
    check("ระบุแบบที่" in answer, "many items -> short list with a hint")


<<<<<<< HEAD
if __name__ == "__main__":

    for test in [test_data, test_intent, test_item_detection, test_answers]:
=======
def row(**values):
    base = dict.fromkeys(bot.df.columns, "")
    return {**base, "Price_Min": "", "Price_Max": "", "Price_Display": "", **values}


def test_spec_readers():
    section("ICT68 spec readers")

    import ict68_specs as s

    def read(name, text, **extra):
        return s.READERS[name](row(Description=text, **extra))

    check(read("ram_gb", "RAM : 8GB (1x8GB) DDR4") == 8, "RAM size")
    check(read("ram_type", "RAM : 8GB DDR4\nGeForce 6GB GDDR6") == 4, "GDDR is not RAM")
    check(read("ram_gb", "RAM 8GB DDR4\nSupport up to 64GB DDR4") == 8, "supported maximum ignored")
    check(read("ram_gb", "On board memory : 8GB DDR5\nTotal System Memory : DDR5 16GB") == 16, "total memory wins")
    check(read("ram_type", "RAM DDR4 or RAM DDR5") is None, "conflict is unknown")
    check(read("ssd_gb", "HDD : M.2 256GB PCIe NVMe Class 35 Solid State Drive + 1TB 7200rpm Hard Disk") == 256, "SSD, not the HDD")
    check(read("ssd_gb", "1TB + 128GB SSD") == 128, "SSD next to an HDD")
    check(read("cache_mb", "Intel (12M Cache, up to 4.4 GHz, 12 cores)") == 12, "cache")
    check(read("boost_ghz", "2.0GHz up to 4.4GHz") == 4.4, "boost, not base")
    check(read("threads", "(6 Cores/18MB/12T/2.0GHz)") == 12, "threads")
    check(read("contrast", "Contrast Ratio 1000:01:00") == 1000, "contrast as Excel wrote it")
    check(read("ngfw_gbps", "IPS 4.5 Gbps\nNGFW 2.5 Gbps") == 2.5, "NGFW, not IPS")
    check(read("wifi_ax", "Wi-Fi 6") == 1 and read("wifi_ax", "802.11ac") == 0, "Wi-Fi generation")
    check(read("wifi_ax", "wireless") is None, "unstated Wi-Fi is unknown")

    check(s.price_check(row(Price_Min=100, Price_Max=100), 107) is True, "price passes with VAT")
    check(s.price_check(row(Price_Min=100, Price_Max=100), 106) is None, "passes only without VAT -> unknown")
    check(s.price_check(row(Price_Min=100, Price_Max=100), 99) is False, "too expensive")
    check(s.price_check(row(), 99) is None, "contact for pricing -> unknown")


def test_spec_data():
    section("ICT68 checks match the criteria")

    import ict68_specs as s

    units = {"ram_gb", "ssd_gb", "cores", "threads", "boost_ghz", "cache_mb",
             "screen_in", "refresh_hz", "ngfw_gbps", "watt"}
    for _, c in s.CHECKS.iterrows():
        check(c["check"] in s.READERS and c["check"] in s.LABELS, f"{c['check']} is known")
        specs = ict68.BY_NO[c["item"]]["specs"].replace(",", "")
        if c["check"] in units:
            check(f"{c['min']:g}" in specs, f"item {c['item']} {c['check']} {c['min']:g} is in the criteria")

    kinds = [n for numbers, _ in s.KINDS.values() for n in numbers]
    check(len(kinds) == len(set(kinds)), "an item has one kind")

    for number in kinds:
        good, near = s.candidates(ict68.BY_NO[number], bot.df)
        check(all(ok is not False for _, r in good for _, ok, _ in r), f"item {number}: no failing product is offered")

    good, _ = s.candidates(ict68.BY_NO[59], bot.df)
    check([r["Title"] for r, _ in good][:1] == ["Syndome UPS รุ่น ECO II-800I"], "item 59 -> ECO II-800I")
    check(not any("II-800" in r["Title"] and "360 Watt" in r["Description"] for r, _ in good), "360 W UPS is not offered")
    good, _ = s.candidates(ict68.BY_NO[9], bot.df)
    check(not any("B1402" in r["Title"] for r, _ in good), "DDR4 notebook is not offered for item 9")


def test_office():
    section("ICT68 office suites (items 67-69)")

    import ict68_specs as s

    def one(title):
        return bot.df[bot.df["Title"] == title].iloc[0]

    def result(title, number):
        return {c: ok for c, ok, _ in s.evaluate(one(title), ict68.BY_NO[number])}

    home = "Microsoft Office Home & Business 2021"
    check(set(result(home, 68).values()) == {True}, "Home & Business passes item 68")
    check(result(home, 69)["price"] is False, "Home & Business is over the item 69 price")
    check(result(home, 67)["admin"] is False, "a boxed key has no central administration")

    e1 = result("Office 365 E1", 69)
    check(e1["word"] is None and e1["sheet"] is None, "E1 page says no Office apps -> unknown")
    e3 = result("Office 365 E3", 67)
    check(e3["word"] is True and e3["price"] is None, "E3: named apps pass, rental price is not judged")
    check(e3["admin"] is None, "E3 page only says Intune is missing -> unknown")
    gws = result("Google Workspace Business Standard", 69)
    check(gws["sheet"] is None, "a page without Sheets is unknown, not a pass")

    good, _ = s.candidates(ict68.BY_NO[68], bot.df)
    check(good[0][0]["Title"] == home, "item 68 offers Home & Business first")

    answer, _ = ask("ราคากลางโปรแกรมสำนักงานแบบที่ 2")
    check("### ข้อ 68" in answer and ict68.OFFICE_NOTE in answer, "item 68 shows the Open Source / Cloud note")
    answer, _ = ask("ข้อ 70 ราคากลาง")
    check(ict68.OFFICE_NOTE not in answer, "the note is only on office suites")


def test_english():
    section("ICT68 in English")

    numbers = lambda text: sorted(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))
    check(set(ict68.BY_NO_EN) == set(ict68.BY_NO), "all 70 items are translated")
    for n, item in ict68.BY_NO.items():
        en = ict68.BY_NO_EN[n]
        check(len(en["specs"].split(" | ")) == len(item["specs"].split(" | ")), f"item {n}: same number of lines")
        for th_line, en_line in zip(item["specs"].split(" | "), en["specs"].split(" | ")):
            if numbers(th_line) != numbers(en_line):
                check(False, f"item {n}: numbers differ: {th_line!r} / {en_line!r}")
        if numbers(item["name"]) != numbers(en["name"]):
            check(False, f"item {n}: numbers differ in the name")

    import ict68_specs as s
    check(set(s.LABELS_EN) == set(s.LABELS), "every check has an English label")

    # Only product titles and the Thai standard's name may stay Thai.
    titles = sorted(bot.df["Title"], key=len, reverse=True)
    for n in ict68.BY_NO:
        text = ict68.answer(f"ict68 item {n}", bot.df)
        text = re.sub(r"\]\([^)]*\)", "]", text).replace("มศอ.", "")
        for title in titles:
            text = text.replace(title, "")
        left = re.findall(r"[ก-๙]+", text)
        if left or f"### Item {n}:" not in text or "_Source:" not in text:
            check(False, f"item {n} in English: {left[:3]}")

    cases = {
        "What are the ICT68 specs for an office all in one PC?": [7],
        "ICT68 office notebook": [9],
        "ICT68 log type 2": [19, 22],
        "ICT68 UPS 1.5 kVA": [60],
        "ICT68 item 24": [24],
        "reference price of a 24 port L3 switch": [34],
        "ICT68 operating system for server": [66],
        "government laptop for AI": [11],
        "ICT68 monitor 27 inch": [58],
        "ICT68 laptop budget 18,000": [12],
        "ICT68 black and white network laser printer type 2": [44],
    }
    for q, expected in cases.items():
        answer, kind = ask(q)
        shown = [int(x) for x in re.findall(r"### Item (\d+):", answer)]
        check(kind == "ICT68 Engine" and shown == expected, f"{q!r} -> {expected} (got {kind} {shown})")

    overview, _ = ask("What is ICT68?")
    examples = re.findall(r'"([^"]+)"', overview)
    check(len(examples) == 4, "English overview shows 4 examples")
    for q in examples:
        answer, kind = ask(q)
        check(kind == "ICT68 Engine" and "### Item" in answer, f"example works: {q}")

    s = Session()
    s.ask("ICT68 firewall")
    answer, _ = s.ask("type 2")
    check("### Item 25" in answer and "### Item 24" not in answer, "firewall -> type 2")
    s = Session()
    s.ask("ICT68 laptop")
    answer, _ = s.ask("budget 5,000")
    check("No item has a reference price" in answer and "17,000 THB" in answer, "budget too low, in English")
    answer, _ = s.ask("item 24")
    check("### Item 24" in answer, "explicit item as a follow-up")
    s = Session("SRAN NG50 - Log ICT 1")
    answer, _ = s.ask("does it meet ICT68?")
    check("item 21" in answer, "active product, in English")

    answer, _ = ask("โน้ตบุ๊กสำนักงานตามเกณฑ์ ICT68")
    check("### ข้อ 9" in answer and "_อ้างอิง" in answer, "Thai questions stay Thai")


def test_spec_answers():
    section("ICT68 spec answers")

    answer, _ = ask("โน้ตบุ๊กสำนักงานตามเกณฑ์ ICT68")
    check("ใกล้ที่สุดคือ" in answer and "ไม่ผ่าน" in answer, "says why nothing passes")
    check("https://mon.co.th/products/" in answer, "links the nearest product")
    check("53,083" not in answer, "the nearest product is not far over the price")

    import ict68_specs
    good, _ = ict68_specs.candidates(ict68.BY_NO[24], bot.df)
    check(good[0][0]["Title"] == "Sangfor NSF-110A-I", "the smallest firewall that passes comes first")
    check(ict68.CHECK_NOTE in answer, "explains the limits of the check")

    title = "Asus ExpertBook B1 | B1402 (B1402CBA-EB0557)"
    answer = ict68.answer("เข้าเกณฑ์ ict68 ไหม", bot.df, title)
    check("RAM DDR 4 (ต้อง ≥ 5)" in answer and "**ไม่ผ่าน**" in answer, "one product: the failing line is named")
    check("ข้อ 9" in answer and "ข้อ 11" in answer, "one product: every notebook item is checked")

    for item in ict68.ITEMS:
        text = ict68.answer(f"ข้อ {item['item']}", bot.df)
        if "https://mon.co.th" not in text or ict68.DISCLAIMER not in text:
            check(False, f"item {item['item']} has a link and the disclaimer")
    check(True, "all 70 answers have a link and the disclaimer")


def test_routing():
    section("ICT68 routing across turns")

    # Every example the overview suggests must reach the engine.
    overview, _ = ask("ict68 คืออะไร")
    examples = re.findall(r'"([^"]+)"', overview)
    check(len(examples) == 4, f"overview shows 4 examples (got {len(examples)})")
    for q in examples:
        answer, kind = ask(q)
        check(kind == "ICT68 Engine" and "### ข้อ" in answer, f"example works: {q}")

    # Every hint a list answer suggests must narrow that list.
    s = Session()
    s.ask("ราคากลาง firewall")
    answer, kind = s.ask("แบบที่ 2")
    check(kind == "ICT68 Engine" and "### ข้อ 25" in answer
          and "### ข้อ 24" not in answer, "firewall -> แบบที่ 2 = item 25 only")

    s = Session()
    s.ask("โน้ตบุ๊กตามเกณฑ์ ict68")
    answer, kind = s.ask("งบ 18,000")
    check(kind == "ICT68 Engine" and "### ข้อ 12" in answer, "notebook -> งบ 18,000 = item 12")
    answer, _ = s.ask("งบ 5,000")
    check("ไม่มีข้อเกณฑ์" in answer and "17,000" in answer, "budget too low is said plainly")
    answer, kind = s.ask("ข้อ 24")
    check(kind == "ICT68 Engine" and "### ข้อ 24" in answer, "explicit item as a follow-up")

    s = Session()
    s.ask("SRAN NG50 เข้าเกณฑ์ ict68 ข้อไหน")
    answer, _ = s.ask("ข้อ 24")
    check("### ข้อ 24" in answer and "SRAN" not in answer, "explicit item drops the old product")

    s = Session("SRAN NG50 - Log ICT 1")
    answer, _ = s.ask("เข้าเกณฑ์ ict68 ไหม")
    check("ข้อ 21" in answer, "active product is checked against the criteria")
    check(s.product == "SRAN NG50 - Log ICT 1", "active product is kept")

    _, kind = ask("Compare Safetica and Safetica Pro ราคากลาง")
    check(kind == "Comparison Engine", "two named products still compare")

    answer, _ = ask("ราคากลาง Log แบบที่ 1")
    check("รอฝ่ายขายยืนยัน" in answer and "ที่ตรงเกณฑ์" not in answer,
          "products are not claimed as verified")


if __name__ == "__main__":

    for test in [test_data, test_intent, test_item_detection, test_answers, test_spec_readers, test_spec_data, test_office, test_english, test_spec_answers, test_routing]:
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
        try:
            test()
        except Exception as exc:
            FAILURES.append(f"{test.__name__} crashed: {exc!r}")
            import traceback
            traceback.print_exc()

    checks = test_recommend.CHECKS
    print()
    print("=" * 70)
    print(f"{checks - len(FAILURES)} / {checks} checks passed")
    print("=" * 70)
    for failure in FAILURES:
        print(f"  FAIL  {failure}")
    sys.exit(1 if FAILURES else 0)
