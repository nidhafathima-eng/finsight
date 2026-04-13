"""
FinSight - Profile Routes with Role Support
"""
from flask import Blueprint, request, jsonify
from database import get_db
from routes.auth import token_required, ROLE_CONFIG, VALID_ROLES

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/", methods=["GET"])
@token_required
def get_profile():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT email, name, role, created_at FROM users WHERE id=?", (request.user_id,))
    user = cursor.fetchone()
    conn.close()
    if not user:
        return jsonify({"error": "User not found"}), 404

    role = user["role"] if "role" in user.keys() else "salaried"
    cfg  = ROLE_CONFIG.get(role, ROLE_CONFIG["salaried"])
    return jsonify({
        "email":        user["email"],
        "name":         user["name"] if "name" in user.keys() else "",
        "role":         role,
        "role_label":   cfg["label"],
        "member_since": user["created_at"]
    }), 200


@profile_bp.route("/update-role", methods=["POST"])
@token_required
def update_role():
    data = request.get_json() or {}
    role = data.get("role", "salaried").lower()
    if role not in VALID_ROLES:
        return jsonify({"error": "Invalid role"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET role=? WHERE id=?", (role, request.user_id))
    conn.commit()
    conn.close()

    cfg = ROLE_CONFIG.get(role, ROLE_CONFIG["salaried"])
    return jsonify({
        "message":    "Role updated!",
        "role":       role,
        "role_label": cfg["label"],
        "income_categories":  cfg["income_categories"],
        "expense_categories": cfg["expense_categories"]
    }), 200