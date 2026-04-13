"""
FinSight - Reports Routes
Provides analytics data: monthly summaries, category breakdowns
"""

from flask import Blueprint, request, jsonify
from database import get_db
from routes.auth import token_required

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/monthly", methods=["GET"])
@token_required
def monthly_summary():
    """Get monthly income vs expense breakdown."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT strftime('%Y-%m', date) AS month,
               type,
               SUM(amount) AS total
        FROM transactions
        WHERE user_id = ?
        GROUP BY month, type
        ORDER BY month DESC
        LIMIT 24
    """, (request.user_id,))

    rows = cursor.fetchall()
    conn.close()

    # Build structured monthly data dict
    months = {}
    for row in rows:
        m = row["month"]
        if m not in months:
            months[m] = {"month": m, "income": 0, "expense": 0}
        months[m][row["type"]] = row["total"]

    return jsonify(list(months.values())), 200


@reports_bp.route("/categories", methods=["GET"])
@token_required
def category_breakdown():
    """Get expense breakdown by category."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
        GROUP BY category
        ORDER BY total DESC
    """, (request.user_id,))

    rows = cursor.fetchall()
    conn.close()

    return jsonify([dict(r) for r in rows]), 200
