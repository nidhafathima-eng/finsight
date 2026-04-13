"""
FinSight - FinBot Chatbot Route
Smarter AI chatbot that answers all finance questions
with personalized data from user's account
"""

from flask import Blueprint, request, jsonify
from database import get_db
from routes.auth import token_required
from datetime import datetime, timedelta

chatbot_bp = Blueprint("chatbot", __name__)


def get_user_data(user_id):
    """Fetch all financial data for personalized responses."""
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now()
    this_month = now.strftime("%Y-%m")
    last_month = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")

    def q(sql, params=()):
        cursor.execute(sql, params)
        return cursor.fetchone()

    def qa(sql, params=()):
        cursor.execute(sql, params)
        return cursor.fetchall()

    total_income  = q("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='income'", (user_id,))[0]
    total_expense = q("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='expense'", (user_id,))[0]
    month_income  = q("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='income' AND strftime('%Y-%m',date)=?", (user_id, this_month))[0]
    month_expense = q("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='expense' AND strftime('%Y-%m',date)=?", (user_id, this_month))[0]
    last_expense  = q("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='expense' AND strftime('%Y-%m',date)=?", (user_id, last_month))[0]

    cats = qa("SELECT category, SUM(amount) as t FROM transactions WHERE user_id=? AND type='expense' AND strftime('%Y-%m',date)=? GROUP BY category ORDER BY t DESC", (user_id, this_month))

    emis  = qa("SELECT * FROM emis WHERE user_id=?", (user_id,))
    goals = qa("SELECT * FROM savings_goals WHERE user_id=? AND status='active'", (user_id,))
    ef    = q("SELECT * FROM emergency_fund WHERE user_id=?", (user_id,))

    budgets = qa("SELECT * FROM budgets WHERE user_id=? AND month=?", (user_id, this_month))
    alerts = []
    for b in budgets:
        spent = q("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='expense' AND category=? AND strftime('%Y-%m',date)=?", (user_id, b["category"], this_month))[0]
        pct = (spent / b["monthly_limit"] * 100) if b["monthly_limit"] > 0 else 0
        if pct >= 80:
            alerts.append({"category": b["category"], "pct": round(pct,1), "spent": spent, "limit": b["monthly_limit"]})

    conn.close()

    saving_rate = ((month_income - month_expense) / month_income * 100) if month_income > 0 else 0
    return {
        "total_income": total_income, "total_expense": total_expense,
        "balance": total_income - total_expense,
        "month_income": month_income, "month_expense": month_expense,
        "month_savings": month_income - month_expense,
        "saving_rate": round(saving_rate, 1),
        "last_expense": last_expense,
        "categories": [dict(c) for c in cats],
        "top_category": dict(cats[0]) if cats else None,
        "emis": [dict(e) for e in emis],
        "goals": [dict(g) for g in goals],
        "emergency_fund": dict(ef) if ef else None,
        "budget_alerts": alerts,
        "this_month": this_month
    }


