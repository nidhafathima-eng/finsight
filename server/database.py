"""
FinSight - Database Setup v4 with Role-Based Access
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "finsight.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT DEFAULT '',
            role TEXT DEFAULT 'salaried',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            monthly_limit REAL NOT NULL,
            month TEXT NOT NULL,
            UNIQUE(user_id, category, month),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            icon TEXT DEFAULT '💳',
            emi_amount REAL NOT NULL,
            loan_amount REAL DEFAULT 0,
            due_date TEXT NOT NULL,
            total_months INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emergency_fund (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            saved_amount REAL DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS savings_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            icon TEXT DEFAULT '🎯',
            target_amount REAL NOT NULL,
            saved_amount REAL DEFAULT 0,
            deadline TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Database initialized successfully")


def init_new_tables():
    """Migrate existing DB — add missing columns safely."""
    conn = get_db()
    cursor = conn.cursor()

    migrations = [
        ("users",          "name TEXT DEFAULT ''"),
        ("users",          "role TEXT DEFAULT 'salaried'"),
        ("emis",           "icon TEXT DEFAULT '💳'"),
        ("emis",           "emi_amount REAL DEFAULT 0"),
        ("emis",           "loan_amount REAL DEFAULT 0"),
        ("emis",           "total_months INTEGER DEFAULT 0"),
        ("emergency_fund", "saved_amount REAL DEFAULT 0"),
        ("savings_goals",  "icon TEXT DEFAULT '🎯'"),
        ("savings_goals",  "saved_amount REAL DEFAULT 0"),
        ("savings_goals",  "status TEXT DEFAULT 'active'"),
    ]

    for table, col_def in migrations:
        try:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col_def}")
        except:
            pass

    conn.commit()
    conn.close()
    print("✅ Tables migrated")


def insert_sample_data(user_id, role="salaried"):
    """Insert role-appropriate sample data."""
    conn = get_db()
    cursor = conn.cursor()

    role_samples = {
        "student": [
            (user_id, 'income',  5000,  'Pocket Money',  '2024-01-01', 'Monthly allowance'),
            (user_id, 'income',  3000,  'Part-time Job', '2024-01-10', 'Weekend work'),
            (user_id, 'expense', 1200,  'Food',          '2024-01-05', 'Canteen & snacks'),
            (user_id, 'expense', 800,   'Transport',     '2024-01-08', 'Bus pass'),
            (user_id, 'expense', 1500,  'Books',         '2024-01-12', 'Semester books'),
            (user_id, 'expense', 600,   'Entertainment', '2024-01-15', 'Movies & outings'),
            (user_id, 'income',  5000,  'Pocket Money',  '2024-02-01', 'Monthly allowance'),
            (user_id, 'expense', 2000,  'Fees',          '2024-02-05', 'Lab fees'),
            (user_id, 'expense', 900,   'Food',          '2024-02-10', 'Canteen'),
            (user_id, 'income',  8000,  'Scholarship',   '2024-02-20', 'Merit scholarship'),
        ],
        "housewife": [
            (user_id, 'income',  30000, 'Household Budget', '2024-01-01', 'Monthly household'),
            (user_id, 'income',  5000,  'Home Business',    '2024-01-10', 'Tiffin service'),
            (user_id, 'expense', 8000,  'Groceries',        '2024-01-05', 'Monthly grocery'),
            (user_id, 'expense', 3000,  'Vegetables',       '2024-01-08', 'Daily vegetables'),
            (user_id, 'expense', 2000,  'Kids Education',   '2024-01-12', 'School fees'),
            (user_id, 'expense', 1500,  'Utilities',        '2024-01-15', 'Electricity & water'),
            (user_id, 'income',  30000, 'Household Budget', '2024-02-01', 'Monthly household'),
            (user_id, 'expense', 5000,  'Clothing',         '2024-02-08', 'Family clothes'),
            (user_id, 'expense', 2500,  'Medical',          '2024-02-14', 'Doctor visit'),
            (user_id, 'income',  6000,  'Home Business',    '2024-02-20', 'Tiffin service'),
        ],
        "business": [
            (user_id, 'income',  150000,'Business Revenue', '2024-01-01', 'Jan revenue'),
            (user_id, 'income',  20000, 'Investments',      '2024-01-05', 'Returns'),
            (user_id, 'expense', 40000, 'Staff Salary',     '2024-01-03', 'Employee pay'),
            (user_id, 'expense', 15000, 'Office Rent',      '2024-01-05', 'Office space'),
            (user_id, 'expense', 8000,  'Marketing',        '2024-01-10', 'Ads & promotions'),
            (user_id, 'expense', 5000,  'Utilities',        '2024-01-15', 'Office bills'),
            (user_id, 'income',  180000,'Business Revenue', '2024-02-01', 'Feb revenue'),
            (user_id, 'expense', 12000, 'Inventory',        '2024-02-08', 'Stock purchase'),
            (user_id, 'expense', 6000,  'Travel',           '2024-02-14', 'Client meetings'),
            (user_id, 'income',  25000, 'Consulting',       '2024-02-20', 'Advisory fee'),
        ],
        "freelancer": [
            (user_id, 'income',  45000, 'Freelance Work',  '2024-01-01', 'Web project'),
            (user_id, 'income',  20000, 'Consulting',      '2024-01-10', 'Business consulting'),
            (user_id, 'expense', 5000,  'Software Tools',  '2024-01-05', 'Subscriptions'),
            (user_id, 'expense', 3000,  'Internet',        '2024-01-08', 'High-speed net'),
            (user_id, 'expense', 8000,  'Rent',            '2024-01-12', 'Home office rent'),
            (user_id, 'expense', 2000,  'Food',            '2024-01-15', 'Work from home meals'),
            (user_id, 'income',  60000, 'Freelance Work',  '2024-02-01', 'App project'),
            (user_id, 'expense', 4000,  'Equipment',       '2024-02-08', 'Peripherals'),
            (user_id, 'expense', 3500,  'Marketing',       '2024-02-14', 'Portfolio site'),
            (user_id, 'income',  15000, 'Teaching',        '2024-02-20', 'Online tutoring'),
        ],
        "salaried": [
            (user_id, 'income',  50000, 'Salary',    '2024-01-01', 'Monthly salary'),
            (user_id, 'income',  8000,  'Freelance', '2024-01-05', 'Side project'),
            (user_id, 'expense', 12000, 'Rent',      '2024-01-03', 'House rent'),
            (user_id, 'expense', 3500,  'Food',      '2024-01-10', 'Groceries & dining'),
            (user_id, 'expense', 2000,  'Travel',    '2024-01-12', 'Metro & cab'),
            (user_id, 'expense', 1500,  'Bills',     '2024-01-15', 'Electricity & internet'),
            (user_id, 'income',  50000, 'Salary',    '2024-02-01', 'Monthly salary'),
            (user_id, 'expense', 5000,  'Shopping',  '2024-02-08', 'Clothes & gadgets'),
            (user_id, 'expense', 4000,  'Food',      '2024-02-14', 'Valentine dinner'),
            (user_id, 'income',  12000, 'Business',  '2024-02-20', 'Consulting fees'),
        ],
        "retired": [
            (user_id, 'income',  25000, 'Pension',      '2024-01-01', 'Monthly pension'),
            (user_id, 'income',  8000,  'Interest',     '2024-01-05', 'FD interest'),
            (user_id, 'expense', 5000,  'Medical',      '2024-01-05', 'Medicines & checkup'),
            (user_id, 'expense', 8000,  'Groceries',    '2024-01-10', 'Monthly groceries'),
            (user_id, 'expense', 3000,  'Utilities',    '2024-01-15', 'Bills'),
            (user_id, 'expense', 2000,  'Entertainment','2024-01-20', 'Temple & outings'),
            (user_id, 'income',  25000, 'Pension',      '2024-02-01', 'Monthly pension'),
            (user_id, 'expense', 6000,  'Medical',      '2024-02-08', 'Doctor visits'),
            (user_id, 'expense', 4000,  'Groceries',    '2024-02-14', 'Groceries'),
            (user_id, 'income',  5000,  'Rent Income',  '2024-02-20', 'Property rent'),
        ],
    }

    sample = role_samples.get(role, role_samples["salaried"])
    cursor.executemany("""
        INSERT INTO transactions (user_id, type, amount, category, date, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, sample)
    conn.commit()
    conn.close()