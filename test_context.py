"""
test_context.py
---------------
20 multi-turn scenarios (charter: >= 85% stay on the right category),
plus guards against follow-ups taking over unrelated questions.
Reuses test_recommend's Ollama stubs, so no model is needed. A turn that
falls to generic RAG lost the context and fails its scenario.

Run:  python test_context.py
"""

import re
import sys

from test_recommend import bot  # installs stubs

LAPTOP = "ExpertBook|Latitude|ThinkPad|ThinkBook|ProBook|K14"
DESKTOP = "Optiplex|ThinkCentre|Think Centre|HP 280|V50a"
ANTIVIRUS = "Kaspersky|ESET|Bitdefender|Sophos|Intercept|Falcon|SentinelOne|Webroot"
AP = "Aruba|Ruckus"
MONITOR = "Monitor|P2422H|ThinkVision|ProDisplay|C22-20|E2222H"

# (turns, check on the last turn)
#   picks   every recommended title matches
#   max     and costs at most this
#   product the product being discussed
#   answer  the answer matches
SCENARIOS = [
    (["what pc specs should i get for work?", "how about gaming?"], {"picks": DESKTOP}),
    (["แนะนำโน้ตบุ๊กสำหรับทำงาน", "แล้วเล่นเกมล่ะ"], {"picks": LAPTOP}),
    (["Recommend me a laptop", "which one is the cheapest?"], {"picks": LAPTOP}),
    (["แนะนำโน้ตบุ๊ก", "งบไม่เกิน 20000 ล่ะ"], {"picks": LAPTOP, "max": 20000}),
    (["Recommend a laptop", "under 20000 baht?"], {"picks": LAPTOP, "max": 20000}),
    (["Recommend a firewall", "what about Fortinet?"], {"picks": "Forti"}),
    (["แนะนำ firewall", "แล้วของ Sophos ล่ะ"], {"picks": "Sophos"}),
    (["What is Safetica Pro?", "what features does it have?"], {"product": "safetica Pro"}),
    (["YubiKey 5 NFC ราคาเท่าไหร่", "แล้วมันทำอะไรได้บ้าง"], {"product": "YubiKey 5 NFC"}),
    (["What is Safetica Pro?", "Recommend me a laptop"], {"picks": LAPTOP}),
    (["Recommend a laptop", "how about desktops?"], {"picks": DESKTOP}),
    (["แนะนำโน้ตบุ๊ก", "แล้วจอคอมล่ะ"], {"picks": MONITOR}),
    (["Compare Microsoft 365 E3 and Microsoft 365 E5", "which one is cheaper?"],
     {"answer": "Microsoft 365 E3"}),
    (["แนะนำโปรแกรมกันไวรัส", "สำหรับบริษัทเล็กๆ ล่ะ"], {"picks": ANTIVIRUS}),
    (["Recommend an access point", "for a large office?"], {"picks": AP}),
    (["แนะนำโน้ตบุ๊ก", "ขอแรม 16GB"], {"picks": LAPTOP}),
    (["Recommend a laptop", "do you have Dell?"], {"picks": "Dell Latitude"}),
    (["แนะนำเครื่องสำรองไฟ", "มีตัวที่ถูกกว่านี้ไหม"], {"picks": "Syndome"}),
    (["ราคากลาง firewall", "แบบที่ 2"], {"answer": "### ข้อ 25"}),
    (["แนะนำโน้ตบุ๊ก", "แล้วเล่นเกมล่ะ", "งบไม่เกิน 30000"], {"picks": LAPTOP, "max": 30000}),
]

