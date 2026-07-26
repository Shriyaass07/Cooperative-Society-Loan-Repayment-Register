"""
database.py
Handles the SQLite connection, schema creation, and all the business rules
for computing derived values (balance, days_overdue, status).

Keeping every derived-value calculation in ONE place (compute_derived below)
is what Task 3 of the problem statement asks for: a single source of truth
so the numbers shown to the secretary can never disagree with each other.
"""
import sqlite3
import os
from datetime import date, datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "register.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the table if it does not already exist."""
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS loans (
            entry_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id    TEXT NOT NULL,
            member_name  TEXT NOT NULL,
            loan_amount  REAL NOT NULL,
            repayment    REAL NOT NULL DEFAULT 0,
            due_date     TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def compute_derived(loan_amount: float, repayment: float, due_date_str: str, today: date = None):
    """
    Single source of truth for every derived value in the register:
    balance, days_overdue and status.

    Business rules:
      - balance = loan_amount - repayment, never allowed to go below 0
      - days_overdue = days between due_date and today, only counted while
        the account still has a balance outstanding. A record that is fully
        repaid is never "overdue" even if it was repaid late.
      - status:
          "Closed"  -> balance is 0 (fully repaid)
          "Overdue" -> balance > 0 and due_date has passed
          "Active"  -> balance > 0 and due_date has not passed yet
    """
    if today is None:
        today = date.today()

    balance = round(loan_amount - repayment, 2)
    if balance < 0:
        balance = 0.0

    due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()

    days_overdue = 0
    if balance > 0 and today > due_date:
        days_overdue = (today - due_date).days

    if balance <= 0:
        status = "Closed"
    elif days_overdue > 0:
        status = "Overdue"
    else:
        status = "Active"

    return {"balance": balance, "days_overdue": days_overdue, "status": status}


def row_to_dict(row):
    d = dict(row)
    derived = compute_derived(d["loan_amount"], d["repayment"], d["due_date"])
    d.update(derived)
    return d


def fetch_all(search: str = "", status: str = ""):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM loans ORDER BY entry_id DESC").fetchall()
    conn.close()

    records = [row_to_dict(r) for r in rows]

    if search:
        s = search.strip().lower()
        records = [
            r for r in records
            if s in r["member_name"].lower() or s in r["member_id"].lower()
        ]

    if status and status.lower() != "all":
        records = [r for r in records if r["status"].lower() == status.lower()]

    return records


def fetch_one(entry_id: int):
    conn = get_connection()
    row = conn.execute("SELECT * FROM loans WHERE entry_id = ?", (entry_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    return row_to_dict(row)


def insert_record(member_id, member_name, loan_amount, repayment, due_date):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO loans (member_id, member_name, loan_amount, repayment, due_date) "
        "VALUES (?, ?, ?, ?, ?)",
        (member_id, member_name, loan_amount, repayment, due_date),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return fetch_one(new_id)


def update_record(entry_id, member_id, member_name, loan_amount, repayment, due_date):
    conn = get_connection()
    cur = conn.execute(
        "UPDATE loans SET member_id=?, member_name=?, loan_amount=?, repayment=?, due_date=? "
        "WHERE entry_id=?",
        (member_id, member_name, loan_amount, repayment, due_date, entry_id),
    )
    conn.commit()
    changed = cur.rowcount
    conn.close()
    if changed == 0:
        return None
    return fetch_one(entry_id)
