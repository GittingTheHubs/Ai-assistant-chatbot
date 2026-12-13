"""
leads.py
--------
Deterministic Lead Capture, Qualification, and CSV Export Engine
for Monster Connect AI Sales Assistant.
"""

import os
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import pandas as pd

LEADS_CSV = "leads.csv"

LEAD_COLUMNS = [
    "Timestamp",
    "Lead_Score",
    "Customer_Name",
    "Company",
    "Contact_Info",
    "Interested_Products",
    "Quantity_or_Budget",
    "Requirement_Summary",
    "Language",
]

# ============================================================
# REGEX & DETECTION HELPERS
# ============================================================

THAI_RE = re.compile(r"[\u0e00-\u0e7f]")
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+66|0)\d[\d\s-]{7,11}\d")
LINE_RE = re.compile(
    r"(?:line\s*(?:id)?\s*[:=\-]?\s*@?([a-zA-Z0-9._-]{3,30}))",
    re.IGNORECASE,
)

QTY_RE = re.compile(
    r"\b(\d{1,4})\s*(?:units?|pcs?|pieces?|licenses?|seats?|users?|เครื่อง|ตัว|ชุด|ไลเซนส์|คน)\b",
    re.IGNORECASE,
)

BUDGET_RE = re.compile(
    r"(?:budget|งบ|ประมาณ|ไม่เกิน|under|around)\s*[:=\-]?\s*([\d,]+(?:\.\d+)?\s*(?:k|thb|baht|บาท)?)",
    re.IGNORECASE,
)

EXPLICIT_LEAD_TRIGGERS = [
    "quote", "quotation", "get a quote", "request a quote",
    "contact sales", "talk to sales", "sales team", "sales rep",
    "call me", "contact me", "callback", "follow up",
    "bulk order", "corporate pricing", "discount", "invoice",
    "ขอใบเสนอราคา", "ใบเสนอราคา", "ติดต่อฝ่ายขาย", "ฝ่ายขาย",
    "ให้เซลล์ติดต่อ", "ติดต่อกลับ", "ซื้อจำนวนมาก", "ราคาส่ง",
    "สั่งซื้อจำนวนมาก", "ขอราคาพิเศษ",
]

AFFIRMATIVE_WORDS = {
    "yes", "yeah", "yep", "sure", "ok", "okay", "please", "go ahead",
    "interested", "sounds good", "let's do it",
    "ครับ", "ค่ะ", "คะ", "ได้", "ได้เลย", "ตกลง", "สนใจ", "รบกวนด้วย", "เอาเลย",
}

DECLINE_WORDS = {
    "no", "nah", "nope", "not now", "later", "skip", "cancel",
    "never mind", "nevermind", "stop", "exit", "quit", "forget it",
    "ไม่", "ไม่เป็นไร", "ยังไม่", "ยกเลิก", "ไว้ก่อน", "ข้าม", "พอแล้ว", "หยุด",
}


def is_thai(text: str) -> bool:
    return bool(THAI_RE.search(str(text)))


def new_lead_state() -> Dict:
    return {
        "stage": "idle",  # idle | offer_pending | ask_name | ask_contact | ask_details
        "name": "",
        "company": "",
        "contact": "",
        "products": [],
        "qty_budget": "",
        "summary": "",
        "language": "",
        "score": "Cold",
    }


# ============================================================
# EXTRACTION & QUALIFICATION
# ============================================================

def extract_contact_info(text: str) -> Optional[str]:
    found = []
    email = EMAIL_RE.search(text)
    if email:
        found.append(f"Email: {email.group(0)}")

    phone = PHONE_RE.search(text)
    if phone:
        clean_phone = re.sub(r"\s+", "", phone.group(0))
        found.append(f"Tel: {clean_phone}")

    line = LINE_RE.search(text)
    if line:
        found.append(f"LINE: {line.group(1)}")

    return " | ".join(found) if found else None


def extract_qty_and_budget(text: str) -> Tuple[Optional[int], str]:
    qty_val = None
    parts = []

    qty_match = QTY_RE.search(text)
    if qty_match:
        qty_val = int(qty_match.group(1))
        parts.append(f"Qty: {qty_match.group(0)}")

    budget_match = BUDGET_RE.search(text)
    if budget_match:
        parts.append(f"Budget: {budget_match.group(1).strip()}")

    return qty_val, " / ".join(parts)


