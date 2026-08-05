"""
ingestion/embedder.py
------------------------
Wraps a local sentence-transformers model to turn text into vectors
(embeddings). This runs entirely on your machine — no API calls,
no cost, no rate limits. Only text GENERATION later uses Gemini.

The model downloads once (a few hundred MB) the first time you run
this, then it's cached locally for all future runs.
"""

from sentence_transformers import SentenceTransformer

# all-MiniLM-L6-v2 is a well-regarded, fast, small embedding model —
# a strong default for RAG projects like this one.
MODEL_NAME = "all-MiniLM-L6-v2"

# Loaded once at import time and reused everywhere, so we don't
# reload this model from disk on every single embedding call.
_model = SentenceTransformer(MODEL_NAME)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Converts a list of strings into a list of embedding vectors.
    Used both during ingestion (embedding chunks) and at query
    time (embedding the user's question).
    """
    embeddings = _model.encode(texts, show_progress_bar=False)
    return embeddings.tolist()


def embed_text(text: str) -> list[float]:
    """Convenience wrapper for embedding a single string (e.g. a user query)."""
    return embed_texts([text])[0]