"""
auth/schemas.py
----------------
Pydantic models define the shape of request/response data.
FastAPI uses these to validate incoming data automatically and
to generate the interactive docs at /docs.
"""

from pydantic import BaseModel


class Token(BaseModel):
    """What the /login route returns on success."""
    access_token: str
    token_type: str = "bearer"
    role: str
    user_name: str


class CurrentUser(BaseModel):
    """Represents the logged-in user, decoded from the JWT payload."""
    user_name: str
    role: str