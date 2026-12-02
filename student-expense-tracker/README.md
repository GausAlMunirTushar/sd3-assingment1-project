# CampusSpend — Student Expense Tracker (CSE 3292 Assignment 1)

A full-stack CRUD web application built with **HTML5**, **CSS3 (Flexbox & Grid)**, **Vanilla JavaScript (`fetch` API)**, **Python (Flask)**, and **SQLite**.

## Folder Structure
```text
student-expense-tracker/
 ├── app.py                 # Python Backend (Flask REST API + SQLite CRUD)
 ├── expenses.db            # SQLite Database File (auto-created on first run)
 ├── requirements.txt       # Python dependencies
 ├── templates/
 │    ├── index.html        # Semantic HTML5 Frontend UI
 │    └── db_view.html      # Read-only SQLite Table Viewer (/db-view)
 ├── static/
 │    ├── style.css         # External CSS3 Stylesheet (Flexbox + Grid)
 │    └── script.js         # External Vanilla JS (Validation + fetch CRUD)
 └── screenshots/           # Captured UI, Database, and Network Tab screenshots
```

## REST API Endpoints
| Operation | Method | Endpoint | Handler |
| :--- | :--- | :--- | :--- |
| Create | `POST` | `/api/expenses` | `create_expense()` |
| Read | `GET` | `/api/expenses` | `get_expenses()` |
| Update | `PUT` | `/api/expenses/<int:expense_id>` | `update_expense(expense_id)` |
| Delete | `DELETE` | `/api/expenses/<int:expense_id>` | `delete_expense(expense_id)` |

## How to Run Locally
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the Flask server:
   ```bash
   python app.py
   ```
3. Open `http://127.0.0.1:5050` in your browser.
4. Optional: View raw SQLite database records at `http://127.0.0.1:5050/db-view`.
