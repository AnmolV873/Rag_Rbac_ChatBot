"""
db/crud.py
----------
CRUD = Create, Read, Update, Delete.
This file holds all the direct database read/write functions
related to users, so routes never write raw queries themselves.
"""

from sqlalchemy.orm import Session
from passlib.context import CryptContext

from backend.db.models import User

# Used to securely hash and verify passwords (bcrypt algorithm)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_user_by_username(db: Session, user_name: str) -> User | None:
    """Fetch a single user by their login username."""
    return db.query(User).filter(User.user_name == user_name).first()


def hash_password(plain_password: str) -> str:
    """Turn a plain text password into a secure hash for storage."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Check a plain text password against the stored hash."""
    return pwd_context.verify(plain_password, password_hash)


def authenticate_user(db: Session, user_name: str, password: str) -> User | None:
    """
    Full login check:
    1. Find the user by username
    2. Verify their password
    Returns the User object if valid, otherwise None.
    """
    user = get_user_by_username(db, user_name)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_user(db: Session, user_name: str, employee_id: str, password: str, role: str) -> User:
    """
    Create a new user record with a securely hashed password.
    Useful for the seed script or an admin 'add user' route later.
    """
    new_user = User(
        user_name=user_name,
        employee_id=employee_id,
        password_hash=hash_password(password),
        role=role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