# Written after the rules above passed, to see if they generalise:
# 6/12 at first. Both lists are now seen, so neither is proof of new cases.
EXTRA = [
    (["แนะนำคอมตั้งโต๊ะ optiplex", "ไว้เล่นเกมมีไหม"], {"picks": DESKTOP}),
    (["Show me some desktops", "I only have 20k"], {"picks": DESKTOP, "max": 20000}),
    (["Recommend a laptop", "something for students"], {"picks": LAPTOP}),
    (["แนะนำโน้ตบุ๊ก", "เอายี่ห้อ Lenovo"], {"picks": "Lenovo"}),
    (["Recommend an antivirus", "and for enterprise?"], {"picks": ANTIVIRUS}),
    (["Recommend a laptop", "any other options?"], {"picks": LAPTOP}),
    (["แนะนำโน้ตบุ๊ก", "มีรุ่นอื่นอีกไหม"], {"picks": LAPTOP}),
    (["แนะนำโน้ตบุ๊ก", "ขออีกตัว"], {"picks": LAPTOP}),
    (["Recommend a firewall", "now show me UPS"], {"picks": "Syndome"}),
    (["แนะนำ access point", "ตัวที่แพงที่สุด"], {"picks": AP}),
    (["Recommend a laptop", "with 16GB ram please"], {"picks": LAPTOP}),
    (["แนะนำจอคอม", "งบ 4000"], {"picks": MONITOR, "max": 4000}),
    (["แนะนำ email security", "ขอสำหรับองค์กรใหญ่"], {"picks": "mail|Proofpoint|Retarus|Exchange"}),
]

# Third round, strict checks: 5/10 when written, fixed since.
FRESH = [
    (["อยากได้โน้ตบุ๊ก", "ราคาประมาณสองหมื่น"], {"picks": LAPTOP}),
    (["Recommend a laptop", "my budget is 30000"], {"picks": LAPTOP, "max": 30000}),
    (["แนะนำโน้ตบุ๊ก", "ไม่เอา Asus"], {"picks": "Latitude|ThinkPad|ThinkBook|ProBook|K14"}),
    (["What laptops do you have?", "which would you pick for a student?"], {"picks": LAPTOP}),
    (["แนะนำ firewall", "งบ 5 หมื่น"], {"picks": "Forti|Sophos|WatchGuard|Sonic|Palo|Sangfor", "max": 50000}),
    (["Recommend a UPS", "bigger one?"], {"picks": "Syndome"}),
    (["แนะนำโน้ตบุ๊ก", "ขอเบาๆ พกพาง่าย"], {"picks": LAPTOP}),
    (["แนะนำโปรแกรมกันไวรัส", "ของ Kaspersky มีอะไรบ้าง"], {"picks": "Kaspersky"}),
    (["Recommend a desktop", "is there an all-in-one?"], {"picks": "AIO|All-in-One"}),
]

# Fourth round: 7/10 when written, fixed since.
ROUND_4 = [
    (["Recommend a desktop", "anything except Dell?"], {"picks": "Lenovo|ThinkCentre|Think Centre|HP"}),
    (["แนะนำ access point", "ขอที่ไม่ใช่ Aruba"], {"picks": "Ruckus|Juniper"}),
    (["แนะนำโน้ตบุ๊ก", "ไม่เอา Asus", "งบไม่เกิน 25000"],
     {"picks": "Latitude|ThinkPad|ThinkBook|ProBook|K14", "max": 25000}),
    (["แนะนำโน้ตบุ๊ก", "อยากได้ที่เบากว่านี้"], {"picks": LAPTOP}),
    (["Recommend a laptop", "good battery please"], {"picks": LAPTOP}),
    (["แนะนำคอมพิวเตอร์ตั้งโต๊ะ", "มีแบบออลอินวันไหม"], {"picks": "AIO|All-in-One"}),
    (["Recommend a firewall", "a more powerful one"], {"picks": "Forti|Sophos|WatchGuard|Sonic|Palo|Sangfor"}),
    (["แนะนำจอคอม", "ใหญ่กว่านี้มีไหม"], {"picks": MONITOR}),
    (["Recommend a laptop", "I don't want HP"], {"picks": "ExpertBook|Latitude|ThinkPad|ThinkBook|K14"}),
]

