"""
FinSight - Goals, EMI & Emergency Fund Routes v4 FIXED
"""

from flask import Blueprint, request, jsonify
from database import get_db
from routes.auth import token_required
from datetime import datetime, date
import math

goals_bp = Blueprint("goals", __name__)


def safe_float(val, default=0):
    try: return float(val or default)
    except: return default

def safe_int(val, default=0):
    try: return int(val or default)
    except: return default

def months_left(due_date_str):
    try:
        due   = datetime.strptime(due_date_str, "%Y-%m-%d").date()
        today = date.today()
        diff  = (due.year - today.year) * 12 + (due.month - today.month)
        return max(0, diff)
    except:
        return 0

def days_until(due_date_str):
    try:
        due = datetime.strptime(due_date_str, "%Y-%m-%d").date()
        return (due - date.today()).days
    except:
        return 999


# ══════════════════════════════════════════════════════
#  EMI TRACKER
# ══════════════════════════════════════════════════════

@goals_bp.route("/emi", methods=["GET"])
@token_required
def get_emis():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM emis WHERE user_id=? ORDER BY due_date ASC", (request.user_id,))
        rows = cursor.fetchall()
        conn.close()

        result = []
        for r in rows:
            e  = dict(r)
            ml = months_left(e.get("due_date", ""))
            ea = safe_float(e.get("emi_amount", 0))
            result.append({
                "id":             e["id"],
                "name":           e.get("name", ""),
                "icon":           e.get("icon", "💳"),
                "emi_amount":     ea,
                "loan_amount":    safe_float(e.get("loan_amount", 0)),
                "due_date":       e.get("due_date", ""),
                "total_months":   safe_int(e.get("total_months", 0)),
                "months_left":    ml,
                "total_remaining":round(ml * ea, 2),
                "is_due_soon":    days_until(e.get("due_date", "")) <= 7
            })
        return jsonify(result), 200
    except Exception as ex:
        print("EMI GET error:", ex)
        return jsonify({"error": str(ex)}), 500


@goals_bp.route("/emi/add", methods=["POST"])
@token_required
def add_emi():
    try:
        data         = request.get_json() or {}
        name         = str(data.get("name", "")).strip()
        icon         = str(data.get("icon", "💳"))
        emi_amount   = safe_float(data.get("emi_amount"))
        loan_amount  = safe_float(data.get("loan_amount", 0))
        due_date     = str(data.get("due_date", "")).strip()
        total_months = safe_int(data.get("total_months"))

        if not name:
            return jsonify({"error": "Loan name is required"}), 400
        if emi_amount <= 0:
            return jsonify({"error": "Monthly EMI must be greater than 0"}), 400
        if total_months <= 0:
            return jsonify({"error": "Total months must be greater than 0"}), 400
        if not due_date:
            return jsonify({"error": "EMI end date is required"}), 400

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO emis (user_id, name, icon, emi_amount, loan_amount, due_date, total_months)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (request.user_id, name, icon, emi_amount, loan_amount, due_date, total_months))
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return jsonify({"message": "EMI added successfully!", "id": new_id}), 201
    except Exception as ex:
        print("EMI ADD error:", ex)
        return jsonify({"error": str(ex)}), 500


