"""
Before retrieval, if there IS history, we ask Gemini to rewrite the
latest question into a standalone question that carries its own
context (e.g. "How many leaves are pending?" + history about Rajesh
-> "How many leaves does Rajesh have pending?").

This rewritten version is what gets embedded and searched — NOT the
original question — so retrieval actually finds the right chunks.
"""

from backend.chat.session_store import Turn
from backend.rag.gemini_client import generate_answer


def condense_query(history: list[Turn], latest_question: str) -> str:
    """
    If there's no history yet, there's nothing to condense — just
    return the question as-is (saves an unnecessary Gemini call).
    """
    if not history:
        return latest_question

    history_text = "\n".join(
        f"User: {turn.question}\nAssistant: {turn.answer}" for turn in history
    )

    prompt = f"""Given the conversation history and a follow-up question, rewrite the
follow-up question to be a standalone question that includes all necessary
context from the history. Do not answer the question — only rewrite it.
If the follow-up question is already standalone and doesn't depend on the
history, return it unchanged.

Conversation history:
{history_text}

Follow-up question: {latest_question}

Standalone question:"""

    rewritten = generate_answer(prompt)
    return rewritten.strip()