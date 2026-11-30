import os
import shutil

import pandas as pd
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings


SRC = "products_enriched.csv"

# Override with the EMBED_MODEL env var (eval/recall_at_k.py compares
# models). Each model keeps its own DB: vectors from different models
# cannot share one collection.
# bge-m3 reads Thai; mxbai-embed-large did not (Thai hit@5 26/27 vs 7/27,
# eval/recall_at_k.py). First run builds its DB: `ollama pull bge-m3` first.
EMBED_MODEL = os.environ.get("EMBED_MODEL", "bge-m3")
DB_LOCATION = (
    "./chroma_v2_db"
    if EMBED_MODEL == "mxbai-embed-large"
    else f"./chroma_{EMBED_MODEL.replace(':', '_').replace('-', '_')}_db"
)

# IMPORTANT:
# Set True ONCE if you want to rebuild the database after changing
# products_enriched.csv or changing the embedding/content structure.
REBUILD_DB = False

DESC_CHARS = 1500


# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv(SRC, encoding="utf-8-sig").fillna("")

print(f"Loaded {len(df)} products, {len(df.columns)} columns")


# ============================================================
# EMBEDDING MODEL
# ============================================================

# Set EMBED_ON_CPU=1 when the GPU cannot hold bge-m3 and qwen2.5:7b together
# (6 GB): otherwise Ollama swaps the two models on every question.
embeddings = OllamaEmbeddings(
    model=EMBED_MODEL,
    num_gpu=0 if os.environ.get("EMBED_ON_CPU") == "1" else None,
)


# ============================================================
# REBUILD VECTOR DATABASE
# ============================================================

if REBUILD_DB and os.path.exists(DB_LOCATION):
    print("Deleting old database...")
    shutil.rmtree(DB_LOCATION)


# ============================================================
# BUILD SEARCH CONTENT
# ============================================================

def build_content(row):
    """
    Put important semantic information first.
    Keep the large description at the end and truncate it.
    """

    parts = [
        f"Product: {row['Title']}"
    ]

    def add(label, key):
        val = str(row.get(key, "")).strip()

        if val:
            parts.append(
                f"{label}: {val}"
            )

    # Important semantic information first
    add("Summary", "Summary_TH")
    add("Summary (EN)", "Summary_EN")
    add("Category", "Category")
    add("Product Type", "Product_Type")
    add("Best For", "Best_For")
    add("Organization Size", "Org_Size")
    add("Deployment", "Deployment")
    add("Key Features", "Features")
    add("Keywords", "Keywords")
    add("Vendor", "Vendor")
    add("Price", "Price_Display")

    # Pricing tiers
    variants = str(
        row.get("Variants", "")
    ).strip()

    if variants:
        parts.append(
            f"Pricing Tiers: {variants[:800]}"
        )

    # Description LAST
    desc = str(
        row.get("Description", "")
    ).strip()

    if desc:
        parts.append(
            f"Details: {desc[:DESC_CHARS]}"
        )

    return "\n".join(parts)


# ============================================================
# CREATE DOCUMENTS
# ============================================================

documents = []

for i, row in df.iterrows():

    title = str(
        row.get("Title", "")
    ).strip()

    if not title:
        continue

    documents.append(
        Document(
            page_content=build_content(row),

            metadata={
                "title": title,

                "vendor": str(
                    row.get("Vendor", "")
                ),

                "category": str(
                    row.get("Category", "")
                ),

                "product_type": str(
                    row.get("Product_Type", "")
                ),

                "best_for": str(
                    row.get("Best_For", "")
                ),

                "deployment": str(
                    row.get("Deployment", "")
                ),

                "price": str(
                    row.get("Price_Display", "")
                ),

                "url": str(
                    row.get("URL", "")
                ),
            },

            id=str(i),
        )
    )


print(
    f"Documents created: {len(documents)}"
)


# ============================================================
# CHROMA VECTOR STORE
# ============================================================

vector_store = Chroma(
    collection_name="product_database_v2",
    persist_directory=DB_LOCATION,
    embedding_function=embeddings,
)


# ============================================================
# BUILD DATABASE IF EMPTY
# ============================================================

# != instead of == 0: an interrupted build leaves a partial collection.
if vector_store._collection.count() != len(documents):

    vector_store.reset_collection()

    print("Building vector database...")

    batch_size = 25

    for i in range(
        0,
        len(documents),
        batch_size
    ):

        batch = documents[
            i:i + batch_size
        ]

        print(
            f"  Embedding {i + 1} - "
            f"{min(i + batch_size, len(documents))}"
        )

        vector_store.add_documents(
            batch
        )

    print("Done!")

else:

    print(
        "Database already exists. "
        "Skipping embedding."
    )


print(
    "Documents in database:",
    vector_store._collection.count()
)


# ============================================================
# RETRIEVER
# ============================================================

retriever = vector_store.as_retriever(
    # MMR filled the context with unrelated products: precision@5 on
    # eval/thai_queries.csv was 32% with MMR, 62% with similarity.
    search_type="similarity",

    search_kwargs={
        "k": 6,
    },
)