@goals_bp.route("/emi/<int:emi_id>", methods=["DELETE"])
@token_required
def delete_emi(emi_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM emis WHERE id=? AND user_id=?", (emi_id, request.user_id))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        if affected == 0:
            return jsonify({"error": "EMI not found"}), 404
        return jsonify({"message": "EMI deleted!"}), 200
    except Exception as ex:
        print("EMI DELETE error:", ex)
        return jsonify({"error": str(ex)}), 500


@goals_bp.route("/emi/calculate", methods=["POST"])
@token_required
def calculate_emi():
    try:
        data = request.get_json() or {}
        P    = safe_float(data.get("principal"))
        r    = safe_float(data.get("annual_rate")) / 12 / 100
        n    = safe_int(data.get("tenure_months"))
        if P <= 0 or r <= 0 or n <= 0:
            return jsonify({"error": "Enter valid values"}), 400
        emi   = P * r * math.pow(1+r, n) / (math.pow(1+r, n) - 1)
        total = emi * n
        return jsonify({
            "emi":            round(emi, 2),
            "total_payment":  round(total, 2),
            "total_interest": round(total - P, 2),
            "principal":      round(P, 2)
        }), 200
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500


# ══════════════════════════════════════════════════════
#  SAVINGS GOALS
# ══════════════════════════════════════════════════════

@goals_bp.route("/", methods=["GET"])
@token_required
def get_goals():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM savings_goals WHERE user_id=? ORDER BY created_at DESC", (request.user_id,))
        rows = cursor.fetchall()
        conn.close()

        result = []
        for r in rows:
            g      = dict(r)
            saved  = safe_float(g.get("saved_amount", g.get("current_amount", 0)))
            target = safe_float(g.get("target_amount", 0))
            pct    = min(round(saved / target * 100, 1) if target > 0 else 0, 100)
            result.append({
                "id":            g["id"],
                "name":          g.get("name", ""),
                "icon":          g.get("icon", "🎯"),
                "target_amount": target,
                "saved_amount":  saved,
                "deadline":      g.get("deadline", ""),
                "progress_pct":  pct,
                "status":        g.get("status", "active")
            })
        return jsonify(result), 200
    except Exception as ex:
        print("GOALS GET error:", ex)
        return jsonify({"error": str(ex)}), 500


@goals_bp.route("/add", methods=["POST"])
@token_required
def add_goal():
    try:
        data     = request.get_json() or {}
        name     = str(data.get("name", "")).strip()
        icon     = str(data.get("icon", "🎯"))
        target   = safe_float(data.get("target_amount"))
        saved    = safe_float(data.get("saved_amount", data.get("current_amount", 0)))
        deadline = str(data.get("deadline", "")).strip() or None

        if not name:
            return jsonify({"error": "Goal name is required"}), 400
        if target <= 0:
            return jsonify({"error": "Target amount must be greater than 0"}), 400

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO savings_goals (user_id, name, icon, target_amount, saved_amount, deadline, status)
            VALUES (?, ?, ?, ?, ?, ?, 'active')
        """, (request.user_id, name, icon, target, saved, deadline))
        conn.commit()
        conn.close()
        return jsonify({"message": "Goal added!"}), 201
    except Exception as ex:
        print("GOAL ADD error:", ex)
        return jsonify({"error": str(ex)}), 500


@goals_bp.route("/<int:goal_id>/deposit", methods=["POST"])
@token_required
def deposit_goal(goal_id):
    try:
        data   = request.get_json() or {}
        amount = safe_float(data.get("amount"))
        if amount <= 0:
            return jsonify({"error": "Amount must be > 0"}), 400

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM savings_goals WHERE id=? AND user_id=?", (goal_id, request.user_id))
        goal = cursor.fetchone()
        if not goal:
            conn.close()
            return jsonify({"error": "Goal not found"}), 404

        current   = safe_float(dict(goal).get("saved_amount", dict(goal).get("current_amount", 0)))
        new_saved = current + amount
        status    = "completed" if new_saved >= goal["target_amount"] else "active"

        cursor.execute(
            "UPDATE savings_goals SET saved_amount=?, status=? WHERE id=? AND user_id=?",
            (new_saved, status, goal_id, request.user_id)
        )
        conn.commit()
        conn.close()
        return jsonify({"message": "Deposit added!", "saved_amount": new_saved, "status": status}), 200
    except Exception as ex:
        print("DEPOSIT error:", ex)
        return jsonify({"error": str(ex)}), 500


@goals_bp.route("/<int:goal_id>", methods=["DELETE"])
@token_required
def delete_goal(goal_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM savings_goals WHERE id=? AND user_id=?", (goal_id, request.user_id))
        conn.commit()
        conn.close()
        return jsonify({"message": "Goal deleted!"}), 200
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500


# ══════════════════════════════════════════════════════
#  EMERGENCY FUND
# ══════════════════════════════════════════════════════

@goals_bp.route("/emergency", methods=["GET"])
@token_required
def get_emergency_fund():
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COALESCE(AVG(me), 0) FROM (
                SELECT SUM(amount) as me FROM transactions
                WHERE user_id=? AND type='expense'
                GROUP BY strftime('%Y-%m', date)
                ORDER BY strftime('%Y-%m', date) DESC LIMIT 3
            )
        """, (request.user_id,))
        avg = round(safe_float(cursor.fetchone()[0]), 2)

        cursor.execute("SELECT * FROM emergency_fund WHERE user_id=?", (request.user_id,))
        row = cursor.fetchone()
        conn.close()

        saved = 0
        if row:
            d     = dict(row)
            saved = safe_float(d.get("saved_amount", d.get("current_amount", 0)))

        t3  = round(avg * 3, 2)
        t6  = round(avg * 6, 2)
        p3  = min(round(saved / t3 * 100, 1) if t3 > 0 else 0, 100)
        p6  = min(round(saved / t6 * 100, 1) if t6 > 0 else 0, 100)

        if saved == 0:       status = "not_started"
        elif saved >= t6:    status = "safe"
        elif saved >= t3:    status = "good"
        else:                status = "building"

        return jsonify({
            "saved_amount":       saved,
            "avg_monthly_expense":avg,
            "target_3_months":    t3,
            "target_6_months":    t6,
            "progress_3m":        p3,
            "progress_6m":        p6,
            "status":             status
        }), 200
    except Exception as ex:
        print("EMERGENCY GET error:", ex)
        return jsonify({"error": str(ex)}), 500


