"""
FinSight - Transaction Routes
Handles adding, editing, deleting, and fetching income/expense records
"""

from flask import Blueprint, request, jsonify
from database import get_db
from routes.auth import token_required

transactions_bp = Blueprint("transactions", __name__)


@transactions_bp.route("/", methods=["GET"])
@token_required
def get_transactions():
    """Get all transactions for the logged-in user, newest first."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM transactions
        WHERE user_id = ?
        ORDER BY date DESC, created_at DESC
    """, (request.user_id,))
    rows = cursor.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows]), 200


@transactions_bp.route("/recent", methods=["GET"])
@token_required
def get_recent():
    """Get last 5 transactions for dashboard."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM transactions
        WHERE user_id = ?
        ORDER BY date DESC, created_at DESC
        LIMIT 5
    """, (request.user_id,))
    rows = cursor.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows]), 200


@transactions_bp.route("/summary", methods=["GET"])
@token_required
def get_summary():
    """Get total income, total expense, and balance for dashboard cards."""
    conn = get_db()
    cursor = conn.cursor()

    # Total income
    cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE user_id=? AND type='income'",
                   (request.user_id,))
    total_income = cursor.fetchone()[0]

    # Total expenses
    cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE user_id=? AND type='expense'",
                   (request.user_id,))
    total_expense = cursor.fetchone()[0]

    conn.close()
    return jsonify({
        "total_income": total_income,
        "total_expense": total_expense,
        "balance": total_income - total_expense
    }), 200


@transactions_bp.route("/add", methods=["POST"])
@token_required
def add_transaction():
    """Add a new income or expense transaction."""
    data = request.get_json()
    t_type = data.get("type")        # 'income' or 'expense'
    amount = data.get("amount")
    category = data.get("category")
    date = data.get("date")
    notes = data.get("notes", "")

    # Validation
    if not all([t_type, amount, category, date]):
        return jsonify({"error": "All fields are required"}), 400
    if t_type not in ["income", "expense"]:
        return jsonify({"error": "Type must be income or expense"}), 400
    if float(amount) <= 0:
        return jsonify({"error": "Amount must be greater than 0"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transactions (user_id, type, amount, category, date, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (request.user_id, t_type, float(amount), category, date, notes))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()

    return jsonify({"message": "Transaction added!", "id": new_id}), 201


@transactions_bp.route("/<int:transaction_id>", methods=["GET"])
@token_required
def get_transaction(transaction_id):
    """Get a single transaction by ID (for edit form)."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions WHERE id=? AND user_id=?",
                   (transaction_id, request.user_id))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return jsonify({"error": "Transaction not found"}), 404
    return jsonify(dict(row)), 200


@transactions_bp.route("/<int:transaction_id>", methods=["PUT"])
@token_required
def update_transaction(transaction_id):
    """Update an existing transaction."""
    data = request.get_json()
    amount = data.get("amount")
    category = data.get("category")
    date = data.get("date")
    notes = data.get("notes", "")

    conn = get_db()
    cursor = conn.cursor()
    # Ensure transaction belongs to this user
    cursor.execute("SELECT id FROM transactions WHERE id=? AND user_id=?",
                   (transaction_id, request.user_id))
    if not cursor.fetchone():
        conn.close()
        return jsonify({"error": "Transaction not found"}), 404

    cursor.execute("""
        UPDATE transactions SET amount=?, category=?, date=?, notes=?
        WHERE id=? AND user_id=?
    """, (float(amount), category, date, notes, transaction_id, request.user_id))
    conn.commit()
    conn.close()
    return jsonify({"message": "Transaction updated!"}), 200


@transactions_bp.route("/<int:transaction_id>", methods=["DELETE"])
@token_required
def delete_transaction(transaction_id):
    """Delete a transaction."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions WHERE id=? AND user_id=?",
                   (transaction_id, request.user_id))
    conn.commit()
    affected = cursor.rowcount
    conn.close()

    if affected == 0:
        return jsonify({"error": "Transaction not found"}), 404
    return jsonify({"message": "Transaction deleted!"}), 200
