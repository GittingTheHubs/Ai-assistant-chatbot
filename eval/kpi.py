"""
eval/kpi.py
-----------
Measures the charter KPIs through process_question with the real models:
answer accuracy, correct prices, repeat consistency, ICT68 and time.

Run from the repo root (needs Ollama):
    python eval/kpi.py            # one pass
    python eval/kpi.py 5          # five passes, adds consistency
    python eval/kpi.py --selftest # check the grading rules, no models

Every answer is saved to eval/kpi_answers.csv. The rules are simple text
checks: read the failures, and some passes, before quoting a number.
Expected prices come from products_live.csv, so a refresh keeps them right.
The questions and labels were written by the team, not reviewed by MON.
"""

import csv
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

LIVE = pd.read_csv("products_live.csv", encoding="utf-8-sig").fillna("")
ICT_MAP = pd.read_csv("data/ict68/ict68_product_map.csv", encoding="utf-8")
BY_LENGTH = sorted(LIVE["Title"].str.strip(), key=len, reverse=True)

AMOUNT = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)(?=\s*(?:-\s*\d[\d,.]*\s*)?(?:THB|บาท|baht))", re.I)
REFUSE = re.compile(
    r"ไม่มี|ไม่พบ|ไม่ได้ขาย|ไม่ได้จำหน่าย|ไม่ได้ระบุ"
    r"|(?:do|does)(?: not|n't) (?:have|sell|offer|carry|provide)"
    r"|not (?:available|in (?:the|our) catalog)|no matching|couldn't find|could not find",
    re.I,
)


def number(text):
    return float(text.replace(",", ""))


def amounts(text):
    return {number(a) for a in AMOUNT.findall(text)}


def product_row(title):
    return LIVE[LIVE["Title"].str.strip() == title].iloc[0]


def titles_in(text):
    """Catalog titles in the text, in order; the longest title wins a spot."""
    low, found, taken = text.lower(), [], []
    for title in BY_LENGTH:
        for m in re.finditer(r"(?<!\w)" + re.escape(title.lower()) + r"(?![\w+])", low):
            if not any(m.start() < end and start < m.end() for start, end in taken):
                taken.append(m.span())
                found.append((m.start(), title))
    return [title for _, title in sorted(found)]


