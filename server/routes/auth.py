"""
FinSight - Authentication Routes with Role-Based Access
"""
from flask import Blueprint, request, jsonify
from database import get_db, insert_sample_data
import bcrypt, jwt, os
from datetime import datetime, timedelta
from functools import wraps

auth_bp = Blueprint("auth", __name__)
SECRET_KEY = os.getenv("SECRET_KEY", "finsight_secret_key_2024")

VALID_ROLES = ["student", "housewife", "salaried", "business", "freelancer", "retired"]

ROLE_CONFIG = {
    "student": {
        "label": "🎓 Student",
        "income_categories":  ["Pocket Money", "Scholarship", "Part-time Job", "Tutoring", "Stipend", "Gifts", "Other"],
        "expense_categories": ["Food", "Transport", "Books", "Fees", "Entertainment", "Clothing", "Mobile", "Other"],
        "tips": ["Track pocket money carefully", "Save at least 20% of income", "Avoid impulse purchases"],
        "color": "#3498db"
    },
    "housewife": {
        "label": "🏠 Housewife",
        "income_categories":  ["Household Budget", "Home Business", "Tuition", "Crafts & Sales", "Gifts", "Rental Income", "Other"],
        "expense_categories": ["Groceries", "Vegetables", "Kids Education", "Utilities", "Clothing", "Medical", "Entertainment", "Other"],
        "tips": ["Maintain a grocery budget", "Track household spending weekly", "Save for emergencies"],
        "color": "#e91e63"
    },
    "salaried": {
        "label": "💼 Salaried",
        "income_categories":  ["Salary", "Bonus", "Freelance", "Investments", "Rental Income", "Other"],
        "expense_categories": ["Rent", "Food", "Travel", "Bills", "Shopping", "Medical", "Entertainment", "EMI", "Other"],
        "tips": ["Follow 50/30/20 rule", "Invest 15% of salary", "Build 6 months emergency fund"],
        "color": "#2ecc71"
    },
    "business": {
        "label": "🏢 Business",
        "income_categories":  ["Business Revenue", "Consulting", "Investments", "Rental Income", "Other Income", "Other"],
        "expense_categories": ["Staff Salary", "Office Rent", "Marketing", "Inventory", "Utilities", "Travel", "Equipment", "Taxes", "Other"],
        "tips": ["Separate personal and business finances", "Track GST and taxes", "Maintain profit margins"],
        "color": "#9b59b6"
    },
    "freelancer": {
        "label": "💻 Freelancer",
        "income_categories":  ["Freelance Work", "Consulting", "Teaching", "Royalties", "Product Sales", "Other"],
        "expense_categories": ["Software Tools", "Internet", "Equipment", "Marketing", "Food", "Rent", "Travel", "Other"],
        "tips": ["Invoice on time, follow up payments", "Save 30% for taxes", "Build 3-month emergency fund"],
        "color": "#f39c12"
    },
    "retired": {
        "label": "🌅 Retired",
        "income_categories":  ["Pension", "Interest", "Rent Income", "Dividends", "Family Support", "Other"],
        "expense_categories": ["Medical", "Groceries", "Utilities", "Entertainment", "Travel", "Gifts", "Other"],
        "tips": ["Monitor medical expenses", "Invest in stable fixed deposits", "Plan for healthcare costs"],
        "color": "#27ae60"
    },
}


def generate_token(user_id, email, role):
    payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            return jsonify({"error": "Token missing"}), 401
        try:
            data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            request.user_id    = data["user_id"]
            request.user_email = data["email"]
            request.user_role  = data.get("role", "salaried")
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired, please login again"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
        return f(*args, **kwargs)
    return decorated


@auth_bp.route("/signup", methods=["POST"])
def signup():
    data     = request.get_json() or {}
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")
    name     = data.get("name", "").strip()
    role     = data.get("role", "salaried").lower()

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if not name:
        return jsonify({"error": "Please enter your name"}), 400
    if role not in VALID_ROLES:
        role = "salaried"

    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (email, password, name, role) VALUES (?, ?, ?, ?)",
            (email, hashed.decode("utf-8"), name, role)
        )
        conn.commit()
        user_id = cursor.lastrowid
        insert_sample_data(user_id, role)
        token = generate_token(user_id, email, role)
        cfg   = ROLE_CONFIG.get(role, ROLE_CONFIG["salaried"])
        return jsonify({
            "message": "Account created!",
            "token":   token,
            "email":   email,
            "name":    name,
            "role":    role,
            "role_label": cfg["label"]
        }), 201
    except Exception as e:
        if "UNIQUE constraint failed" in str(e):
            return jsonify({"error": "Email already registered"}), 409
        return jsonify({"error": "Signup failed"}), 500
    finally:
        conn.close()


@auth_bp.route("/login", methods=["POST"])
def login():
    data     = request.get_json() or {}
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    conn.close()

    if not user:
        return jsonify({"error": "Email not found"}), 404
    if not bcrypt.checkpw(password.encode("utf-8"), user["password"].encode("utf-8")):
        return jsonify({"error": "Incorrect password"}), 401

    role  = user["role"] if "role" in user.keys() else "salaried"
    name  = user["name"] if "name" in user.keys() else ""
    token = generate_token(user["id"], email, role)
    cfg   = ROLE_CONFIG.get(role, ROLE_CONFIG["salaried"])
    return jsonify({
        "message":    "Login successful!",
        "token":      token,
        "email":      email,
        "name":       name,
        "role":       role,
        "role_label": cfg["label"]
    }), 200


@auth_bp.route("/verify", methods=["GET"])
@token_required
def verify():
    return jsonify({"valid": True, "email": request.user_email, "role": request.user_role}), 200


@auth_bp.route("/roles", methods=["GET"])
def get_roles():
    """Return all available roles and their categories."""
    return jsonify({
        role: {
            "label":               cfg["label"],
            "income_categories":   cfg["income_categories"],
            "expense_categories":  cfg["expense_categories"],
            "tips":                cfg["tips"],
            "color":               cfg["color"]
        }
        for role, cfg in ROLE_CONFIG.items()
    }), 200


@auth_bp.route("/categories", methods=["GET"])
@token_required
def get_categories():
    """Return income/expense categories for this user's role."""
    role = request.user_role
    cfg  = ROLE_CONFIG.get(role, ROLE_CONFIG["salaried"])
    return jsonify({
        "role":               role,
        "role_label":         cfg["label"],
        "income_categories":  cfg["income_categories"],
        "expense_categories": cfg["expense_categories"],
        "tips":               cfg["tips"],
        "color":              cfg["color"]
    }), 200