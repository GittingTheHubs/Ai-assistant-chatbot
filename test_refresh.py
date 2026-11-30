"""
test_refresh.py
---------------
Offline tests for refresh_catalog.py and vector_sync.py.

Run:  python test_refresh.py
"""

import os
import tempfile
from types import SimpleNamespace

import pandas as pd

import refresh_catalog as rc
from vector_sync import sync

COLUMNS = list(pd.read_csv(rc.SRC, encoding="utf-8-sig", nrows=0).columns)


def row(handle, title, **extra):
    return {**dict.fromkeys(COLUMNS, ""), "Handle": handle, "Title": title, **extra}


def product(handle, title, *prices, body="", available=True):
    names = ["Default Title"] if len(prices) == 1 else [f"v{i}" for i in range(len(prices))]
    return {
        "handle": handle,
        "title": title,
        "body_html": body,
        "variants": [
            {"title": n, "price": str(p), "available": available}
            for n, p in zip(names, prices)
        ],
    }


def build(rows, products):
    return rc.build_live(pd.DataFrame(rows), {p["handle"]: p for p in products})


def raises(function, *args):
    try:
        function(*args)
    except Exception:
        return True
    return False


def show(*prices):
    return rc.price_columns(prices)["Price_Display"]


def test_prices():
    assert show(100) == "100 THB"
    assert show(100, 2500) == "100 - 2,500 THB"
    assert show(0, 95000) == "95,000 THB"
    for placeholder in [(0,), (1,), (0, 1), (1, 1)]:
        assert show(*placeholder) == rc.CONTACT
    # Amazon S3 really charges 0.5 and 1 THB per GB.
    assert show(0.5, 1, 250) == "0.50 - 250 THB"


def test_build():
    df, report = build(
        [
            row("a", "A", Price_Display="10 THB", Summary_TH="สรุป", Description="old"),
            row("b", "B"),
            row("c", "C", Price_Display="90 THB"),
            row("l", "L", Category="Computing, Laptops", Product_Type="Other Software"),
        ],
        [
            product("a", "A", 20, body="<p>new</p>"),
            product("c", "C", 0),
            product("l", "L", 5000, available=False),
            product("n", "New", 5),
        ],
    )
    a, c, laptop = (df[df.Handle == h].iloc[0] for h in "acl")
    assert (a.Price_Display, a.Description, a.Summary_TH) == ("20 THB", "new", "สรุป")
    assert set(df.Handle) == {"a", "c", "l"}
    assert c.Price_Display == rc.CONTACT
    assert laptop.Product_Type == "Laptop"
    assert report["new, needs enrich_products.py"] == ["New"]
    assert report["sold out"] == ["L"] and report["not on the store"] == ["B"]

    # A product that returns to the store returns to the bot.
    df, _ = build([row("b", "B")], [product("b", "B", 7)])
    assert list(df.Handle) == ["b"]

    assert raises(build, [row("b", "B")], [product("z", "Z", 7)])


def test_variants():
    df, _ = build([row("a", "A")], [product("a", "A", 9600, 0)])
    assert df.iloc[0].Variants == f"v0 = 9,600 THB ; v1 = {rc.CONTACT}"
    df, _ = build([row("a", "A")], [product("a", "A", 1, 1)])
    assert "1 THB" not in df.iloc[0].Variants


def test_duplicates():
    df, report = build(
        [row("x3", "Dup"), row("x0", "dup "), row("x1", "Dup"), row("y", "Other")],
        [
            product("x3", "Dup", 2875),
            product("x0", "dup ", 0),
            product("x1", "Dup", 2500),
            product("y", "Other", 5),
        ],
    )
    assert len(df) == 2
    assert (df.iloc[0].Handle, df.iloc[0].Price_Display) == ("x1", "2,500 - 2,875 THB")
    assert report["same title merged"]


def test_fetch():
    pages = {1: [product("a", "A", 1)], 2: [product("b", "B", 1)], 3: []}
    quiet = [].append

    def page_of(url):
        return int(url.rsplit("=", 1)[1])

    def good(url):
        return {"products": pages[page_of(url)]}

    assert set(rc.fetch_live(good, quiet)) == {"a", "b"}

    calls = []

    def flaky(url):
        calls.append(url)
        if len(calls) == 2:
            raise OSError("429")
        return good(url)

    assert set(rc.fetch_live(flaky, quiet)) == {"a", "b"}

    def broken(url):
        if page_of(url) == 2:
            raise OSError("429")
        return good(url)

    assert raises(rc.fetch_live, broken, quiet), "a missing page must stop the refresh"
    assert raises(rc.fetch_live, lambda url: {"products": []}, quiet)
    assert raises(rc.fetch_live, lambda url: {"errors": "x"}, quiet)
    assert raises(rc.fetch_live, lambda url: {"products": pages[1]}, quiet), "endless pages"


def test_save():
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "live.csv")

        def frame(n):
            return pd.DataFrame({"Title": [f"t{i}" for i in range(n)]})

        def size():
            return len(pd.read_csv(path, encoding="utf-8-sig"))

        rc.save(frame(10), path)
        rc.save(frame(8), path)
        assert size() == 8
        assert raises(rc.save, frame(6), path) and size() == 8
        rc.save(frame(6), path, True)
        assert size() == 6 and os.listdir(folder) == ["live.csv"]


class Store:
    def __init__(self):
        self.docs = {}
        self.embedded = []

    def get(self, include):
        return {"ids": list(self.docs), "metadatas": list(self.docs.values())}

    def delete(self, ids):
        for doc_id in ids:
            del self.docs[doc_id]

    def add_documents(self, documents):
        for d in documents:
            self.docs[d.id] = dict(d.metadata)
            self.embedded.append(d.id)


def docs(**prices):
    return [
        SimpleNamespace(id=h, page_content=h, metadata={"price": p})
        for h, p in prices.items()
    ]


def test_sync():
    store = Store()
    store.docs = {"0": {"price": "old row-number id"}}
    assert sync(store, docs(a=1, b=2)) == (2, 1)
    assert sync(store, docs(a=1, b=2)) == (0, 0)
    store.embedded.clear()
    assert sync(store, docs(a=1, b=3)) == (1, 0) and store.embedded == ["b"]
    assert sync(store, docs(b=3)) == (0, 1)
    del store.docs["b"]  # interrupted build
    assert sync(store, docs(b=3)) == (1, 0)


def test_committed_file():
    live = pd.read_csv(rc.OUT, encoding="utf-8-sig").fillna("")
    assert list(live.columns) == COLUMNS
    assert not rc.title_key(live).duplicated().any()
    assert not live.Handle.duplicated().any()
    assert set(live.Handle) <= set(pd.read_csv(rc.SRC, encoding="utf-8-sig").Handle)
    assert not live.Price_Display.isin(["0 THB", "1 THB"]).any()


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(f"ok  {name}")