def generate_response(message, d):
    msg = message.lower().strip()

    # ── Greetings ────────────────────────────────────────────────
    if any(w in msg for w in ["hello", "hi", "hey", "help", "start", "what can"]):
        return """👋 Hi! I'm **FinBot** — your AI finance advisor!

Here's everything I can help you with:

📊 **Spending & Analysis**
• "How am I spending?" • "Spending patterns" • "This month summary"

💰 **Budget & Savings**
• "Budget tips" • "Suggest budget" • "How to save more?"

💳 **EMI & Loans**
• "My EMIs" • "EMI due soon" • "Total loan amount"

🎯 **Goals & Emergency Fund**
• "My goals" • "Emergency fund status" • "Goal progress"

🔔 **Alerts**
• "Any alerts?" • "Budget warnings" • "EMI reminders"

📈 **Finance Advice**
• "Investment tips" • "Debt advice" • "Tax saving tips"

Just ask me anything! 😊"""

    # ── Balance ──────────────────────────────────────────────────
    if any(w in msg for w in ["balance", "how much money", "how much do i have", "net worth"]):
        status = "✅ You're in profit!" if d["balance"] >= 0 else "⚠️ You've spent more than you earned!"
        return f"""💙 **Your Current Balance: {_fmt(d['balance'])}**

💚 Total Income Earned:  {_fmt(d['total_income'])}
❤️  Total Expense Spent: {_fmt(d['total_expense'])}

{status}

This month: {_fmt(d['month_income'])} earned, {_fmt(d['month_expense'])} spent, **{_fmt(d['month_savings'])} {'saved 🎉' if d['month_savings']>=0 else 'overspent ⚠️'}**"""

    # ── Spending Analysis ────────────────────────────────────────
    if any(w in msg for w in ["spending", "spend", "expense", "pattern", "how am i", "analyse", "analyze"]):
        if not d["month_expense"]:
            return "📊 No expenses recorded this month yet. Start adding expenses to get analysis!"

        change = ""
        if d["last_expense"] > 0:
            pct = ((d["month_expense"] - d["last_expense"]) / d["last_expense"]) * 100
            change = f"\n📈 vs last month: **{'⬆️ up' if pct>0 else '⬇️ down'} {abs(pct):.1f}%**"

        cat_text = ""
        if d["categories"]:
            cat_text = "\n\n📋 **Breakdown:**\n" + "\n".join(
                [f"• {c['category']}: {_fmt(c['t'])} ({c['t']/d['month_expense']*100:.0f}%)"
                 for c in d["categories"][:5]])

        rating = "🌟 Excellent saver!" if d["saving_rate"]>=30 else "👍 Good, aim for 30%+" if d["saving_rate"]>=10 else "⚠️ Low savings" if d["saving_rate"]>0 else "🚨 Overspending!"
        return f"""📊 **Spending Analysis — {d['this_month']}**

💸 Spent: **{_fmt(d['month_expense'])}**
💚 Earned: **{_fmt(d['month_income'])}**
💰 Saved: **{_fmt(d['month_savings'])}** ({d['saving_rate']}%){change}

{rating}{cat_text}"""

    # ── EMI Info ─────────────────────────────────────────────────
    if any(w in msg for w in ["emi", "loan", "installment", "due"]):
        if not d["emis"]:
            return "💳 No EMIs added yet. Go to the **EMI Tracker** page to add your loans!"

        total_emi = sum(e["amount"] for e in d["emis"])
        now = datetime.now()
        due_soon = [e for e in d["emis"] if (datetime.strptime(e["next_due_date"], "%Y-%m-%d") - now).days <= 7]

        emi_list = "\n".join([f"• **{e['name']}**: {_fmt(e['amount'])}/month — {e['total_months']-e['paid_months']} months left (due {e['next_due_date']})"
                               for e in d["emis"]])

        alert = ""
        if due_soon:
            alert = f"\n\n🚨 **Due Soon:**\n" + "\n".join([f"• {e['name']} due {e['next_due_date']}!" for e in due_soon])

        return f"""💳 **Your EMIs:**

{emi_list}

💸 Total monthly EMI: **{_fmt(total_emi)}**{alert}

💡 Tip: Always pay EMIs before any other expense to protect your credit score!"""

    # ── Goals ────────────────────────────────────────────────────
    if any(w in msg for w in ["goal", "target", "saving goal", "goals"]):
        if not d["goals"]:
            return "🎯 No savings goals yet! Go to **Goals & Fund** page to add one."

        goal_list = "\n".join([
            f"• **{g['icon']} {g['name']}**: {_fmt(g['current_amount'])} / {_fmt(g['target_amount'])} ({g['current_amount']/g['target_amount']*100:.0f}%)"
            for g in d["goals"]
        ])
        return f"""🎯 **Your Savings Goals:**

{goal_list}

💡 Add money to goals from the **Goals & Fund** page!"""

    # ── Emergency Fund ───────────────────────────────────────────
    if any(w in msg for w in ["emergency", "emergency fund", "safety net", "rainy day"]):
        ef = d["emergency_fund"]
        if not ef or ef["target_amount"] == 0:
            monthly_exp = d["month_expense"]
            suggested = monthly_exp * 6
            return f"""🆘 **Emergency Fund:**

You haven't set up your emergency fund yet!

💡 **Why it matters:** An emergency fund covers 3-6 months of expenses if you lose income or face unexpected costs.

📊 Based on your spending:
• Your monthly expense: {_fmt(monthly_exp)}
• **Suggested target: {_fmt(suggested)}** (6 months)

Go to **Goals & Fund** page to set it up! 🚀"""

        pct = (ef["current_amount"] / ef["target_amount"] * 100) if ef["target_amount"] > 0 else 0
        months_left = ((ef["target_amount"] - ef["current_amount"]) / ef["monthly_contribution"]) if ef.get("monthly_contribution", 0) > 0 else 0

        return f"""🆘 **Emergency Fund Status:**

💰 Saved: **{_fmt(ef['current_amount'])}** of {_fmt(ef['target_amount'])} target
📊 Progress: **{pct:.1f}%** funded
{'✅ Fully funded! Great job!' if pct>=100 else f'📅 At current pace, funded in ~{months_left:.0f} months' if months_left > 0 else ''}

{'🟢 Your safety net is healthy!' if pct>=100 else '🟡 Keep contributing monthly!' if pct>=50 else '🔴 Priority: Build this up ASAP!'}"""

    # ── Alerts ───────────────────────────────────────────────────
    if any(w in msg for w in ["alert", "warning", "notification", "oversp"]):
        alerts = d["budget_alerts"]
        emis = d["emis"]
        now = datetime.now()
        due_soon = [e for e in emis if (datetime.strptime(e["next_due_date"], "%Y-%m-%d") - now).days <= 7]

        if not alerts and not due_soon:
            return "✅ **No alerts right now!** All your budgets are under control and no EMIs due soon. Keep it up! 🎉"

        result = "🔔 **Your Active Alerts:**\n\n"
        for a in alerts:
            result += f"{'🚨' if a['pct']>=100 else '⚠️'} **{a['category']}**: {a['pct']}% of budget used ({_fmt(a['spent'])} / {_fmt(a['limit'])})\n"
        for e in due_soon:
            days = (datetime.strptime(e["next_due_date"], "%Y-%m-%d") - now).days
            result += f"💳 **{e['name']} EMI** due {'today!' if days<=0 else f'in {days} days'} — {_fmt(e['amount'])}\n"
        return result

    # ── Budget Tips ──────────────────────────────────────────────
    if any(w in msg for w in ["budget", "budget tip", "limit"]):
        alerts = d["budget_alerts"]
        if alerts:
            tips = "\n".join([f"• Cut **{a['category']}** spending by {max(0, a['pct']-80):.0f}% to stay within budget" for a in alerts[:3]])
            return f"""💰 **Budget Status:**

{"".join([f"{'🚨' if a['pct']>=100 else '⚠️'} {a['category']}: {a['pct']}% used{chr(10)}" for a in alerts])}

**Action Plan:**
{tips}
• Use the Budget Planner to adjust limits if needed
• Set weekly spending checks every Sunday"""
        return """💰 **Budget Tips:**

✅ No budget warnings right now — great job!

**Smart Budget Rules:**
• **50/30/20**: 50% needs, 30% wants, 20% savings
• Review spending every Sunday evening
• Set limits for your top 3 expense categories
• Use cash for discretionary spending to feel the cost

Type **"suggest budget"** for personalized limits!"""

    # ── Suggest Budget ───────────────────────────────────────────
    if any(w in msg for w in ["suggest", "recommend", "budget plan"]):
        i = d["month_income"]
        if i == 0:
            return "Please add your income transactions first, then I can suggest a budget! 😊"
        return f"""🎯 **Personalized Budget Plan** (Income: {_fmt(i)}):

| Category | Suggested | Rule |
|----------|-----------|------|
| 🏠 Rent & Bills | {_fmt(i*0.30)} | 30% |
| 🍔 Food | {_fmt(i*0.15)} | 15% |
| 🚌 Travel | {_fmt(i*0.10)} | 10% |
| 🛍️ Shopping | {_fmt(i*0.05)} | 5% |
| 💳 EMI/Loans | {_fmt(i*0.15)} | 15% |
| 💰 Savings | {_fmt(i*0.20)} | 20% |
| 📦 Other | {_fmt(i*0.05)} | 5% |

Go to **Budget Planner** to set these! 💪"""

    # ── Saving Tips ──────────────────────────────────────────────
    if any(w in msg for w in ["save", "saving", "how to save", "reduce"]):
        rate = d["saving_rate"]
        top = d["top_category"]
        tip = f"• Your top expense is **{top['category']}** — try reducing it by 10-15%" if top else ""
        return f"""💡 **Personalized Saving Tips:**

Current saving rate: **{rate}%** {'🌟' if rate>=30 else '👍' if rate>=10 else '⚠️'}
Target: **30%+** of income

**Your Action Plan:**
{tip}
• Pay yourself first — save before spending
• Cancel subscriptions you don't use monthly
• Cook at home 4+ days a week
• Use the 24-hour rule before big purchases
• Track every expense — awareness cuts spending 15%
• Set up automatic savings on salary day

Monthly saving target: **{_fmt(d['month_income']*0.2)}** (20% of income)"""

    # ── Monthly Summary ──────────────────────────────────────────
    if any(w in msg for w in ["summary", "this month", "monthly", "overview", "report"]):
        score = min(100, max(0, int(d["saving_rate"] * 2 + (30 if d["month_savings"]>=0 else -20))))
        return f"""📅 **{d['this_month']} Financial Summary:**

💚 Income:       {_fmt(d['month_income'])}
❤️  Expenses:    {_fmt(d['month_expense'])}
💙 Savings:      {_fmt(d['month_savings'])}
📊 Saving Rate:  {d['saving_rate']}%
🏆 Health Score: {score}/100

💳 Active EMIs: {len(d['emis'])} (Total {_fmt(sum(e['amount'] for e in d['emis']))}/month)
🎯 Active Goals: {len(d['goals'])}
🔔 Budget Alerts: {len(d['budget_alerts'])}

{'✅ Great month! Keep it up!' if d['saving_rate']>=20 else '💪 Work on reducing expenses next month!'}"""

    # ── Investment ───────────────────────────────────────────────
    if any(w in msg for w in ["invest", "stock", "mutual fund", "sip", "fd", "fixed deposit"]):
        return f"""📈 **Investment Guide:**

**Before investing, ensure you have:**
✅ 3-6 months emergency fund ({_fmt(d['month_expense']*6)} for you)
✅ All high-interest debt cleared
✅ Monthly budget under control

**Beginner Options (Low to High Risk):**
1. 🏦 **Fixed Deposits (FD)** — 6-7% returns, safest
2. 📊 **PPF/NPS** — tax saving + retirement (80C benefit)
3. 📱 **Debt Mutual Funds** — 7-9%, low risk
4. 📈 **Index Funds (SIP)** — 10-12% long term, start ₹500/month
5. 💹 **Stocks** — highest returns, highest risk, need research

💡 Start with just {_fmt(d['month_income']*0.1)} SIP (10% of income)!"""

    # ── Debt ─────────────────────────────────────────────────────
    if any(w in msg for w in ["debt", "loan repay", "credit card", "interest"]):
        emi_total = sum(e["amount"] for e in d["emis"])
        emi_pct   = (emi_total / d["month_income"] * 100) if d["month_income"] > 0 else 0
        status = "✅ Good!" if emi_pct < 30 else "⚠️ High! Try to reduce debt" if emi_pct < 50 else "🚨 Debt load is very high!"
        return f"""💳 **Debt Management:**

Your EMI-to-income ratio: **{emi_pct:.0f}%** {status}
(Recommended: keep below 30%)

Monthly EMI total: {_fmt(emi_total)} of {_fmt(d['month_income'])} income

**Payoff Strategy:**
1. List all debts highest interest first
2. Pay minimum on all, extra on highest interest
3. Once cleared, move to next highest
4. Never skip EMI — it hurts credit score badly

💡 Avoid taking new loans until existing ones are <30% of income!"""

    # ── Tax ──────────────────────────────────────────────────────
    if any(w in msg for w in ["tax", "tax saving", "80c", "income tax"]):
        return """📋 **Tax Saving Tips (India):**

**Section 80C** (Up to ₹1.5 lakh deduction):
• 🏦 PPF — 7.1% returns + tax free
• 📊 ELSS Mutual Funds — 3 year lock-in
• 🏠 Home Loan Principal repayment
• 📚 Children's tuition fees
• 🛡️ Life Insurance Premium

**Other Deductions:**
• 80D — Health Insurance (up to ₹25,000)
• 80CCD(1B) — NPS extra ₹50,000
• HRA — if paying rent

💡 Invest in 80C instruments early in the year, not at last minute!"""

    # ── Emergency Fund advice ────────────────────────────────────
    if any(w in msg for w in ["emergency fund", "safety", "fund"]):
        ef = d["emergency_fund"]
        monthly = d["month_expense"]
        target = monthly * 6
        if ef:
            pct = (ef["current_amount"] / ef["target_amount"] * 100) if ef["target_amount"] > 0 else 0
            return f"""🆘 Your emergency fund is **{pct:.0f}% funded** ({_fmt(ef['current_amount'])} of {_fmt(ef['target_amount'])}).\n\n{'✅ Great — you are financially protected!' if pct>=100 else f'💡 Add {_fmt(ef["monthly_contribution"])} monthly to reach your goal.'}"""
        return f"🆘 Set up your emergency fund! Target: **{_fmt(target)}** (6 months of your expenses). Start with ₹500-1000/month!"

    # ── Greet by name ────────────────────────────────────────────
    if any(w in msg for w in ["thank", "thanks", "good", "great", "awesome"]):
        return "😊 You're welcome! Ask me anything else about your finances anytime!"

    if any(w in msg for w in ["bye", "exit", "close", "quit"]):
        return "👋 Goodbye! Keep tracking your expenses and stay financially fit! 💪"

    # ── Catch-all smart response ──────────────────────────────────
    return f"""🤔 I couldn't find a specific answer for that, but here's your quick summary:

💙 Balance: **{_fmt(d['balance'])}**
📊 This month: Earned {_fmt(d['month_income'])}, Spent {_fmt(d['month_expense'])}
🔔 Alerts: {len(d['budget_alerts'])} budget warning(s), {len(d['emis'])} active EMI(s)

Try asking me:
• "spending analysis" • "budget tips" • "my EMIs"
• "savings goals" • "how to save?" • "investment tips"
• "alerts" • "this month summary" 😊"""


def _fmt(amount):
    """Format number as Indian Rupee."""
    try:
        return "₹" + f"{float(amount):,.0f}"
    except:
        return "₹0"


@chatbot_bp.route("/chat", methods=["POST"])
@token_required
def chat():
    data = request.get_json()
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Message required"}), 400

    user_data = get_user_data(request.user_id)
    response  = generate_response(message, user_data)

    return jsonify({
        "response": response,
        "timestamp": datetime.now().strftime("%H:%M")
    }), 200

# The generate_response function already handles most queries.
# Additional EMI/Goal intent matching is handled via the keyword lists.
# The chatbot will answer "emi", "goal", "emergency fund" queries
# through the default response with menu options shown.
