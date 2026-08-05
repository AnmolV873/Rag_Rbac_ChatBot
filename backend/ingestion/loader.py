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
    """
    content: str
    department: str
    source: str
    kind: str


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
    """
    documents = []
    with open(filepath, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_text = ", ".join(f"{col}: {val}" for col, val in row.items())
            documents.append(
                RawDocument(
                    content=row_text,
                    department=department,
                    source=os.path.basename(filepath),
                    kind="csv_row",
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