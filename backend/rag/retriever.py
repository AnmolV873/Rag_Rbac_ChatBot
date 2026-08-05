"""
rag/retriever.py
------------------
THIS is where RBAC actually gets enforced. Everything before this
(auth, RBAC mapping, ingestion) was setup — this is the file that
uses it all together.

HYBRID RETRIEVAL:
Pure vector (semantic) search is bad at exact-match lookups like IDs,
employee codes, or exact names — structurally similar rows look nearly
identical to an embedding model. So alongside normal vector search, we
detect ID-like tokens (e.g. FINEMP1000) and do a PRECISE metadata
equality lookup: "find the row whose row_id metadata field equals
this exact value" — not a substring text search. Substring search was
tried first and rejected: it also matched rows that merely REFERENCED
the ID (e.g. a manager_id column), causing noisy, oversized results.

ID tokens are extracted from the full conversation context (history +
current question), not just the rewritten standalone query — because
the query rewriter can sometimes drop the original ID in favor of a
more recently mentioned noun (e.g. a department name), which would
otherwise cause a precise follow-up like "what is their location" to
lose track of which employee "their" refers to.
"""

import re
from dataclasses import dataclass

from backend.ingestion.embedder import embed_text
from backend.vectorstore.chroma_client import get_collection
from backend.rbac.access_control import get_allowed_departments, ALL_DEPARTMENTS

TOP_K = 5  # how many chunks to retrieve per query via vector search

# Matches tokens like FINEMP1000, EMP123 — letters followed by digits.
# Tune this if your real ID formats differ (e.g. hyphens: FIN-1000).
ID_TOKEN_PATTERN = re.compile(r"\b[A-Za-z]{2,}\d{2,}\b")


@dataclass
class RetrievedChunk:
    text: str
    source: str
    department: str


def extract_id_tokens(text: str) -> list[str]:
    """Pulls out anything that looks like an ID/code from the given text."""
    return list(dict.fromkeys(ID_TOKEN_PATTERN.findall(text)))  # de-duped, order preserved


def _build_department_filter(role: str) -> dict | None:
    allowed = get_allowed_departments(role)
    if allowed == ALL_DEPARTMENTS:
        return None
    return {"department": {"$in": allowed}}


def _combine_filters(department_filter: dict | None, extra: dict) -> dict:
    if department_filter is None:
        return extra
    return {"$and": [department_filter, extra]}


def _vector_search(query: str, where_filter: dict | None, top_k: int) -> list[RetrievedChunk]:
    query_embedding = embed_text(query)
    collection = get_collection()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_filter,
    )

    documents = results.get("documents") or [[]]
    metadatas = results.get("metadatas") or [[]]

    chunks: list[RetrievedChunk] = []
    for text, meta in zip(documents[0], metadatas[0]):
        chunks.append(
            RetrievedChunk(
                text=str(text),
                source=str(meta.get("source", "unknown")),
                department=str(meta.get("department", "unknown")),
            )
        )
    return chunks


def _exact_match_search(id_tokens: list[str], where_filter: dict | None) -> list[RetrievedChunk]:
    """
    For each ID-like token, does a PRECISE metadata equality lookup on
    the row_id field (set during ingestion for CSV rows). This only
    matches rows that ARE that ID — not rows that merely mention it
    elsewhere (e.g. as a manager_id reference).
    """
    if not id_tokens:
        return []

    collection = get_collection()
    chunks: list[RetrievedChunk] = []

    for token in id_tokens:
        row_filter = _combine_filters(where_filter, {"row_id": token})
        results = collection.get(where=row_filter)

        documents = results.get("documents") or []
        metadatas = results.get("metadatas") or []

        for text, meta in zip(documents, metadatas):
            chunks.append(
                RetrievedChunk(
                    text=str(text),
                    source=str(meta.get("source", "unknown")),
                    department=str(meta.get("department", "unknown")),
                )
            )

    return chunks


def retrieve_chunks(
    query: str,
    role: str,
    id_context: str | None = None,
    top_k: int = TOP_K,
) -> list[RetrievedChunk]:
    """
    Hybrid retrieval, restricted to the departments this role is
    allowed to access:
      1. Exact metadata match for any ID-like tokens found in
         `id_context` (falls back to `query` if not provided) —
         catches precise lookups vector search tends to miss, and
         survives query-rewriting dropping the ID from the search text.
      2. Vector (semantic) search on `query` for general meaning-based
         matches.
    Results are merged and de-duplicated, exact matches first.
    """
    where_filter = _build_department_filter(role)

    id_tokens = extract_id_tokens(id_context if id_context is not None else query)
    exact_chunks = _exact_match_search(id_tokens, where_filter)

    vector_chunks = _vector_search(query, where_filter, top_k)

    seen: set[tuple[str, str]] = set()
    merged: list[RetrievedChunk] = []

    for chunk in exact_chunks + vector_chunks:
        key = (chunk.source, chunk.text)
        if key not in seen:
            seen.add(key)
            merged.append(chunk)

    return merged