def parse_name_and_company(text: str) -> Tuple[str, str]:
    """
    Splits inputs like:
      'Somchai from ABC Co., Ltd.'
      'สมชาย บริษัท เอบีซี จำกัด'
      'Alice / Monster Tech'
    """
    cleaned = text.strip()
    cleaned = re.sub(
        r"^(?:my name is|i am|i'm|name is|ผมชื่อ|ดิฉันชื่อ|หนูชื่อ|ชื่อ|คุณ)\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()

    separators = [r"\s+from\s+", r"\s+at\s+", r"\s*/\s*", r"\s*-\s*", r"\s+บริษัท\s*", r"\s+จาก\s*"]
    for sep in separators:
        parts = re.split(sep, cleaned, maxsplit=1, flags=re.IGNORECASE)
        if len(parts) == 2 and parts[0].strip() and parts[1].strip():
            company = parts[1].strip()
            if "บริษัท" in sep and not company.startswith("บริษัท"):
                company = "บริษัท " + company
            return parts[0].strip(), company

    return cleaned, "Individual / Not specified"


def qualify_lead(state: Dict, full_history_text: str) -> str:
    """
    Classifies lead into Hot, Warm, or Cold based on intent,
    volume/budget signals, and contact completeness.
    """
    if not state.get("contact"):
        return "Cold"

    qty_val, _ = extract_qty_and_budget(full_history_text)
    lower_hist = full_history_text.lower()

    has_quote_intent = any(t in lower_hist for t in EXPLICIT_LEAD_TRIGGERS)
    has_ict68 = "ict68" in lower_hist or "ราคากลาง" in lower_hist
    has_enterprise = any(
        w in lower_hist
        for w in ["company", "corporate", "enterprise", "organization", "บริษัท", "องค์กร", "หน่วยงาน"]
    )
    has_budget = bool(BUDGET_RE.search(full_history_text))

    if (qty_val and qty_val >= 5) or has_ict68 or (has_quote_intent and (has_budget or has_enterprise)):
        return "Hot"

    if state.get("products") or has_quote_intent or has_budget:
        return "Warm"

    return "Cold"


# ============================================================
# CSV STORAGE
# ============================================================

def save_lead_to_csv(state: Dict, filepath: str = LEADS_CSV) -> Dict:
    row = {
        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Lead_Score": state.get("score", "Warm"),
        "Customer_Name": state.get("name", ""),
        "Company": state.get("company", ""),
        "Contact_Info": state.get("contact", ""),
        "Interested_Products": ", ".join(dict.fromkeys(state.get("products", []))) or "General IT Solution",
        "Quantity_or_Budget": state.get("qty_budget") or "Not specified",
        "Requirement_Summary": state.get("summary", ""),
        "Language": state.get("language") or "EN",
    }

    df_new = pd.DataFrame([row], columns=LEAD_COLUMNS)
    file_exists = os.path.exists(filepath) and os.path.getsize(filepath) > 0

    df_new.to_csv(
        filepath,
        mode="a",
        header=not file_exists,
        index=False,
        encoding="utf-8-sig",
    )
    return row


# ============================================================
# TRIGGER & CONVERSATION FLOW CONTROLLER
# ============================================================

def has_explicit_lead_intent(question: str) -> bool:
    q = question.lower().strip()
    if any(trigger in q for trigger in EXPLICIT_LEAD_TRIGGERS):
        return True
    qty, _ = extract_qty_and_budget(question)
    if qty is not None and qty >= 5:
        return True
    return False


def _is_affirmative(text: str) -> bool:
    norm = re.sub(r"[^\w\s\u0e00-\u0e7f']", "", text.lower()).strip()
    if norm in AFFIRMATIVE_WORDS:
        return True
    if any(w in norm.split() for w in {"yes", "sure", "ok", "okay", "ครับ", "ค่ะ", "สนใจ", "ตกลง"}):
        return True
    thai_affirmatives = ("สนใจ", "ตกลง", "ได้เลย", "เอาเลย", "รบกวนด้วย", "ได้ครับ", "ได้ค่ะ", "ครับ", "ค่ะ")
    return len(norm) <= 25 and any(w in norm for w in thai_affirmatives)


def _is_decline(text: str) -> bool:
    norm = re.sub(r"[^\w\s\u0e00-\u0e7f']", "", text.lower()).strip()
    if norm in DECLINE_WORDS:
        return True
    if norm.startswith(("no ", "ไม่", "ยกเลิก", "cancel", "stop", "skip", "nevermind", "never mind")):
        return True
    decline_phrases = (
        "cancel", "nevermind", "never mind", "forget it", "not interested",
        "don't want", "dont want", "stop", "ยกเลิก", "ไม่เอาแล้ว", "ไม่เป็นไร", "ไว้ก่อน",
    )
    return len(norm) <= 40 and any(p in norm for p in decline_phrases)

def handle_lead_turn(
    question: str,
    lead_state: Dict,
    memory: List[dict],
    active_product: Optional[str] = None,
    filepath: str = LEADS_CSV,
) -> Optional[str]:
    """
    Runs BEFORE product search when a lead-capture conversation
    is active OR when the user explicitly requests a quote/sales callback.
    Returns a response string if handled, or None to continue normal RAG.
    """
    stage = lead_state.get("stage", "idle")

    # Lock the language once a lead flow starts so ASCII-only replies
    # (like phone/email) do not switch a Thai session into English.
    if stage == "idle" or not lead_state.get("language"):
        thai = is_thai(question)
        lead_state["language"] = "TH" if thai else "EN"
    else:
        if is_thai(question):
            lead_state["language"] = "TH"
        thai = lead_state["language"] == "TH"

    if active_product and active_product not in lead_state["products"]:
        lead_state["products"].append(active_product)

    # Allow user to exit the lead capture flow at any step
    if stage != "idle" and _is_decline(question):
        lead_state.update(new_lead_state())
        return (
            "ไม่เป็นไรครับ หากต้องการสอบถามข้อมูลสินค้าหรือขอใบเสนอราคาเพิ่มเติม แจ้งได้ตลอดเวลาเลยครับ"
            if thai else
            "No problem at all! Let me know if you have any other product questions or need a quote later."
        )

    # 1. Explicit trigger from idle state
    if stage == "idle":
        if not has_explicit_lead_intent(question):
            return None

        _, qb = extract_qty_and_budget(question)
        if qb:
            lead_state["qty_budget"] = qb
        lead_state["summary"] = question.strip()
        lead_state["stage"] = "ask_name"

        return (
            "ยินดีครับ ผมสามารถประสานงานให้ฝ่ายขายของ Monster Connect จัดทำใบเสนอราคาและตรวจสอบสต็อกให้ได้ครับ\n\n"
            "รบกวนขอทราบ **ชื่อ** และ **ชื่อบริษัท/องค์กร** (หรือแจ้งว่าเป็นบุคคลทั่วไป) เพื่อบันทึกข้อมูลครับ"
            if thai else
            "I would be happy to have Monster Connect's sales team prepare a formal quotation and check live availability for you.\n\n"
            "To get started, could you share your **Name** and **Company/Organization** (or let me know if this is for personal purchase)?"
        )

    # 2. User responded to a soft offer appended after a product answer
    if stage == "offer_pending":
        if _is_affirmative(question):
            lead_state["stage"] = "ask_name"
            return (
                "ได้เลยครับ รบกวนขอทราบ **ชื่อ** และ **ชื่อบริษัท/องค์กร** ของคุณครับ"
                if thai else
                "Great! Could you please share your **Name** and **Company/Organization**?"
            )
        # User ignored the offer and asked a normal question -> reset state & let normal pipeline run
        lead_state.update(new_lead_state())
        return None

    # 3. Collect Name & Company
    if stage == "ask_name":
        inline_contact = extract_contact_info(question)
        name_text = EMAIL_RE.sub("", question)
        name_text = PHONE_RE.sub("", name_text)
        name_text = LINE_RE.sub("", name_text).strip(" ,|-")

        name, company = parse_name_and_company(name_text)
        lead_state["name"] = name
        lead_state["company"] = company

        if inline_contact:
            lead_state["contact"] = inline_contact
            lead_state["stage"] = "ask_details"
            return (
                f"ขอบคุณครับคุณ{name} บันทึกช่องทางติดต่อเรียบร้อยครับ สุดท้ายนี้รบกวนแจ้ง **จำนวนที่ต้องการใช้งาน** หรือ **งบประมาณโดยประมาณ** (หากยังไม่ระบุ สามารถพิมพ์ 'ยังไม่ระบุ' ได้ครับ)"
                if thai else
                f"Thank you, {name}. I've noted your contact info. Lastly, could you share your **estimated quantity** or **approximate budget**? (You can type 'not sure' if undecided.)"
            )

        lead_state["stage"] = "ask_contact"
        return (
            f"ขอบคุณครับคุณ{name} รบกวนขอ **เบอร์โทรศัพท์, LINE ID หรืออีเมล** ที่สะดวกให้ฝ่ายขายติดต่อกลับครับ"
            if thai else
            f"Thank you, {name}. What is the best **Phone Number, LINE ID, or Email** for our sales specialist to reach you?"
        )

    # 4. Collect Contact Information
    if stage == "ask_contact":
        contact = extract_contact_info(question)
        if not contact:
            return (
                "รบกวนระบุ **เบอร์โทรศัพท์ (เช่น 08X-XXX-XXXX), LINE ID หรืออีเมล** ให้ชัดเจนอีกครั้งครับ เพื่อให้ฝ่ายขายติดต่อกลับได้ถูกต้อง"
                if thai else
                "Please provide a valid **Phone Number, LINE ID (e.g., LINE: your_id), or Email address** so our sales team can reach you."
            )

        lead_state["contact"] = contact

        history_blob = " ".join([m.get("user", "") for m in memory] + [lead_state.get("summary", ""), question])
        _, qb = extract_qty_and_budget(history_blob)
        if qb and not lead_state["qty_budget"]:
            lead_state["qty_budget"] = qb

        if lead_state["qty_budget"]:
            return _finalize_lead(lead_state, history_blob, thai, filepath)

        lead_state["stage"] = "ask_details"
        return (
            "รับทราบครับ สุดท้ายนี้รบกวนแจ้ง **จำนวนที่ต้องการใช้งาน** หรือ **งบประมาณโดยประมาณ** (หากยังไม่ระบุ สามารถพิมพ์ 'ยังไม่ระบุ' ได้ครับ)"
            if thai else
            "Got it! Lastly, could you share your **estimated quantity** or **approximate budget**? (You can type 'not sure' if undecided.)"
        )

    # 5. Collect Quantity / Budget & Save
    if stage == "ask_details":
        _, qb = extract_qty_and_budget(question)
        lead_state["qty_budget"] = qb if qb else question.strip()
        history_blob = " ".join([m.get("user", "") for m in memory] + [lead_state.get("summary", ""), question])
        return _finalize_lead(lead_state, history_blob, thai, filepath)

    return None


def _finalize_lead(state: Dict, history_blob: str, thai: bool, filepath: str) -> str:
    state["score"] = qualify_lead(state, history_blob)
    saved = save_lead_to_csv(state, filepath=filepath)
    lead_state_copy = dict(saved)
    state.update(new_lead_state())

    if thai:
        return (
            "บันทึกข้อมูลเรียบร้อยแล้วครับ ทีมขายของ Monster Connect จะติดต่อกลับโดยเร็วที่สุดครับ\n\n"
            f"• **ชื่อ / บริษัท:** {lead_state_copy['Customer_Name']} ({lead_state_copy['Company']})\n"
            f"• **ช่องทางติดต่อ:** {lead_state_copy['Contact_Info']}\n"
            f"• **สินค้าที่สนใจ:** {lead_state_copy['Interested_Products']}\n"
            f"• **จำนวน / งบประมาณ:** {lead_state_copy['Quantity_or_Budget']}"
        )

    return (
        "Thank you! Your inquiry has been logged and a Monster Connect sales specialist will follow up with you shortly.\n\n"
        f"• **Name / Company:** {lead_state_copy['Customer_Name']} ({lead_state_copy['Company']})\n"
        f"• **Contact:** {lead_state_copy['Contact_Info']}\n"
        f"• **Interested Product(s):** {lead_state_copy['Interested_Products']}\n"
        f"• **Quantity / Budget:** {lead_state_copy['Quantity_or_Budget']}"
    )


def maybe_append_lead_offer(
    answer: str,
    question: str,
    lead_state: Dict,
    active_product: Optional[str] = None,
) -> str:
    """
    Appends a non-intrusive offer to connect with sales when:
      1. The product price is 'Contact for pricing', OR
      2. The catalog had no matching items, OR
      3. It's an ICT68 / enterprise query.
    """
    if lead_state.get("stage") != "idle":
        return answer

    triggers = [
        "ติดต่อสอบถาม / contact for pricing",
        "contact the sales team",
        "ติดต่อฝ่ายขาย",
        "does not currently list",
        "no matching products",
        "ict68",
    ]
    lower_ans = answer.lower()
    if not any(t in lower_ans for t in triggers):
        return answer

    thai = is_thai(question)
    lead_state["stage"] = "offer_pending"
    lead_state["language"] = "TH" if thai else "EN"
    lead_state["summary"] = question.strip()
    if active_product and active_product not in lead_state["products"]:
        lead_state["products"].append(active_product)

    offer = (
        "\n\n---\n💡 **ต้องการให้ฝ่ายขายติดต่อกลับพร้อมใบเสนอราคาไหมครับ?** (พิมพ์ **'สนใจ'** เพื่อฝากข้อมูลติดต่อได้เลยครับ)"
        if thai else
        "\n\n---\n💡 **Would you like our sales team to follow up with a formal quote?** (Reply **'Yes'** to leave your contact details.)"
    )
    return answer + offer