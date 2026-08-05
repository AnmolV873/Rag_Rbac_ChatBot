"""
ingestion/loader.py
----------------------
Walks the data/ folder and reads every .md and .csv file.

Expected folder layout (this is how we know each file's department):

    data/
    ├── finance/
    │   ├── financial_reports.md
    │   └── reimbursements.csv
    ├── marketing/
    │   └── ...
    ├── hr/
    │   └── ...
    ├── engineering/
    │   └── ...
    └── general/
        └── ...

The subfolder NAME becomes the "department" metadata tag. This is
what rbac/access_control.py's Department enum values must match.
"""

import os
import csv
from dataclasses import dataclass

DATA_DIR = "data"


@dataclass
class RawDocument:
    """
    One raw piece of content before chunking.
    - content: the text
    - department: which department this belongs to (from folder name)
    - source: filename, used later to cite "this came from X"
    - kind: "markdown" or "csv_row" (chunker.py handles them differently)
    - row_id: for csv_row only — the value from whichever column looks
      like an ID column (e.g. "employee_id"). Used later for precise
      exact-match lookups instead of fuzzy substring matching. None
      for markdown documents.
    """
    content: str
    department: str
    source: str
    kind: str
    row_id: str | None = None


def _find_id_column(fieldnames: list[str]) -> str | None:
    """
    Looks for a column whose header suggests it's a unique identifier
    (contains 'id' as a whole word/segment, e.g. 'employee_id', 'emp_id',
    'id'). Returns the column name if found, else None.
    """
    for name in fieldnames:
        normalized = name.strip().lower()
        if normalized == "id" or normalized.endswith("_id") or normalized.endswith("id"):
            return name
    return None


def load_markdown_file(filepath: str, department: str) -> RawDocument:
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    return RawDocument(
        content=text,
        department=department,
        source=os.path.basename(filepath),
        kind="markdown",
    )


def load_csv_file(filepath: str, department: str) -> list[RawDocument]:
    """
    Each row becomes its own RawDocument. We convert each row into a
    single readable line of "column: value" pairs, e.g.:

        "employee_id: E123, amount: 4500, category: travel, date: 2026-01-15"

    This makes each row directly embeddable and understandable on
    its own — no separate row-parsing logic needed at query time.

    We also detect the row's own ID column (if any) and store it
    separately as row_id, so retrieval can later do a precise exact
    match on "this row's ID equals X" rather than a fuzzy substring
    search that could also match OTHER rows that merely reference
    this ID (e.g. a manager_id column).
    """
    documents = []
    with open(filepath, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        id_column = _find_id_column(reader.fieldnames or []) # type: ignore

        for row in reader:
            row_text = ", ".join(f"{col}: {val}" for col, val in row.items())
            raw_id = row.get(id_column) if id_column else None
            row_id = raw_id.strip() if isinstance(raw_id, str) and raw_id else None

            documents.append(
                RawDocument(
                    content=row_text,
                    department=department,
                    source=os.path.basename(filepath),
                    kind="csv_row",
                    row_id=row_id,
                )
            )
    return documents


def load_all_documents(data_dir: str = DATA_DIR) -> list[RawDocument]:
    """
    Scans every department subfolder inside data/ and loads all
    .md and .csv files found. Returns a flat list of RawDocuments
    ready to be passed into chunker.py.
    """
    all_docs: list[RawDocument] = []

    if not os.path.isdir(data_dir):
        raise FileNotFoundError(
            f"Data directory '{data_dir}' not found. Run this from the project root."
        )

    for department in sorted(os.listdir(data_dir)):
        department_path = os.path.join(data_dir, department)
        if not os.path.isdir(department_path):
            continue

        for filename in sorted(os.listdir(department_path)):
            filepath = os.path.join(department_path, filename)

            if filename.lower().endswith(".md"):
                all_docs.append(load_markdown_file(filepath, department))

            elif filename.lower().endswith(".csv"):
                all_docs.extend(load_csv_file(filepath, department))

            else:
                print(f"[skip] Unsupported file type: {filepath}")

    return all_docs