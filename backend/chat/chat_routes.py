"""
chat/chat_routes.py
----------------------
The actual /chat endpoint. Orchestrates: session history -> query
rewriting -> RBAC-filtered retrieval -> prompt building -> Gemini ->
save turn to history -> respond.

Still intentionally thin — all the real logic lives in rag/ and
chat/session_store.py, this file just wires it together per-request.
"""

from fastapi import APIRouter, Depends

from backend.auth.dependencies import get_current_user
from backend.auth.schemas import CurrentUser
from backend.rag.retriever import retrieve_chunks
from backend.rag.prompt_builder import build_prompt
from backend.rag.gemini_client import generate_answer
from backend.rag.query_rewriter import condense_query
from backend.chat.schemas import ChatRequest, ChatResponse, SourceReference
from backend.chat.session_store import get_history, add_turn, clear_history

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, user: CurrentUser = Depends(get_current_user)):
    """
    Protected route — requires a valid JWT (Authorization: Bearer <token>).
    The user's role (from their token, NOT from the request body — this
    is important, a user can never claim a different role in the request)
    determines which documents can be retrieved.
    """
    history = get_history(user.user_name)

    # Rewrite the question into a standalone version if there's prior
    # context (e.g. "how many are pending?" -> "how many leaves does
    # Rajesh have pending?"). If there's no history yet, this just
    # returns the original question unchanged.
    standalone_query = condense_query(history, request.query)

    # ID tokens (e.g. FINEMP1000) are extracted from the FULL
    # conversation (history + current question), not just the
    # rewritten query — the rewriter can drop the original ID in
    # favor of a more recently mentioned noun (e.g. a department
    # name), which would otherwise break precise follow-ups like
    # "what is their location".
    history_text = " ".join(f"{t.question} {t.answer}" for t in history)
    id_context = f"{history_text} {request.query}"

    chunks = retrieve_chunks(query=standalone_query, role=user.role, id_context=id_context)

    prompt = build_prompt(query=standalone_query, chunks=chunks)

    answer = generate_answer(prompt)

    # Save this turn using the ORIGINAL question (not the rewritten one)
    # so history reads naturally if you ever display it back to the user.
    add_turn(user.user_name, question=request.query, answer=answer)

    sources = [
        SourceReference(source=c.source, department=c.department)
        for c in chunks
    ]

    return ChatResponse(answer=answer, sources=sources)


@router.post("/chat/new")
def new_chat(user: CurrentUser = Depends(get_current_user)):
    """
    Clears this user's conversation history. Wire this to a
    'New chat' button in Streamlit so users can intentionally
    start a fresh context.
    """
    clear_history(user.user_name)
    return {"status": "ok", "message": "Conversation history cleared"}