def wrong_prices(question, answer):
    """
    Amounts that belong to no product named in the answer. When none is
    named, any catalog price is allowed, so this is a lower bound.
    """
    named = set(titles_in(answer)) | set(titles_in(question))
    rows = LIVE[LIVE["Title"].str.strip().isin(named)] if named else LIVE
    allowed = {number(n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", question)}
    for _, row in rows.iterrows():
        text = f"{row['Price_Display']} {row['Variants']} {row['Description']}"
        allowed |= {number(n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    prices = [number(n) for _, r in rows.iterrows()
              for n in re.findall(r"\d[\d,]*(?:\.\d+)?", r["Price_Display"])]
    # The comparison engine states the difference between two prices.
    allowed |= {abs(a - b) for a in prices for b in prices}
    return sorted(amounts(answer) - allowed)


def has_price(answer, title):
    wanted = {number(n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", product_row(title)["Price_Display"])}
    return wanted <= {number(n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", answer)}


def grade(case, answer, kind, recommended):
    check, expected = case["check"], case["expected"]
    if check == "price":
        return has_price(answer, expected)
    if check == "contact":
        return bool(re.search("ติดต่อ|contact", answer, re.I)) and not amounts(answer)
    if check == "recommend":
        picks = recommended or titles_in(answer)
        if not picks or not all(re.search(expected, t, re.I) for t in picks):
            return False
        limit = re.search(r"ไม่เกิน\s*([\d,]+)", case["question"])
        return not limit or all(
            float(product_row(t.strip())["Price_Min"] or "inf") <= number(limit.group(1))
            for t in picks
        )
    if check == "product":
        return any(re.search(expected, t, re.I) for t in recommended[:3] or titles_in(answer)[:3]) or (
            not recommended and not titles_in(answer) and bool(re.search(expected, answer, re.I))
        )
    if check == "compare":
        pair = expected.split("||")
        return kind == "Comparison Engine" and all(
            t in titles_in(answer) and has_price(answer, t) for t in pair
        )
    if check == "none":
        return not recommended and bool(REFUSE.search(answer))
    if check == "ict68":
        items = {int(n) for n in expected.split(",")}
        shown = {int(n) for n in re.findall(r"(?:###|^-) (?:ข้อ|Item) (\d+):", answer, re.M)}
        products = ICT_MAP[ICT_MAP["item"].isin(items)]["title"]
        detailed = {int(n) for n in re.findall(r"### (?:ข้อ|Item) (\d+):", answer)}
        return (
            kind == "ICT68 Engine"
            and shown == items
            and re.search("_อ้างอิง|_Source:", answer) is not None
            and all(
                t in answer for t, n in zip(products, ICT_MAP.loc[products.index, "item"])
                if n in detailed
            )
        )
    raise ValueError(check)


def selftest():
    yubi = {"check": "price", "expected": "YubiKey 5 NFC", "question": "q"}
    price = product_row("YubiKey 5 NFC")["Price_Display"]
    assert grade(yubi, f"YubiKey 5 NFC ราคา {price}", "", [])
    assert not grade(yubi, "YubiKey 5 NFC ราคา 9 THB", "", [])
    assert wrong_prices("q", "YubiKey 5 NFC is 123,456,789 THB") == [123456789.0]
    assert not wrong_prices("q", f"YubiKey 5 NFC is {price}")
    assert titles_in("Foxit PDF Editor+ only") == ["Foxit PDF Editor+"]
    contact = {"check": "contact", "expected": "", "question": "q"}
    assert grade(contact, "ติดต่อสอบถาม", "", []) and not grade(contact, "ติดต่อ 1 THB", "", [])
    none = {"check": "none", "expected": "", "question": "q"}
    assert grade(none, "We do not sell iPhones.", "", [])
    assert not grade(none, "Here is Safetica", "", []) and not grade(none, "ไม่มี", "", ["x"])
    ict = {"check": "ict68", "expected": "9", "question": "q"}
    assert grade(ict, "### ข้อ 9: x\n_อ้างอิง", "ICT68 Engine", [])
    assert grade(ict, "### Item 9: x\n_Source:", "ICT68 Engine", [])
    assert not grade(ict, "### Item 10: x\n_Source:", "ICT68 Engine", [])
    assert not grade(ict, "### ข้อ 9: x\n### ข้อ 10: x\n_อ้างอิง", "ICT68 Engine", [])
    laptop = {"check": "recommend", "expected": "ThinkPad|ExpertBook", "question": "ไม่เกิน 20000"}
    cheap = LIVE[LIVE["Title"].str.contains("E15 G3")].iloc[0]["Title"]
    dear = LIVE[LIVE["Title"].str.contains("ExpertBook B9")].iloc[0]["Title"]
    assert grade(laptop, "", "", [cheap]) and not grade(laptop, "", "", [cheap, dear])
    with open("eval/kpi_questions.csv", encoding="utf-8") as f:
        cases = list(csv.DictReader(f))
    assert len([c for c in cases if c["group"] != "ict68"]) == 50 and len(cases) == 70
    for c in cases:
        if c["check"] == "price":
            product_row(c["expected"])
        if c["check"] == "compare":
            [product_row(t) for t in c["expected"].split("||")]
        if c["check"] in ("recommend", "product"):
            assert LIVE["Title"].str.contains(c["expected"], case=False).any(), c["question"]
    print("selftest ok")


def main(passes):
    import main as bot

    with open("eval/kpi_questions.csv", encoding="utf-8") as f:
        cases = list(csv.DictReader(f))

    bot.process_question("What is Safetica?", None, None, [], False)  # load models

    rows = []
    for n in range(1, passes + 1):
        for case in cases:
            # Repeats only matter where the bot chooses a product.
            if n > 1 and case["group"] not in ("recommend", "describe"):
                continue
            memory = []
            start = time.time()
            try:
                answer, product, _, kind = bot.process_question(
                    case["question"], None, None, memory, False
                )
                bot.add_memory(memory, case["question"], answer, product)
                recommended = memory[0]["recommendations"]
            except Exception as e:
                answer, kind, recommended = f"ERROR {e!r}", "Error", []
            seconds = time.time() - start
            top = (recommended or titles_in(answer) or ["-"])[0].strip()
            rows.append({
                "pass": n, **case, "kind": kind, "seconds": round(seconds, 1),
                "ok": grade(case, answer, kind, recommended),
                "wrong_prices": "" if kind == "ICT68 Engine" else
                " ".join(f"{x:g}" for x in wrong_prices(case["question"], answer)),
                "thai_to_thai": bool(re.search("[ก-๙]", answer.splitlines()[0] if answer else ""))
                if re.search("[ก-๙]", case["question"]) else "",
                "top": top, "recommended": " | ".join(recommended), "answer": answer,
            })
            print(f"{n} {case['id']:>3} {'ok  ' if rows[-1]['ok'] else 'FAIL'} "
                  f"{seconds:5.1f}s {kind:22} {case['question']}", flush=True)
            pd.DataFrame(rows).to_csv("eval/kpi_answers.csv", index=False, encoding="utf-8-sig")

    df = pd.DataFrame(rows)
    first = df[df["pass"] == 1]
    general, ict = first[first.group != "ict68"], first[first.group == "ict68"]

    def line(name, good, total, target):
        print(f"{name:34} {good}/{total} = {good / total:.0%}  (target {target})")

    print()
    line("Answer accuracy", general.ok.sum(), len(general), "90%")
    for group, part in general.groupby("group", sort=False):
        print(f"    {group:30} {part.ok.sum()}/{len(part)}")
    line("No wrong price", (general.wrong_prices == "").sum(), len(general), "100%")
    line("ICT68 items and products", ict.ok.sum(), len(ict), "80%")
    line("Within 10 s", (first.seconds <= 10).sum(), len(first), "90%")
    line("Within 10 s, without ICT68", (general.seconds <= 10).sum(), len(general), "90%")
    thai = general[general.thai_to_thai != ""]
    line("Thai question, Thai first line", thai.thai_to_thai.sum(), len(thai), "-")
    if passes > 1:
        tops = df[df.group.isin(["recommend", "describe"])].groupby("id").top.nunique()
        line(f"Same top product in {passes} repeats", (tops == 1).sum(), len(tops), "90%")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
