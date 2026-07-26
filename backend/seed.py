"""
seed.py
Loads dataset/sample_dataset.csv into register.db.

Run with:  python seed.py
Safe to re-run: it wipes the loans table first so you always start from the
same known dataset (this is what Task 1 / Task 5 testing relies on).
"""
import csv
import os
from database import get_connection, init_db

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "dataset", "sample_dataset.csv")


def seed():
    init_db()
    conn = get_connection()
    conn.execute("DELETE FROM loans")

    count = 0
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Stop once we hit the trailing documentation block in the CSV
            if not row.get("entry_id") or not row["entry_id"].strip().isdigit():
                break

            member_id = row["member_id"].strip()
            member_name = row["member_name"].strip()
            loan_amount = float(row["loan_amount"])

            # Business rule: a blank repayment in the source ledger means
            # "no payment made yet" -> defaults to 0. This is the documented
            # handling of the missing-value awkward case from Task 1.
            raw_repayment = row["repayment"].strip()
            repayment = float(raw_repayment) if raw_repayment else 0.0

            due_date = row["due_date"].strip()

            conn.execute(
                "INSERT INTO loans (member_id, member_name, loan_amount, repayment, due_date) "
                "VALUES (?, ?, ?, ?, ?)",
                (member_id, member_name, loan_amount, repayment, due_date),
            )
            count += 1

    conn.commit()
    conn.close()
    print(f"Seeded {count} records into register.db")


if __name__ == "__main__":
    seed()
