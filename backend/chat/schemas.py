"""
chat/schemas.py
------------------
Request/response shapes for POST /chat.
"""

from pydantic import BaseModel


class ChatRequest(BaseModel):
    query: str


class SourceReference(BaseModel):
    source: str
    department: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceReference]