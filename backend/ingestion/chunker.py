"""
ingestion/chunker.py
----------------------
Turns RawDocuments into Chunks ready for embedding.

Two different strategies, based on file type:
- CSV rows: already small and atomic (one row = one fact), so each
  row becomes exactly ONE chunk, unchanged. This was a deliberate
  choice for precise lookups (e.g. "what did employee E123 get
  reimbursed for on Jan 15") rather than blended summaries.
- Markdown: can be long free-flowing text, so we split it into
  smaller overlapping chunks so embeddings stay focused and
  retrieval can pinpoint the relevant section instead of matching
  an entire multi-page document.
"""

from dataclasses import dataclass
from backend.ingestion.loader import RawDocument

CHUNK_SIZE = 800          # characters per markdown chunk
CHUNK_OVERLAP = 100       # overlap between consecutive chunks, preserves context across the split


@dataclass
class Chunk:
    """
    A single unit that will be embedded and stored in Chroma.
    - text: the actual content to embed
    - department: metadata used for RBAC filtering at query time
    - source: which file this came from (for citing sources in the answer)
    - chunk_id: unique id for this chunk within Chroma
    - row_id: for csv-derived chunks, this row's own ID value (e.g.
      "FINEMP1000"), used for precise exact-match lookups. None for
      markdown chunks.
    """
    text: str
    department: str
    source: str
    chunk_id: str
    row_id: str | None = None


def split_markdown_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """
    Simple sliding-window splitter. Splits on paragraph boundaries
    where possible so chunks don't cut a sentence in half mid-word.
    """
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = f"{current}\n\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            # If a single paragraph is itself bigger than chunk_size,
            # hard-split it so we never produce an oversized chunk.
            if len(para) > chunk_size:
                for i in range(0, len(para), chunk_size - overlap):
                    chunks.append(para[i:i + chunk_size])
                current = ""
            else:
                current = para

    if current:
        chunks.append(current)

    return chunks


def chunk_documents(raw_docs: list[RawDocument]) -> list[Chunk]:
    """
    Converts a list of RawDocuments into a flat list of Chunks,
    each tagged with a unique chunk_id, ready for embedding.
    """
    all_chunks: list[Chunk] = []
    counter = 0

    for doc in raw_docs:
        if doc.kind == "csv_row":
            # One row -> one chunk, no splitting.
            counter += 1
            all_chunks.append(
                Chunk(
                    text=doc.content,
                    department=doc.department,
                    source=doc.source,
                    chunk_id=f"{doc.source}-{counter}",
                    row_id=doc.row_id,
                )
            )

        elif doc.kind == "markdown":
            pieces = split_markdown_text(doc.content)
            for piece in pieces:
                counter += 1
                all_chunks.append(
                    Chunk(
                        text=piece,
                        department=doc.department,
                        source=doc.source,
                        chunk_id=f"{doc.source}-{counter}",
                    )
                )

    return all_chunks