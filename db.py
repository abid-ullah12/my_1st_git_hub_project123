%%writefile db.py
"""db.py: SQLite storage for CampusGuide.

All database reads and writes happen in this file. The UI only calls these functions.
"""
import sqlite3
from typing import Any, Optional

DB_PATH = "campusguide.db"  # one local file that holds all the data

ITEM_TYPES = ["Quiz", "Assignment", "Project", "Presentation"]
ITEM_STATUSES = ["Pending", "Done"]
EXPENSE_CATEGORIES = ["Food", "Transport", "Rent", "Books", "Entertainment", "Savings", "Other"]


def _connect() -> sqlite3.Connection:
    """Open a connection where each row can be read like a dictionary."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _query(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    """Run a SELECT and return a list of dictionaries."""
    conn = _connect()
    try:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _write(sql: str, params: tuple = ()) -> int:
    """Run an INSERT, UPDATE, or DELETE and return the last inserted id."""
    conn = _connect()
    try:
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def init_db() -> None:
    """Create the three tables if they do not exist yet. Safe to call many times."""
    conn = _connect()
    try:
        # Deadlines are stored as text like "2026-12-20T14:00" so they sort correctly.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS academic_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_type TEXT NOT NULL,
                title TEXT NOT NULL,
                subject TEXT NOT NULL,
                deadline TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS quiz_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                quiz_name TEXT NOT NULL,
                score REAL NOT NULL,
                max_score REAL NOT NULL,
                date_taken TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_date TEXT NOT NULL,
                entry_type TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                note TEXT
            )
        """)
        conn.commit()
    finally:
        conn.close()


# ---------- Academic items ----------

def add_item(item_type: str, title: str, subject: str, deadline: str) -> int:
    """Save a new quiz, assignment, project, or presentation. Returns its id."""
    if item_type not in ITEM_TYPES:
        raise ValueError(f"item_type must be one of {ITEM_TYPES}")
    if not title.strip():
        raise ValueError("Title cannot be empty.")
    return _write(
        "INSERT INTO academic_items (item_type, title, subject, deadline) VALUES (?, ?, ?, ?)",
        (item_type, title.strip(), subject.strip(), deadline),
    )


def list_items(status: Optional[str] = None) -> list[dict[str, Any]]:
    """Return all items sorted by nearest deadline. Pass status to filter."""
    if status:
        return _query(
            "SELECT * FROM academic_items WHERE status = ? ORDER BY deadline", (status,)
        )
    return _query("SELECT * FROM academic_items ORDER BY deadline")


def update_item(item_id: int, item_type: str, title: str, subject: str, deadline: str, status: str) -> None:
    """Change any field of an existing item."""
    _write(
        """UPDATE academic_items
           SET item_type = ?, title = ?, subject = ?, deadline = ?, status = ?
           WHERE id = ?""",
        (item_type, title.strip(), subject.strip(), deadline, status, item_id),
    )


def set_item_status(item_id: int, status: str) -> None:
    """Mark an item as Pending or Done."""
    if status not in ITEM_STATUSES:
        raise ValueError(f"status must be one of {ITEM_STATUSES}")
    _write("UPDATE academic_items SET status = ? WHERE id = ?", (status, item_id))


def delete_item(item_id: int) -> None:
    """Remove an item permanently."""
    _write("DELETE FROM academic_items WHERE id = ?", (item_id,))


# ---------- Quiz scores ----------

def add_score(subject: str, quiz_name: str, score: float, max_score: float, date_taken: str) -> int:
    """Save one quiz result."""
    if max_score <= 0:
        raise ValueError("max_score must be greater than 0.")
    if score < 0 or score > max_score:
        raise ValueError("score must be between 0 and max_score.")
    return _write(
        "INSERT INTO quiz_scores (subject, quiz_name, score, max_score, date_taken) VALUES (?, ?, ?, ?, ?)",
        (subject.strip(), quiz_name.strip(), score, max_score, date_taken),
    )


def list_scores() -> list[dict[str, Any]]:
    """Return all quiz scores, newest first."""
    return _query("SELECT * FROM quiz_scores ORDER BY date_taken DESC, id DESC")


# ---------- Finance ----------

def add_finance(entry_date: str, entry_type: str, category: str, amount: float, note: str = "") -> int:
    """Save one income or expense entry."""
    if entry_type not in ("Income", "Expense"):
        raise ValueError("entry_type must be Income or Expense.")
    if amount <= 0:
        raise ValueError("amount must be greater than 0.")
    return _write(
        "INSERT INTO finance_entries (entry_date, entry_type, category, amount, note) VALUES (?, ?, ?, ?, ?)",
        (entry_date, entry_type, category, amount, note.strip()),
    )


def list_finance(month: Optional[str] = None) -> list[dict[str, Any]]:
    """Return entries, optionally for one month. Month format: 'YYYY-MM'."""
    if month:
        return _query(
            "SELECT * FROM finance_entries WHERE entry_date LIKE ? ORDER BY entry_date DESC",
            (f"{month}%",),
        )
    return _query("SELECT * FROM finance_entries ORDER BY entry_date DESC")
