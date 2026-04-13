"""
FinSight - AI Analysis Routes
Analyzes spending patterns and gives smart financial advice
Uses rule-based AI logic (no external API needed)
"""

from flask import Blueprint, request, jsonify
from database import get_db
from routes.auth import token_required
from datetime import datetime, timedelta

ai_bp = Blueprint("ai", __name__)


@ai_bp.route("/analyze", methods=["GET"])
@token_required
def analyze():
    """
    AI-based spending analysis:
    - Detects highest spending categories
    - Compares this month vs last month
    - Gives personalized saving tips
    - Calculates saving rate
    """
    conn = get_db()
    cursor = conn.cursor()

    now = datetime.now()
    this_month = now.strftime("%Y-%m")
    last_month = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")

    # ── This month income & expense ──────────────────────────────
    cursor.execute("""
        SELECT type, COALESCE(SUM(amount), 0) as total
        FROM transactions
        WHERE user_id = ? AND strftime('%Y-%m', date) = ?
        GROUP BY type
    """, (request.user_id, this_month))
    this = {r["type"]: r["total"] for r in cursor.fetchall()}
    this_income  = this.get("income", 0)
    this_expense = this.get("expense", 0)

    # ── Last month expense ────────────────────────────────────────
    cursor.execute("""
        SELECT COALESCE(SUM(amount), 0) as total
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
        AND strftime('%Y-%m', date) = ?
    """, (request.user_id, last_month))
    last_expense = cursor.fetchone()["total"]

    # ── Category breakdown this month ────────────────────────────
    cursor.execute("""
        SELECT category, SUM(amount) as total
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
        AND strftime('%Y-%m', date) = ?
        GROUP BY category
        ORDER BY total DESC
    """, (request.user_id, this_month))
    categories = [dict(r) for r in cursor.fetchall()]

    # ── All-time stats ───────────────────────────────────────────
    cursor.execute("""
        SELECT COALESCE(SUM(amount), 0) FROM transactions
        WHERE user_id = ? AND type = 'income'
    """, (request.user_id,))
    total_income = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COALESCE(SUM(amount), 0) FROM transactions
        WHERE user_id = ? AND type = 'expense'
    """, (request.user_id,))
    total_expense = cursor.fetchone()[0]

    conn.close()

    # ── AI Rule-Based Analysis ───────────────────────────────────
    insights = []
    tips = []

    # Saving rate
    saving_rate = ((this_income - this_expense) / this_income * 100) if this_income > 0 else 0

    if saving_rate >= 30:
        insights.append(f"🌟 Excellent! You're saving {saving_rate:.1f}% of your income this month.")
    elif saving_rate >= 10:
        insights.append(f"👍 Good job! You're saving {saving_rate:.1f}% of income. Aim for 30%+.")
        tips.append("Try to cut discretionary spending by 10% to boost your savings.")
    elif saving_rate > 0:
        insights.append(f"⚠️ Low savings rate: {saving_rate:.1f}%. You need to reduce expenses.")
        tips.append("Review your biggest expense category and set a budget limit for it.")
    else:
        insights.append("🚨 You're spending more than you earn this month!")
        tips.append("Immediately reduce non-essential expenses like shopping and dining out.")

    # Month-over-month comparison
    if last_expense > 0:
        change = ((this_expense - last_expense) / last_expense) * 100
        if change > 20:
            insights.append(f"📈 Expenses increased by {change:.1f}% compared to last month.")
            tips.append("Your spending spiked this month. Review what caused the increase.")
        elif change < -10:
            insights.append(f"📉 Great! Expenses dropped by {abs(change):.1f}% from last month.")
        else:
            insights.append(f"📊 Spending is stable compared to last month ({change:+.1f}%).")

    # Top spending category advice
    if categories:
        top = categories[0]
        pct = (top["total"] / this_expense * 100) if this_expense > 0 else 0
        insights.append(f"🏆 Your biggest expense this month: {top['category']} (₹{top['total']:,.0f} — {pct:.1f}% of total).")
        if top["category"] == "Food" and pct > 30:
            tips.append("Food expenses are high. Try meal prepping at home to save more.")
        elif top["category"] == "Shopping" and pct > 25:
            tips.append("Shopping is your top expense. Consider a 30-day no-buy challenge.")
        elif top["category"] == "Travel" and pct > 20:
            tips.append("Travel costs are significant. Look for monthly transit passes.")

    # Overall health score (0-100)
    score = min(100, max(0, int(saving_rate * 2 + (30 if this_expense < this_income else -20))))

    if score >= 75:
        health = "Excellent 💚"
    elif score >= 50:
        health = "Good 💛"
    elif score >= 25:
        health = "Fair 🟠"
    else:
        health = "Needs Attention 🔴"

    return jsonify({
        "this_month": {
            "income": this_income,
            "expense": this_expense,
            "savings": this_income - this_expense,
            "saving_rate": round(saving_rate, 1)
        },
        "health_score": score,
        "health_status": health,
        "insights": insights,
        "tips": tips,
        "top_categories": categories[:5],
        "total_stats": {
            "income": total_income,
            "expense": total_expense,
            "net": total_income - total_expense
        }
    }), 200
