# 💰 FinSight – Personal Finance Management System

A full-stack web app to track income, expenses, and view analytics.

**Tech Stack:** HTML + CSS + JavaScript (Frontend) | Python Flask (Backend) | SQLite (Database)

---

## 📁 Project Structure

```
finsight/
├── server/                  ← Python Flask Backend
│   ├── app.py               ← Main server entry point
│   ├── database.py          ← SQLite DB setup & helpers
│   ├── requirements.txt     ← Python packages
│   ├── .env                 ← Secret keys (don't share)
│   └── routes/
│       ├── auth.py          ← Login, Signup, JWT auth
│       ├── transactions.py  ← Add/Edit/Delete income & expenses
│       ├── reports.py       ← Analytics data endpoints
│       └── profile.py       ← User profile endpoint
│
└── client/                  ← HTML/CSS/JS Frontend
    ├── css/
    │   └── style.css        ← All styles
    ├── js/
    │   └── utils.js         ← Shared: API calls, auth, helpers
    └── pages/
        ├── login.html           ← Login & Signup
        ├── dashboard.html       ← Home with summary cards
        ├── add-income.html      ← Add Income form
        ├── add-expense.html     ← Add Expense form
        ├── history.html         ← All transactions table
        ├── edit-transaction.html← Edit a transaction
        ├── reports.html         ← Charts & analytics
        └── profile.html         ← User profile & logout
```

---

## 🚀 Setup & Run Instructions

### Step 1 — Install Python (if not installed)
Download from https://python.org (Python 3.10 or newer)

### Step 2 — Open the project in VS Code
```
File → Open Folder → select the finsight/ folder
```

### Step 3 — Open Terminal in VS Code
```
View → Terminal  (or Ctrl + `)
```

### Step 4 — Navigate to server folder
```bash
cd server
```

### Step 5 — Create a virtual environment
```bash
python -m venv venv
```

### Step 6 — Activate virtual environment
**Windows:**
```bash
venv\Scripts\activate
```
**Mac/Linux:**
```bash
source venv/bin/activate
```

### Step 7 — Install Python packages
```bash
pip install -r requirements.txt
```

### Step 8 — Start the backend server
```bash
python app.py
```
You should see: `🚀 FinSight server running at http://localhost:5000`

---

### Step 9 — Open the Frontend

**Option A — VS Code Live Server (Recommended):**
1. Install the "Live Server" extension in VS Code
2. Right-click `client/pages/login.html`
3. Click "Open with Live Server"
4. Browser opens at `http://127.0.0.1:5500/client/pages/login.html`

**Option B — Direct File:**
Just double-click `client/pages/login.html` to open in browser

---

## 🔑 Test Login

After signup, sample data is automatically added to your account.

Or create an account with:
- Email: `test@example.com`
- Password: `test123`

---

## 📦 Python Packages Used

| Package | Purpose |
|---------|---------|
| flask | Web framework |
| flask-cors | Allow frontend to call backend |
| bcrypt | Secure password hashing |
| PyJWT | JWT token authentication |
| python-dotenv | Load .env variables |

---

## 🛡️ Security Features

- Passwords hashed with bcrypt (never stored as plain text)
- JWT tokens expire after 24 hours
- Every API route protected with `@token_required` middleware
- Each user can only access their own data (user_id filter on all queries)
