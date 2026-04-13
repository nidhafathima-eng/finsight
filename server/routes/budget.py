"""
FinSight - Budget Routes
Handles setting monthly budget limits per category
and checking overspending alerts
"""

from flask import Blueprint, request, jsonify
from database import get_db
from routes.auth import token_required

budget_bp = Blueprint("budget", __name__)


@budget_bp.route("/", methods=["GET"])
@token_required
def get_budgets():
    """Get all budget limits set by the user."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM budgets WHERE user_id = ?", (request.user_id,))
    rows = cursor.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows]), 200


@budget_bp.route("/set", methods=["POST"])
@token_required
def set_budget():
    """Set or update a monthly budget for a category."""
    data = request.get_json()
    category = data.get("category")
    limit = data.get("limit")
    month = data.get("month")  # Format: YYYY-MM

    if not all([category, limit, month]):
        return jsonify({"error": "Category, limit and month are required"}), 400
    if float(limit) <= 0:
        return jsonify({"error": "Limit must be greater than 0"}), 400

    conn = get_db()
    cursor = conn.cursor()

    # Insert or update budget (upsert)
    cursor.execute("""
        INSERT INTO budgets (user_id, category, monthly_limit, month)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_id, category, month)
        DO UPDATE SET monthly_limit = excluded.monthly_limit
    """, (request.user_id, category, float(limit), month))

    conn.commit()
    conn.close()
    return jsonify({"message": "Budget saved!"}), 200


@budget_bp.route("/alerts", methods=["GET"])
@token_required
def get_alerts():
    """
    Check all categories for the current month.
    Return alerts for any category that has exceeded or is near its budget limit.
    """
    from datetime import datetime
    current_month = datetime.now().strftime("%Y-%m")

    conn = get_db()
    cursor = conn.cursor()

    # Get all budgets for current month
    cursor.execute("""
        SELECT * FROM budgets WHERE user_id = ? AND month = ?
    """, (request.user_id, current_month))
    budgets = cursor.fetchall()

    alerts = []
    for b in budgets:
        # Get actual spending for this category this month
        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0) as spent
            FROM transactions
            WHERE user_id = ? AND type = 'expense'
            AND category = ?
            AND strftime('%Y-%m', date) = ?
        """, (request.user_id, b["category"], current_month))
        spent = cursor.fetchone()["spent"]
        limit = b["monthly_limit"]
        pct = (spent / limit * 100) if limit > 0 else 0

        # Alert if over 80% of budget used
        if pct >= 80:
            alerts.append({
                "category": b["category"],
                "limit": limit,
                "spent": spent,
                "percentage": round(pct, 1),
                "status": "exceeded" if pct >= 100 else "warning"
            })

    conn.close()
    return jsonify(alerts), 200


@budget_bp.route("/summary", methods=["GET"])
@token_required
def budget_summary():
    """Get budget vs actual spending for all categories this month."""
    from datetime import datetime
    current_month = datetime.now().strftime("%Y-%m")

    conn = get_db()
    cursor = conn.cursor()

    # Get budgets
    cursor.execute("""
        SELECT * FROM budgets WHERE user_id = ? AND month = ?
    """, (request.user_id, current_month))
    budgets = {b["category"]: b["monthly_limit"] for b in cursor.fetchall()}

    # Get actual spending per category this month
    cursor.execute("""
        SELECT category, SUM(amount) as spent
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
        AND strftime('%Y-%m', date) = ?
        GROUP BY category
    """, (request.user_id, current_month))
    spending = {r["category"]: r["spent"] for r in cursor.fetchall()}

    conn.close()

    # Merge both into summary
    all_categories = set(list(budgets.keys()) + list(spending.keys()))
    summary = []
    for cat in all_categories:
        limit = budgets.get(cat, 0)
        spent = spending.get(cat, 0)
        pct = (spent / limit * 100) if limit > 0 else 0
        summary.append({
            "category": cat,
            "limit": limit,
            "spent": spent,
            "remaining": max(0, limit - spent),
            "percentage": round(pct, 1)
        })

    return jsonify(sorted(summary, key=lambda x: x["percentage"], reverse=True)), 200