# (turns, index in the first shortlist)
ORDINALS = [
    (["แนะนำโน้ตบุ๊ก", "ตัวแรกแรมเท่าไหร่"], 0),
    (["Recommend me 3 laptops", "tell me about the second one"], 1),
    (["แนะนำโน้ตบุ๊ก", "ตัวที่สองราคาเท่าไหร่"], 1),
    (["Recommend me 3 laptops", "what about the third one?"], 2),
    (["แนะนำโน้ตบุ๊ก", "ขอดูตัวสุดท้าย"], -1),
    (["แนะนำโน้ตบุ๊ก", "ตัวแรกเป็นไง", "แล้วตัวที่สามล่ะ"], 2),
]

# After a laptop shortlist these are new questions: no laptops.
UNRELATED = [
    "ติดต่อบริษัทยังไง",
    "How can we secure our company network from hackers?",
    "บริษัทตั้งอยู่ที่ไหน",
    "Do you have air conditioners?",
    "มีบริการหลังการขายไหม",
    "What about your company address?",
    "แล้วบริษัทเปิดกี่โมง",
    "How much is shipping?",
    "มีสาขาใหญ่กว่านี้ไหม",
    "ส่งของเร็วๆ ได้ไหม",
    "no thanks",
]


def run(turns):
    product = category = None
    memory = []
    for question in turns:
        answer, product, category, _ = bot.process_question(
            question, product, category, memory, False
        )
        bot.add_memory(memory, question, answer, product)
    return answer, product, memory[-1]["recommendations"]


def passes(turns, want):
    try:
        answer, product, picks = run(turns)
    except RuntimeError:
        return False, "fell to generic RAG"
    if "picks" in want:
        good = bool(picks) and all(re.search(want["picks"], t, re.I) for t in picks)
        if good and "max" in want:
            good = all(
                bot.get_row_by_title(t)["Price_num"] <= want["max"] for t in picks
            )
        return good, picks
    if "product" in want:
        return product == want["product"], product
    return bool(re.search(want["answer"], answer)), answer[:80]


if __name__ == "__main__":
    rates = {}
    for name, cases in (("charter", SCENARIOS), ("extra", EXTRA), ("fresh", FRESH), ("round 4", ROUND_4)):
        good = 0
        for turns, want in cases:
            ok, got = passes(turns, want)
            good += ok
            print(f"{'ok  ' if ok else 'FAIL'} {' -> '.join(turns)}" + ("" if ok else f"\n       got: {got}"))
        rates[name] = good / len(cases)
        print(f"{name} scenarios: {good} / {len(cases)} = {rates[name]:.0%}\n")

    good = 0
    for turns, position in ORDINALS:
        try:
            _, _, shown = run(turns[:1])
            _, product, _ = run(turns)
        except RuntimeError:
            shown, product = [None], "fell to generic RAG"
        ok = product == shown[position]
        good += ok
        print("ok  " if ok else "FAIL", " -> ".join(turns), "" if ok else f"\n       got: {product}")
    rates["ordinals"] = good / len(ORDINALS)
    print(f"ordinal scenarios: {good} / {len(ORDINALS)} = {rates['ordinals']:.0%}\n")

    # "แรมเท่าไหร่" is a specification question, "ราคาเท่าไหร่" is not.
    assert not bot.is_price_question("ตัวแรกแรมเท่าไหร่")
    assert bot.is_price_question("โน้ตบุ๊กแรม 16 ราคาเท่าไหร่")
    assert bot.is_price_question("ตัวนี้เท่าไหร่") and bot.is_price_question("how much is it?")

    # Full names still resolve after the fuzzy matcher got stricter.
    assert bot.resolve_product("Lark Enterprise", None) == "Lark Enterprise"
    assert bot.resolve_product("for enterprise", None) is None

    stolen = []
    for question in UNRELATED:
        try:
            _, _, picks = run(["Recommend me a laptop", question])
        except RuntimeError:
            continue
        if any(re.search(LAPTOP, t) for t in picks):
            stolen.append(question)
    print("unrelated questions answered with laptops:", stolen or "none")

    sys.exit(0 if min(rates.values()) >= 0.85 and not stolen else 1)
