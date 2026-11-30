"""Keep a vector store equal to a list of documents, embedding only changes."""

import hashlib
import json

BATCH = 25


def fingerprint(document):
    data = json.dumps(
        [document.page_content, document.metadata], ensure_ascii=False, sort_keys=True
    )
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def sync(store, documents):
    """Returns (embedded, deleted). Safe to rerun after an interruption."""
    have = store.get(include=["metadatas"])
    stored = {
        doc_id: (metadata or {}).get("hash")
        for doc_id, metadata in zip(have["ids"], have["metadatas"])
    }

    changed = []
    for document in documents:
        digest = fingerprint(document)
        if stored.get(document.id) != digest:
            document.metadata["hash"] = digest
            changed.append(document)

    gone = list(set(stored) - {document.id for document in documents})
    if gone:
        store.delete(ids=gone)

    for start in range(0, len(changed), BATCH):
        print(f"  Embedding {start + 1} - {min(start + BATCH, len(changed))} of {len(changed)}")
        store.add_documents(changed[start:start + BATCH])

    return len(changed), len(gone)
