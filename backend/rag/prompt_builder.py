"""
rag/prompt_builder.py
------------------------
Takes the user's question + retrieved chunks and assembles the
final prompt text that gets sent to Gemini.

Keeping this in its own file (instead of inlining string building
in gemini_client.py or chat_routes.py) means you can tune HOW the
model is instructed to answer without touching retrieval or the
API call code at all.
"""

from backend.rag.retriever import RetrievedChunk


def build_prompt(query: str, chunks: list[RetrievedChunk]) -> str:
    """
    Builds a prompt that:
    - Gives Gemini the retrieved context, each piece labeled with its source
    - Instructs it to answer ONLY from that context (reduces hallucination)
    - Instructs it to say so if the context doesn't contain the answer,
      instead of guessing
    """
    if not chunks:
        context_block = "No relevant company documents were found for this query."
    else:
        context_block = "\n\n".join(
            f"[Source: {c.source} | Department: {c.department}]\n{c.text}"
            for c in chunks
        )

    prompt = f"""You are an internal company assistant. Answer the user's question
using ONLY the context provided below. Do not use outside knowledge.

Answer in a direct, natural, conversational way — the way a helpful
colleague would. Do NOT start with phrases like "Based on the provided
context" or "According to the documents" — just answer the question
directly. Do NOT include inline citations like "[Source: ...]" in your
answer text; sources are already shown separately to the user.

If the context does not contain enough information to answer, say so
clearly and briefly, without guessing.

--- CONTEXT ---
{context_block}
--- END CONTEXT ---

Question: {query}

Answer:"""

    return prompt