@goals_bp.route("/emergency/update", methods=["POST"])
@token_required
def update_emergency_fund():
    try:
        data   = request.get_json() or {}
        amount = safe_float(data.get("amount"))

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO emergency_fund (user_id, saved_amount)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET saved_amount=excluded.saved_amount, updated_at=CURRENT_TIMESTAMP
        """, (request.user_id, amount))
        conn.commit()
        conn.close()
        return jsonify({"message": "Emergency fund updated!"}), 200
    except Exception as ex:
        print("EMERGENCY UPDATE error:", ex)
        return jsonify({"error": str(ex)}), 500


# ══════════════════════════════════════════════════════
#  NOTIFICATIONS
# ══════════════════════════════════════════════════════

@goals_bp.route("/notifications", methods=["GET"])
@token_required
def get_notifications():
    notifications = []
    today      = date.today()
    this_month = today.strftime("%Y-%m")

    try:
        conn   = get_db()
        cursor = conn.cursor()

        # EMI alerts
        cursor.execute("SELECT * FROM emis WHERE user_id=?", (request.user_id,))
        for emi in cursor.fetchall():
            try:
                e    = dict(emi)
                days = days_until(e.get("due_date",""))
                ml   = months_left(e.get("due_date",""))
                ea   = safe_float(e.get("emi_amount",0))
                if ml <= 0: continue
                if days < 0:
                    notifications.append({"type":"emi","priority":"high","icon":"🚨","title":f"Overdue EMI: {e['name']}!","message":f"Was due {e['due_date']} — {formatRupee(ea)}","action":"emi.html"})
                elif days == 0:
                    notifications.append({"type":"emi","priority":"high","icon":"💳","title":f"EMI Due TODAY: {e['name']}","message":f"{formatRupee(ea)} due today!","action":"emi.html"})
                elif days <= 3:
                    notifications.append({"type":"emi","priority":"high","icon":"⏰","title":f"EMI Due in {days} days: {e['name']}","message":f"{formatRupee(ea)} due on {e['due_date']}","action":"emi.html"})
                elif days <= 7:
                    notifications.append({"type":"emi","priority":"medium","icon":"📅","title":f"Upcoming EMI: {e['name']}","message":f"{formatRupee(ea)} due in {days} days","action":"emi.html"})
            except: pass

        # Budget alerts
        cursor.execute("SELECT * FROM budgets WHERE user_id=? AND month=?", (request.user_id, this_month))
        for b in cursor.fetchall():
            cursor.execute("""SELECT COALESCE(SUM(amount),0) FROM transactions
                WHERE user_id=? AND type='expense' AND category=? AND strftime('%Y-%m',date)=?
            """, (request.user_id, b["category"], this_month))
            spent = safe_float(cursor.fetchone()[0])
            limit = safe_float(b["monthly_limit"])
            pct   = (spent / limit * 100) if limit > 0 else 0
            if pct >= 100:
                notifications.append({"type":"budget","priority":"high","icon":"🚨","title":f"{b['category']} Budget Exceeded!","message":f"Spent {formatRupee(spent)} of {formatRupee(limit)}","action":"budget.html"})
            elif pct >= 80:
                notifications.append({"type":"budget","priority":"medium","icon":"⚠️","title":f"{b['category']} Budget Warning ({pct:.0f}%)","message":f"{formatRupee(limit-spent)} remaining","action":"budget.html"})

        # Goal milestones
        cursor.execute("SELECT * FROM savings_goals WHERE user_id=?", (request.user_id,))
        for g in cursor.fetchall():
            gd     = dict(g)
            saved  = safe_float(gd.get("saved_amount", gd.get("current_amount",0)))
            target = safe_float(gd.get("target_amount",0))
            if target <= 0: continue
            pct = (saved / target) * 100
            if pct >= 100:
                notifications.append({"type":"goal","priority":"high","icon":"🎉","title":f"Goal Done: {gd['name']}!","message":f"You hit {formatRupee(target)}!","action":"goals.html"})
            elif pct >= 75:
                notifications.append({"type":"goal","priority":"medium","icon":"🎯","title":f"Almost There: {gd['name']} ({pct:.0f}%)","message":f"{formatRupee(target-saved)} to go!","action":"goals.html"})

        # Emergency fund
        cursor.execute("SELECT * FROM emergency_fund WHERE user_id=?", (request.user_id,))
        ef = cursor.fetchone()
        if ef:
            efd   = dict(ef)
            saved = safe_float(efd.get("saved_amount", efd.get("current_amount",0)))
            cursor.execute("""SELECT COALESCE(AVG(me),0) FROM (
                SELECT SUM(amount) as me FROM transactions
                WHERE user_id=? AND type='expense'
                GROUP BY strftime('%Y-%m',date)
                ORDER BY strftime('%Y-%m',date) DESC LIMIT 3)
            """, (request.user_id,))
            avg = safe_float(cursor.fetchone()[0])
            t3  = avg * 3
            if t3 > 0:
                pct = (saved / t3) * 100
                if pct < 25:
                    notifications.append({"type":"emergency","priority":"high","icon":"🆘","title":"Emergency Fund Critically Low!","message":f"Only {pct:.0f}% funded. Build it up!","action":"goals.html"})
                elif pct < 50:
                    notifications.append({"type":"emergency","priority":"medium","icon":"🛡️","title":"Emergency Fund Needs Attention","message":f"{pct:.0f}% funded — keep going!","action":"goals.html"})

        conn.close()
    except Exception as ex:
        print("NOTIFICATIONS error:", ex)

    order = {"high": 0, "medium": 1, "low": 2}
    notifications.sort(key=lambda x: order.get(x["priority"], 2))
    return jsonify(notifications), 200


def formatRupee(amount):
    return f"₹{amount:,.0f}"