from flask import Flask, request, jsonify, render_template
import sqlite3
import os

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
API_REQUEST_LOG = []


@app.after_request
def log_api_requests(response):
    if request.path.startswith("/api/"):
        body_text = response.get_data(as_text=True)
        API_REQUEST_LOG.append({
            "name": request.path.rstrip("/").split("/")[-1] or "expenses",
            "path": request.path,
            "url": request.url,
            "method": request.method,
            "status": response.status,
            "size": f"{len(body_text.encode('utf-8'))} B",
            "response_body": body_text,
        })
        if len(API_REQUEST_LOG) > 20:
            API_REQUEST_LOG.pop(0)
    return response


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            expense_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Paid'
        )
    """)
    # Seed initial student expenses if table is empty
    count = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    if count == 0:
        conn.executemany(
            """
            INSERT INTO expenses (title, category, amount, expense_date, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                ("Campus Cafeteria Lunch", "Food", 180.00, "2026-11-28", "Paid"),
                ("CSE 3292 Lab Manual Printout", "Books & Supplies", 250.00, "2026-11-29", "Paid"),
                ("Monthly University Bus Pass", "Transport", 600.00, "2026-12-01", "Unpaid"),
                ("Dormitory Wi-Fi Bill", "Utilities", 500.00, "2026-12-02", "Unpaid"),
            ],
        )
    conn.commit()
    conn.close()


# Serve Frontend Page
@app.route("/")
def index():
    return render_template("index.html")


# Clean Read-Only Database Table View (for SQLite inspection)
@app.route("/db-view")
def db_view():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM expenses ORDER BY id ASC").fetchall()
    conn.close()
    expenses = [dict(row) for row in rows]
    return render_template("db_view.html", expenses=expenses, db_path=os.path.basename(DB_PATH))


# Live Network Request Log Inspector (captures real /api/expenses calls)
@app.route("/network-view")
def network_view():
    selected = next((r for r in reversed(API_REQUEST_LOG) if r["method"] == "POST"), None)
    if not selected and API_REQUEST_LOG:
        selected = API_REQUEST_LOG[-1]
    return render_template("network_view.html", logs=API_REQUEST_LOG, selected=selected)


# 1. READ (GET) - Fetch all expenses from SQLite database
@app.route("/api/expenses", methods=["GET"])
def get_expenses():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM expenses ORDER BY id DESC").fetchall()
    conn.close()
    expenses = [dict(row) for row in rows]
    total_amount = round(sum(e["amount"] for e in expenses), 2)
    paid_amount = round(sum(e["amount"] for e in expenses if e["status"] == "Paid"), 2)
    unpaid_amount = round(sum(e["amount"] for e in expenses if e["status"] == "Unpaid"), 2)
    return jsonify({
        "status": "success",
        "count": len(expenses),
        "total_amount": total_amount,
        "paid_amount": paid_amount,
        "unpaid_amount": unpaid_amount,
        "expenses": expenses,
    }), 200


# 2. CREATE (POST) - Insert a new expense into SQLite database
@app.route("/api/expenses", methods=["POST"])
def create_expense():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    category = str(data.get("category", "Other")).strip() or "Other"
    expense_date = str(data.get("expense_date", "")).strip()
    status = str(data.get("status", "Paid")).strip() or "Paid"

    try:
        amount = float(data.get("amount", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Amount must be a valid number"}), 400

    if not title:
        return jsonify({"error": "Expense title is required"}), 400
    if amount <= 0:
        return jsonify({"error": "Amount must be greater than 0"}), 400
    if not expense_date:
        return jsonify({"error": "Expense date is required"}), 400
    if status not in ("Paid", "Unpaid"):
        status = "Paid"

    conn = get_db_connection()
    cursor = conn.execute(
        """
        INSERT INTO expenses (title, category, amount, expense_date, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (title, category, round(amount, 2), expense_date, status),
    )
    conn.commit()
    new_id = cursor.lastrowid
    new_expense = conn.execute("SELECT * FROM expenses WHERE id = ?", (new_id,)).fetchone()
    conn.close()
    return jsonify({"message": "Expense created (CREATE)", "expense": dict(new_expense)}), 201


# 3. UPDATE (PUT) - Edit expense details or toggle Paid/Unpaid status
@app.route("/api/expenses/<int:expense_id>", methods=["PUT"])
def update_expense(expense_id):
    data = request.get_json(silent=True) or {}
    conn = get_db_connection()
    existing = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Expense not found"}), 404

    title = str(data.get("title", existing["title"])).strip()
    category = str(data.get("category", existing["category"])).strip()
    expense_date = str(data.get("expense_date", existing["expense_date"])).strip()
    status = str(data.get("status", existing["status"])).strip()

    try:
        amount = float(data.get("amount", existing["amount"]))
    except (TypeError, ValueError):
        conn.close()
        return jsonify({"error": "Amount must be a valid number"}), 400

    if not title or amount <= 0 or not expense_date:
        conn.close()
        return jsonify({"error": "Valid title, positive amount, and date are required"}), 400
    if status not in ("Paid", "Unpaid"):
        status = existing["status"]

    conn.execute(
        """
        UPDATE expenses
        SET title = ?, category = ?, amount = ?, expense_date = ?, status = ?
        WHERE id = ?
        """,
        (title, category, round(amount, 2), expense_date, status, expense_id),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    conn.close()
    return jsonify({"message": "Expense updated (UPDATE)", "expense": dict(updated)}), 200


# 4. DELETE (DELETE) - Permanently remove an expense from SQLite database
@app.route("/api/expenses/<int:expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    conn = get_db_connection()
    existing = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Expense not found"}), 404

    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Expense #{expense_id} deleted (DELETE)", "deleted_id": expense_id}), 200


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5050, debug=False)
