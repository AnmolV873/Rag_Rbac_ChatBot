"""
scripts/seed_users.py
-----------------------
One-time utility script to populate the `users` table with a test
account for each role, so you can log in and test the chatbot
immediately without manually inserting rows in MySQL.

Run this ONCE from the project root (with your venv active):

    uv run python -m scripts.seed_users

It's safe to run more than once — it skips any user_name that
already exists instead of creating duplicates.
"""

from backend.db.mysql_connector import SessionLocal, Base, engine
from backend.db.crud import get_user_by_username, create_user

# Make sure the users table exists before we try to insert into it
Base.metadata.create_all(bind=engine)

# (user_name, employee_id, password, role)
TEST_USERS = [
    ("finance_user",     "EMP001", "finance123",     "finance"),
    ("marketing_user",   "EMP002", "marketing123",   "marketing"),
    ("hr_user",          "EMP003", "hr123",           "hr"),
    ("engineering_user", "EMP004", "engineering123",  "engineering"),
    ("ceo_user",         "EMP005", "clevel123",       "clevel"),
    ("general_employee", "EMP006", "employee123",     "employee"),
]


def seed():
    db = SessionLocal()
    try:
        for user_name, employee_id, password, role in TEST_USERS:
            existing = get_user_by_username(db, user_name)
            if existing:
                print(f"[skip] '{user_name}' already exists")
                continue

            create_user(
                db,
                user_name=user_name,
                employee_id=employee_id,
                password=password,
                role=role,
            )
            print(f"[created] {user_name} | role={role} | password={password}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
    print("\nSeeding complete. You can now log in with any of the accounts above.")