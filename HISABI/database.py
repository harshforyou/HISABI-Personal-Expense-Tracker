import sqlite3

DATABASE = 'expenses.db'

def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    # 1. Users Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')

    # 2. Expenses Table (User ID ke sath)
    c.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            payment_mode TEXT NOT NULL DEFAULT 'UPI',
            expense_date DATE NOT NULL,
            notes TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # 3. Monthly Budget Table (User-wise)
    c.execute('''
        CREATE TABLE IF NOT EXISTS monthly_budget (
            user_id INTEGER NOT NULL,
            month_year TEXT NOT NULL,
            budget_amount REAL NOT NULL,
            PRIMARY KEY (user_id, month_year),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print('Multi-user Database initialized.')

if __name__ == '__main__':
    init_db()