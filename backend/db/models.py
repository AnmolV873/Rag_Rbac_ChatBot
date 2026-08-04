"""
db/models.py
------------
SQLAlchemy ORM model(s). Each class here maps to a MySQL table.

This matches the table you created:

    CREATE TABLE users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_name VARCHAR(100) NOT NULL UNIQUE,
        employee_id VARCHAR(50) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        role ENUM('finance','marketing','hr','engineering','clevel','employee') NOT NULL
    );
"""

from sqlalchemy import String, Enum
from sqlalchemy.orm import Mapped, mapped_column
from backend.db.mysql_connector import Base

import enum


class RoleEnum(str, enum.Enum):
    finance = "finance"
    marketing = "marketing"
    hr = "hr"
    engineering = "engineering"
    clevel = "clevel"
    employee = "employee"


class User(Base):
    __tablename__ = "users"

    # Mapped[int] / Mapped[str] tells both SQLAlchemy AND your type checker
    # what the attribute looks like on an actual instance (e.g. user.password_hash
    # is a real `str`, not a Column[str]). This is what fixes the Pyright/Pylance error.
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    employee_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[RoleEnum] = mapped_column(Enum(RoleEnum), nullable=False)

    def __repr__(self):
        return f"<User user_name={self.user_name} role={self.role}>"