"""
auth/auth_routes.py
---------------------
Exposes the /login endpoint.

Flow:
1. Client sends user_name + password (as OAuth2 form data)
2. We check MySQL via authenticate_user()
3. If valid, we issue a JWT containing user_name + role
4. Client stores this token and sends it in the Authorization header
   on every future request (as "Bearer <token>")
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.db.mysql_connector import get_db
from backend.db.crud import authenticate_user
from backend.auth.jwt_handler import create_access_token
from backend.auth.schemas import Token

router = APIRouter(tags=["auth"])


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Login endpoint. Uses OAuth2PasswordRequestForm, which means the client
    must send this as form data (not JSON) with fields: username, password.

    This matches what FastAPI's built-in /docs "Authorize" button expects,
    so you get a working login button in the Swagger UI for free.
    """
    user = authenticate_user(db, form_data.username, form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user.user_name, "role": user.role.value}
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        role=user.role.value,
        user_name=user.user_name,
    )