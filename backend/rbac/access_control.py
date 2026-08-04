"""
rbac/access_control.py
------------------------
This is the single source of truth for "who can see what."

Every other part of the system (document ingestion, retrieval,
routes) refers to THIS mapping instead of hardcoding role logic
themselves. If you ever need to change permissions, this is the
only file you should have to touch.

Design choice: "departments" here refer to the metadata tag we will
attach to every chunk stored in Chroma (e.g. {"department": "finance"}).
A role maps to a LIST of departments it's allowed to retrieve from.
"""

from enum import Enum


class Department(str, Enum):
    """
    These values MUST exactly match the 'department' metadata field
    we tag onto every document chunk during ingestion. If they don't
    match exactly (including case), retrieval filtering will silently
    return nothing for that department.
    """
    FINANCE = "finance"
    MARKETING = "marketing"
    HR = "hr"
    ENGINEERING = "engineering"
    GENERAL = "general"


# A special marker meaning "no restriction, allow every department."
# We use this instead of hardcoding the full department list for C-Level,
# so that if a new department is added later (e.g. "legal"), C-Level
# automatically gets access without this file needing an update.
ALL_DEPARTMENTS = "ALL"


# --- THE CORE MAPPING ---
# role (as stored in MySQL, matching RoleEnum in db/models.py)
#   -> list of Department values that role can retrieve from
ROLE_TO_DEPARTMENTS: dict[str, list[str] | str] = {
    "finance":     [Department.FINANCE, Department.GENERAL],
    "marketing":   [Department.MARKETING, Department.GENERAL],
    "hr":          [Department.HR, Department.GENERAL],
    "engineering": [Department.ENGINEERING, Department.GENERAL],
    "clevel":      ALL_DEPARTMENTS,
    "employee":    [Department.GENERAL],
}


def get_allowed_departments(role: str) -> list[str] | str:
    """
    Given a role string (e.g. "finance", "clevel"), returns either:
      - a list of department strings this role can access, or
      - the string "ALL" if the role has unrestricted access.

    Raises ValueError for any role not explicitly defined here —
    this is intentional. An unknown role should NEVER silently
    default to "general" or "ALL"; it should fail loudly so the bug
    gets caught during development, not in production.
    """
    if role not in ROLE_TO_DEPARTMENTS:
        raise ValueError(
            f"Unknown role '{role}'. No access rule defined in "
            f"ROLE_TO_DEPARTMENTS. Refusing to guess — add it explicitly."
        )

    allowed = ROLE_TO_DEPARTMENTS[role]

    # Normalize Department enum members to plain strings for use
    # as Chroma metadata filter values later.
    if allowed == ALL_DEPARTMENTS:
        return ALL_DEPARTMENTS
    return [d.value if isinstance(d, Department) else d for d in allowed]


def has_access(role: str, department: str) -> bool:
    """
    Convenience check: does this role have access to this specific department?
    Useful later for things like validating an uploaded document's tag,
    or writing a quick unit test.
    """
    allowed = get_allowed_departments(role)
    if allowed == ALL_DEPARTMENTS:
        return True
    return department in allowed