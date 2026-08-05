"""
vectorstore/chroma_client.py
------------------------------
Sets up a single, shared Chroma client + collection that the rest
of the app uses. Chroma persists data to disk (CHROMA_PERSIST_DIR),
so once you ingest documents, they survive server restarts.
"""

import chromadb
from backend.config import settings

# PersistentClient writes data to disk instead of keeping it only in memory
_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

COLLECTION_NAME = "company_documents"


def get_collection():
    """
    Returns the single Chroma collection used for all departments.
    We store ALL departments in one collection and separate them
    using metadata (department field) + a filter at query time,
    rather than creating a separate collection per department.

    Why one collection instead of five?
    - C-Level / "ALL" access becomes a single query with no filter,
      instead of querying 5 collections and merging results.
    - Adding a new department later doesn't require new collection
      plumbing anywhere else in the code.
    """
    return _client.get_or_create_collection(name=COLLECTION_NAME)


def delete_collection():
    """
    Deletes the collection entirely, if it exists. Used by the
    ingestion script to rebuild from scratch on every run, so other
    modules never need to import the private `_client` directly.
    Safe to call even if the collection doesn't exist yet.
    """
    try:
        _client.delete_collection(name=COLLECTION_NAME)
    except Exception:
        pass