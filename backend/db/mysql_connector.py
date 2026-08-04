"""
db/mysql_connector.py
----------------------
Sets up the SQLAlchemy engine and session that the rest of the app
uses to talk to MySQL. Nothing in this file is business logic —
it's just plumbing.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from backend.config import settings

# The "engine" manages the actual connection pool to MySQL
engine = create_engine(settings.MYSQL_URL, pool_pre_ping=True)

# SessionLocal is a factory that creates new DB sessions when called
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base is what all ORM models (like User) will inherit from
Base = declarative_base()


def get_db():
    """
    FastAPI dependency that provides a DB session to a route,
    and guarantees it gets closed afterwards, even if an error occurs.

    Usage in a route:
        from fastapi import Depends
        from backend.db.mysql_connector import get_db

        @router.get("/something")
        def some_route(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()