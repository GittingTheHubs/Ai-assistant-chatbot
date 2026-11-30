"""
refresh_catalog.py
------------------
Rebuilds products_live.csv: the products that are on mon.co.th now, with
the store's current prices, variants and descriptions. Columns written by
enrich_products.py are kept from products_enriched.csv (never modified).

Run:  python refresh_catalog.py          then restart the bot
      python refresh_catalog.py --force  accept a drop of more than 20%

A failed or partial download leaves products_live.csv as it was.

shortcut: reads the public products.json, switch to a read-only Shopify
API token for production (the public page is rate limited).
"""

import json
import os
import sys
import time
import urllib.request

import pandas as pd

from build_dataset import html_to_text

STORE = "https://mon.co.th/products.json?limit=250&page={}"
SRC = "products_enriched.csv"
OUT = "products_live.csv"

CONTACT = "ติดต่อสอบถาม / Contact for pricing"
MAX_DROP = 0.2

# Enrichment labelled all of these "Other Software".
HARDWARE_TYPES = [
    ("Laptops", "Laptop"),
    ("Desktop", "Desktop Computer"),
    ("Display", "Monitor"),
]


def http_get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_live(get=http_get, sleep=time.sleep):
    """handle -> product for every page. Raises when any page fails."""
    live = {}
    page = 1
    while True:
        for attempt in range(1, 4):
            try:
                products = get(STORE.format(page))["products"]
                break
            except Exception:
                if attempt == 3:
                    raise
                sleep(15 * attempt)
        if not products:
            break
        before = len(live)
        live.update((p["handle"], p) for p in products)
        if len(live) == before:
            raise RuntimeError(f"page {page} repeats earlier products")
        page += 1
        sleep(3)
    if not live:
        raise RuntimeError("the store returned no products")
    return live


def baht(price):
    return f"{price:,.2f}" if 0 < price < 1 else f"{price:,.0f}"


def price_columns(prices):
    """A product whose highest price is 1 THB has a placeholder, not a price."""
    prices = [p for p in prices if p > 0]
    if not prices or max(prices) <= 1:
        return {"Price_Min": "", "Price_Max": "", "Price_Display": CONTACT}
    low, high = min(prices), max(prices)
    shown = baht(low) if low == high else f"{baht(low)} - {baht(high)}"
    return {"Price_Min": low, "Price_Max": high, "Price_Display": f"{shown} THB"}


def title_key(df):
    return df["Title"].str.strip().str.lower()


def merge_duplicates(df):
    """
    Products are looked up by title, so same-title rows would answer with
    the first one's price. Keep one row with the whole price range.
    """
    rows = []
    for _, group in df.groupby(title_key(df), sort=False):
        # NaN (contact for pricing) sorts last.
        cheapest = pd.to_numeric(group["Price_Min"], errors="coerce").sort_values().index[0]
        row = group.loc[cheapest].astype(object)
        if len(group) > 1:
            numbers = pd.to_numeric(
                pd.concat([group["Price_Min"], group["Price_Max"]]), errors="coerce"
            ).dropna()
            for column, value in price_columns(list(numbers)).items():
                row[column] = value
        rows.append(row)
    return pd.DataFrame(rows).reset_index(drop=True)


def build_live(enriched, live):
    """Returns (products for the bot, {report line: [titles]})."""
    report = {name: [] for name in (
        "price changed",
        "description changed (AI summary may be stale)",
        "sold out",
        "not on the store",
    )}
    rows = []
    for _, row in enriched.iterrows():
        product = live.get(row["Handle"])
        if product is None:
            report["not on the store"].append(row["Title"])
            continue

        # object: an all-text row rejects a number price.
        row = row.astype(object)
        variants = [(v["title"].strip(), float(v["price"])) for v in product["variants"]]
        columns = price_columns([price for _, price in variants])
        if columns["Price_Display"] != row["Price_Display"]:
            report["price changed"].append(
                f"{row['Title']}: {row['Price_Display']} -> {columns['Price_Display']}"
            )
        for column, value in columns.items():
            row[column] = value

        placeholder = columns["Price_Display"] == CONTACT
        row["Variants"] = " ; ".join(
            f"{name} = {CONTACT if placeholder or price <= 0 else baht(price) + ' THB'}"
            for name, price in variants
            if name != "Default Title"
        )

        description = html_to_text(product["body_html"])
        if "".join(description.split()) != "".join(str(row["Description"]).split()):
            report["description changed (AI summary may be stale)"].append(row["Title"])
        row["Title"] = product["title"].strip()
        row["Description"] = description

        if row["Product_Type"] == "Other Software":
            for category, product_type in HARDWARE_TYPES:
                if category in row["Category"]:
                    row["Product_Type"] = product_type

        if not any(v["available"] for v in product["variants"]):
            report["sold out"].append(row["Title"])
        rows.append(row)

    known = set(enriched["Handle"])
    report["new, needs enrich_products.py"] = [
        p["title"] for handle, p in live.items() if handle not in known
    ]
    if not rows:
        raise RuntimeError("no catalog product is on the store")
    df = pd.DataFrame(rows).reset_index(drop=True)
    report["same title merged"] = sorted(set(df["Title"][title_key(df).duplicated()]))
    return merge_duplicates(df), report


def save(df, path=OUT, force=False):
    """Replace the file in one step; refuse a suspicious drop."""
    if os.path.exists(path) and not force:
        old = len(pd.read_csv(path, encoding="utf-8-sig"))
        if len(df) < old * (1 - MAX_DROP):
            raise RuntimeError(
                f"{old} -> {len(df)} products. Nothing written; use --force if this is right."
            )
    df.to_csv(path + ".tmp", index=False, encoding="utf-8-sig")
    os.replace(path + ".tmp", path)


def main():
    enriched = pd.read_csv(SRC, encoding="utf-8-sig").fillna("")
    previous = (
        set(pd.read_csv(OUT, encoding="utf-8-sig")["Title"])
        if os.path.exists(OUT)
        else None
    )
    df, report = build_live(enriched, fetch_live())
    save(df, force="--force" in sys.argv)

    print(f"Wrote {OUT}: {len(df)} products")
    if previous is not None:
        report["added since last refresh"] = sorted(set(df["Title"]) - previous)
        report["removed since last refresh"] = sorted(previous - set(df["Title"]))
    for name, titles in report.items():
        print(f"\n{name}: {len(titles)}")
        # These two are long and expected; the rest needs a look.
        if name not in ("not on the store", "sold out"):
            for title in titles:
                print(f"  {title}")
    print("\nRestart the bot to load the new catalog.")


if __name__ == "__main__":
    main()
