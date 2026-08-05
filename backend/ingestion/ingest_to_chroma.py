"""
ingestion/ingest_to_chroma.py
--------------------------------
The orchestration script that ties everything together:

    data/*.md, data/*.csv
        -> loader.py      (read files)
        -> chunker.py      (split into chunks)
        -> embedder.py     (turn text into vectors)
        -> chroma_client   (store vectors + metadata)

Run this ONCE whenever you add/change documents in data/:

    uv run python -m backend.ingestion.ingest_to_chroma

Safe to re-run: it wipes and rebuilds the collection each time,
so you never end up with stale or duplicate chunks.
"""

from typing import Any, cast

from backend.ingestion.loader import load_all_documents
from backend.ingestion.chunker import chunk_documents
from backend.ingestion.embedder import embed_texts
from backend.vectorstore.chroma_client import get_collection, delete_collection, COLLECTION_NAME


def rebuild_collection():
    """
    Deletes the existing collection (if any) and creates a fresh one.
    This guarantees ingestion is idempotent — re-running it never
    leaves behind chunks from files you've since deleted or edited.
    """
    delete_collection()
    print(f"[info] Existing collection '{COLLECTION_NAME}' cleared (if it existed).")
    return get_collection()


def ingest():
    print("[1/4] Loading documents from data/ ...")
    raw_docs = load_all_documents()
    print(f"       Loaded {len(raw_docs)} raw documents.")

    print("[2/4] Chunking documents ...")
    chunks = chunk_documents(raw_docs)
    print(f"       Produced {len(chunks)} chunks.")

    if not chunks:
        print("No chunks produced — check that data/ has files in it. Aborting.")
        return

    print("[3/4] Generating embeddings (this may take a moment the first time) ...")
    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)

    print("[4/4] Storing in Chroma ...")
    collection = rebuild_collection()

    metadatas = []
    for c in chunks:
        meta = {"department": c.department, "source": c.source}
        if c.row_id:
            meta["row_id"] = c.row_id
        metadatas.append(meta)

    collection.add(
        ids=[c.chunk_id for c in chunks],
        embeddings=cast(Any, embeddings),
        documents=texts,
        metadatas=metadatas,
    )

    print(f"\nDone. {len(chunks)} chunks stored in Chroma collection '{COLLECTION_NAME}'.")


if __name__ == "__main__":
    ingest()