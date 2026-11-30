"""
test_leads.py
-------------
Automated tests for leads.py and its integration with main.py.

Run:
    python test_leads.py
"""

import os
import tempfile
import pandas as pd

import leads
import main as bot


def test_extraction_and_qualification():
    print("1. Testing contact, name/company, and lead scoring...")

    # Contact extraction
    c1 = leads.extract_contact_info("Reach me at somchai@abc.co.th or 081-234-5678, LINE: somchai_it")
    assert "Email: somchai@abc.co.th" in c1
    assert "Tel: 081-234-5678" in c1
    assert "LINE: somchai_it" in c1

    # Name & company parsing
    name, company = leads.parse_name_and_company("My name is Somchai from ABC Co., Ltd.")
    assert name == "Somchai"
    assert company == "ABC Co., Ltd."

    name_th, company_th = leads.parse_name_and_company("สมชาย บริษัท เอบีซี จำกัด")
    assert name_th == "สมชาย"
    assert company_th == "บริษัท เอบีซี จำกัด"

    # Lead qualification (Hot vs Warm vs Cold)
    hot_state = {"contact": "Tel: 0812345678", "products": ["FortiGate 60F"]}
    assert leads.qualify_lead(hot_state, "Need a quote for 10 units for our company") == "Hot"

    warm_state = {"contact": "Email: alice@test.com", "products": ["Safetica"]}
    assert leads.qualify_lead(warm_state, "Interested in Safetica") == "Warm"

    cold_state = {"contact": "", "products": ["Safetica"]}
    assert leads.qualify_lead(cold_state, "Just browsing") == "Cold"

    print("   [PASS] Extraction and scoring work as expected.")


def test_explicit_quote_flow_en():
    print("2. Testing explicit English quote flow & CSV export...")

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "test_leads.csv")
        state = leads.new_lead_state()
        memory = []

        # Turn 1: Trigger quote
        r1 = leads.handle_lead_turn(
            question="Can I get a quote for 10 units of FortiGate?",
            lead_state=state,
            memory=memory,
            active_product="FortiGate 60F",
            filepath=csv_path,
        )
        assert r1 is not None and state["stage"] == "ask_name"

        # Turn 2: Provide name & company
        r2 = leads.handle_lead_turn(
            question="Alice from Monster Tech",
            lead_state=state,
            memory=memory,
            active_product="FortiGate 60F",
            filepath=csv_path,
        )
        assert r2 is not None and state["stage"] == "ask_contact"
        assert state["name"] == "Alice"
        assert state["company"] == "Monster Tech"

        # Turn 3: Invalid contact -> should re-prompt
        r3_bad = leads.handle_lead_turn(
            question="just message me here",
            lead_state=state,
            memory=memory,
            active_product="FortiGate 60F",
            filepath=csv_path,
        )
        assert r3_bad is not None and state["stage"] == "ask_contact"

        # Turn 4: Valid contact -> Qty was already captured in Turn 1, so it should finalize immediately
        r4 = leads.handle_lead_turn(
            question="alice@monstertech.co.th",
            lead_state=state,
            memory=memory,
            active_product="FortiGate 60F",
            filepath=csv_path,
        )
        assert r4 is not None and state["stage"] == "idle"
        assert os.path.exists(csv_path)

        df_saved = pd.read_csv(csv_path, encoding="utf-8-sig")
        assert len(df_saved) == 1
        row = df_saved.iloc[0]
        assert row["Customer_Name"] == "Alice"
        assert row["Company"] == "Monster Tech"
        assert "alice@monstertech.co.th" in row["Contact_Info"]
        assert "FortiGate 60F" in row["Interested_Products"]
        assert row["Lead_Score"] == "Hot"
        assert row["Language"] == "EN"

    print("   [PASS] English quote flow and CSV export verified.")


def test_thai_soft_offer_and_decline_flow():
    print("3. Testing Thai soft-offer flow and user decline...")

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "test_leads_th.csv")
        state = leads.new_lead_state()
        memory = []

        # Simulate bot answer with "Contact for pricing"
        bot_answer = "• Safetica — ติดต่อสอบถาม / Contact for pricing"
        enriched_answer = leads.maybe_append_lead_offer(
            answer=bot_answer,
            question="Safetica ราคาเท่าไหร่",
            lead_state=state,
            active_product="Safetica",
        )
        assert state["stage"] == "offer_pending"
        assert "สนใจ" in enriched_answer

        # User accepts soft offer
        r1 = leads.handle_lead_turn("สนใจครับ", state, memory, "Safetica", filepath=csv_path)
        assert r1 is not None and state["stage"] == "ask_name"

        # User provides Thai name & company
        r2 = leads.handle_lead_turn("สมชาย บริษัท ทดสอบ จำกัด", state, memory, "Safetica", filepath=csv_path)
        assert r2 is not None and state["stage"] == "ask_contact"

        # User cancels mid-flow
        r3 = leads.handle_lead_turn("ไม่เป็นไรครับ ไว้ก่อน", state, memory, "Safetica", filepath=csv_path)
        assert r3 is not None and state["stage"] == "idle"
        assert not os.path.exists(csv_path)

    print("   [PASS] Thai soft-offer and mid-flow cancellation verified.")


def test_main_integration():
    print("4. Testing integration with main.process_question()...")

    lead_state = leads.new_lead_state()
    memory = []

    answer, prod, cat, engine = bot.process_question(
        question="I want to request a quote for bulk laptops",
        active_product=None,
        current_category=None,
        memory=memory,
        debug=False,
        lead_state=lead_state,
    )

    assert engine == "Lead Capture Engine"
    assert lead_state["stage"] == "ask_name"
    assert "Name" in answer

    print("   [PASS] main.process_question() routes to Lead Capture Engine properly.")


if __name__ == "__main__":
    test_extraction_and_qualification()
    test_explicit_quote_flow_en()
    test_thai_soft_offer_and_decline_flow()
    test_main_integration()
    print("\nAll lead capture tests passed!")