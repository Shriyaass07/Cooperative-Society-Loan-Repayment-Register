"""
app.py
Flask application for the Cooperative Society Loan Repayment Register.

Serves:
  - the frontend (static/index.html, style.css, app.js) at "/"
  - a JSON API under /api/records for the clerk/secretary screens to call

Every write goes through validate_payload() so bad data is rejected with a
clear message before it ever reaches the database (Task 3).
"""
from flask import Flask, jsonify, request, send_from_directory
from datetime import datetime
import database as db

app = Flask(__name__, static_folder="static", static_url_path="")


# ---------------------------------------------------------------------------
# Frontend
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def validate_payload(data):
    """
    Returns (cleaned_dict, None) if valid, or (None, error_message) if not.
    Every rule here maps directly to a field in the dataset from Task 1.
    """
    member_id = str(data.get("member_id", "")).strip()
    member_name = str(data.get("member_name", "")).strip()
    loan_amount_raw = data.get("loan_amount")
    repayment_raw = data.get("repayment", 0)
    due_date_raw = str(data.get("due_date", "")).strip()

    if not member_id:
        return None, "Member ID is required."
    if not member_name:
        return None, "Member name is required."

    try:
        loan_amount = float(loan_amount_raw)
    except (TypeError, ValueError):
        return None, "Loan amount must be a number."
    if loan_amount <= 0:
        return None, "Loan amount must be greater than 0."

    try:
        repayment = float(repayment_raw) if repayment_raw not in (None, "") else 0.0
    except (TypeError, ValueError):
        return None, "Repayment must be a number."
    if repayment < 0:
        return None, "Repayment cannot be negative."
    if repayment > loan_amount:
        return None, "Repayment cannot exceed the loan amount."

    try:
        datetime.strptime(due_date_raw, "%Y-%m-%d")
    except ValueError:
        return None, "Due date must be a valid date in YYYY-MM-DD format."

    return {
        "member_id": member_id,
        "member_name": member_name,
        "loan_amount": loan_amount,
        "repayment": repayment,
        "due_date": due_date_raw,
    }, None


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
@app.route("/api/records", methods=["GET"])
def list_records():
    try:
        search = request.args.get("search", "")
        status = request.args.get("status", "")
        records = db.fetch_all(search=search, status=status)
        return jsonify({"records": records}), 200
    except Exception as e:
        return jsonify({"error": f"Could not load records: {e}"}), 500


@app.route("/api/records/<int:entry_id>", methods=["GET"])
def get_record(entry_id):
    try:
        record = db.fetch_one(entry_id)
        if record is None:
            return jsonify({"error": "Record not found."}), 404
        return jsonify({"record": record}), 200
    except Exception as e:
        return jsonify({"error": f"Could not load record: {e}"}), 500


@app.route("/api/records", methods=["POST"])
def create_record():
    data = request.get_json(silent=True) or {}
    cleaned, error = validate_payload(data)
    if error:
        return jsonify({"error": error}), 400
    try:
        record = db.insert_record(**cleaned)
        return jsonify({"record": record}), 201
    except Exception as e:
        return jsonify({"error": f"Could not save record: {e}"}), 500


@app.route("/api/records/<int:entry_id>", methods=["PUT"])
def edit_record(entry_id):
    data = request.get_json(silent=True) or {}
    cleaned, error = validate_payload(data)
    if error:
        return jsonify({"error": error}), 400
    try:
        record = db.update_record(entry_id=entry_id, **cleaned)
        if record is None:
            return jsonify({"error": "Record not found."}), 404
        return jsonify({"record": record}), 200
    except Exception as e:
        return jsonify({"error": f"Could not update record: {e}"}), 500


if __name__ == "__main__":
    db.init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
