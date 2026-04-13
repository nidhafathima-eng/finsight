"""FinSight - Main Flask App"""

from flask import Flask
from flask_cors import CORS
from database import init_db, init_new_tables
from routes.auth import auth_bp
from routes.transactions import transactions_bp
from routes.reports import reports_bp
from routes.profile import profile_bp
from routes.budget import budget_bp
from routes.ai_analysis import ai_bp
from routes.chatbot import chatbot_bp
from routes.goals import goals_bp
import os
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "finsight_secret_key_2024")
CORS(app, supports_credentials=True, origins=["http://localhost:5500","http://127.0.0.1:5500"])

app.register_blueprint(auth_bp,         url_prefix="/api/auth")
app.register_blueprint(transactions_bp, url_prefix="/api/transactions")
app.register_blueprint(reports_bp,      url_prefix="/api/reports")
app.register_blueprint(profile_bp,      url_prefix="/api/profile")
app.register_blueprint(budget_bp,       url_prefix="/api/budget")
app.register_blueprint(ai_bp,           url_prefix="/api/ai")
app.register_blueprint(chatbot_bp,      url_prefix="/api/chatbot")
app.register_blueprint(goals_bp,        url_prefix="/api/goals")

with app.app_context():
    init_db()
    init_new_tables()

if __name__ == "__main__":
    print("🚀 FinSight server running at http://localhost:5000")
    app.run(debug=True, port=5000)
