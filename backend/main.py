"""
main.py
-------
Entry point for the FastAPI application.

Run this with:
    uv run uvicorn backend.main:app --reload

Then open http://127.0.0.1:8000/docs to see the interactive API docs
that FastAPI generates automatically.
"""

from fastapi import FastAPI
from backend.config import validate_settings
from backend.auth.auth_routes import router as auth_router
from backend.chat.chat_routes import router as chat_router

# Check .env is complete before the app even starts
validate_settings()

app = FastAPI(
    title="Internal RBAC RAG Chatbot",
    description="A role-based access controlled chatbot over company documents",
    version="0.1.0",
)

app.include_router(auth_router)
app.include_router(chat_router)


@app.get("/")
def health_check():
    """
    Simple route to confirm the server is running.
    Visit http://127.0.0.1:8000/ in your browser after starting the server.
    """
    return {"status": "ok", "message": "RBAC RAG Chatbot API is running"}


# Routers will be added here as we build each feature, e.g.:
#
# from backend.auth.auth_routes import router as auth_router
# from backend.chat.chat_routes import router as chat_router
#
# app.include_router(auth_router)
# app.include_router(chat_router)