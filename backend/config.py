"""
config.py
---------
Central place to load all environment variables (from .env) so that
no other file in the project has to call os.getenv() directly.

Import settings like this from anywhere in the backend:
    from backend.config import settings
    settings.GOOGLE_API_KEY
"""

import os
from dotenv import load_dotenv

# Load variables from the .env file into the environment
load_dotenv()


class Settings:
    # --- Gemini ---
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")

    # --- MySQL ---
    MYSQL_URL: str = os.getenv("MYSQL_URL", "")

    # --- JWT ---
    JWT_SECRET: str = os.getenv("JWT_SECRET", "")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))

    # --- Chroma ---
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")


# A single shared instance — import this everywhere instead of creating new ones
settings = Settings()


# Fail fast if critical secrets are missing, so you don't debug this later
def validate_settings():
    missing = []
    if not settings.GOOGLE_API_KEY:
        missing.append("GOOGLE_API_KEY")
    if not settings.MYSQL_URL:
        missing.append("MYSQL_URL")
    if not settings.JWT_SECRET:
        missing.append("JWT_SECRET")

    if missing:
        raise EnvironmentError(
            f"Missing required environment variables in .env: {', '.join(missing)}"
        )