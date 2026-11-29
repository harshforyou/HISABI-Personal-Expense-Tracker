import csv
import io
import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, Response, session

app = Flask(__name__)
app.secret_key = 'hisabi_secure_key_123'
DATABASE = 'expenses.db'

PROJECT_INFO = {
    'college': 'SR Institute of Management and Technology',
    'team': ['Harsh', 'Shlok', 'Antra', 'Shivam']
}

CATEGORIES = [
    'Food & Dining', 'Groceries', 'Transport & Fuel', 
    'College & Books', 'Bills & Utilities', 'Entertainment', 
    'Shopping', 'Health & Care', 'Other'
]
PAYMENT_MODES = ['UPI', 'Cash', 'Debit Card', 'Credit Card', 'Net Banking']

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Helper function: Check if logged in
def current_user():
    return session.get('user_id')

@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        u = request.form['username'].strip().lower()
        p = request.form['password'].strip()
        conn = get_db()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', (u, p))
            conn.commit()
            conn.close()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            error = 'Username already taken. Please choose another.'
            conn.close()
    return render_template('register.html', error=error, project_info=PROJECT_INFO)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        u = request.form['username'].strip().lower()
        p = request.form['password'].strip()
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (u, p)).fetchone()
        conn.close()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            error = 'Invalid username or password.'
    return render_template('login.html', error=error, project_info=PROJECT_INFO)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def dashboard():
    uid = current_user()
    if not uid:
        return redirect(url_for('login'))

    m = request.args.get('month', '')
    q = request.args.get('q', '').strip()
    cat = request.args.get('category', '').strip()
    cur_m = m if m else datetime.today().strftime('%Y-%m')

    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT DISTINCT strftime('%Y-%m', expense_date) as m FROM expenses WHERE user_id = ? ORDER BY m DESC", (uid,))
    av_m = [r['m'] for r in c.fetchall() if r['m']]

    cond, params = ["user_id = ?"], [uid]
    if m:
        cond.append("strftime('%Y-%m', expense_date) = ?")
        params.append(m)
    if q:
        cond.append("(title LIKE ? OR notes LIKE ?)")
        params.extend([f'%{q}%', f'%{q}%'])
    if cat:
        cond.append("category = ?")
        params.append(cat)

    where = 'WHERE ' + ' AND '.join(cond)

    c.execute(f'SELECT * FROM expenses {where} ORDER BY expense_date DESC LIMIT 100', params)
    expenses = c.fetchall()

    c.execute(f'SELECT COALESCE(SUM(amount), 0) FROM expenses {where}', params)
    tot = c.fetchone()[0]

    c.execute(f'SELECT category, SUM(amount) FROM expenses {where} GROUP BY category', params)
    cat_rows = c.fetchall()

    c.execute('SELECT budget_amount FROM monthly_budget WHERE user_id = ? AND month_year = ?', (uid, cur_m))
    b_row = c.fetchone()
    budget = float(b_row['budget_amount']) if b_row else 0.0

    c.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE user_id = ? AND strftime('%Y-%m', expense_date) = ?", (uid, cur_m))
    m_tot = float(c.fetchone()[0])
    b_pct = min(round((m_tot / budget) * 100, 1), 100.0) if budget > 0 else 0

    hi = max([float(r['amount']) for r in expenses]) if expenses else 0.0
    conn.close()

    return render_template(
        'index.html',
        expenses=expenses,
        total_spent=round(tot, 2),
        chart_categories=[r[0] for r in cat_rows],
        chart_totals=[float(r[1]) for r in cat_rows],
        available_months=av_m,
        selected_month=m,
        search_query=q,
        category_filter=cat,
        categories=CATEGORIES,
        monthly_budget=budget,
        month_spent_total=m_tot,
        budget_percent=b_pct,
        current_eval_month=cur_m,
        highest_expense=hi,
        project_info=PROJECT_INFO,
        username=session.get('username')
    )

@app.route('/add', methods=['GET', 'POST'])
def add_expense():
    uid = current_user()
    if not uid:
        return redirect(url_for('login'))

    if request.method == 'POST':
        conn = get_db()
        conn.execute('''
            INSERT INTO expenses (user_id, title, amount, category, payment_mode, expense_date, notes) 
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            uid,
            request.form['title'].strip(),
            float(request.form['amount']),
            request.form['category'],
            request.form.get('payment_mode', 'UPI'),
            request.form.get('expense_date') or datetime.today().strftime('%Y-%m-%d'),
            request.form.get('notes', '').strip()
        ))
        conn.commit()
        conn.close()
        return redirect(url_for('dashboard'))

    return render_template(
        'add.html',
        categories=CATEGORIES,
        payment_modes=PAYMENT_MODES,
        today=datetime.today().strftime('%Y-%m-%d'),
        project_info=PROJECT_INFO
    )

@app.route('/set-budget', methods=['POST'])
def set_budget():
    uid = current_user()
    if not uid:
        return redirect(url_for('login'))

    conn = get_db()
    conn.execute('''
        INSERT INTO monthly_budget (user_id, month_year, budget_amount) 
        VALUES (?, ?, ?) 
        ON CONFLICT(user_id, month_year) DO UPDATE SET budget_amount = excluded.budget_amount
    ''', (uid, request.form['month_year'], float(request.form['budget_amount'])))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard', month=request.form['month_year']))

@app.route('/delete/<int:id>', methods=['POST'])
def delete(id):
    uid = current_user()
    if not uid:
        return redirect(url_for('login'))

    conn = get_db()
    conn.execute('DELETE FROM expenses WHERE id = ? AND user_id = ?', (id, uid))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/export')
def export():
    uid = current_user()
    if not uid:
        return redirect(url_for('login'))

    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT id, title, amount, category, payment_mode, expense_date, notes FROM expenses WHERE user_id = ?', (uid,))
    rows = c.fetchall()
    conn.close()

    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(['ID', 'Title', 'Amount', 'Category', 'Mode', 'Date', 'Notes'])
    for r in rows:
        w.writerow(list(r))

    res = Response(out.getvalue(), mimetype='text/csv')
    res.headers['Content-Disposition'] = f'attachment; filename=hisabi_{session.get("username")}.csv'
    return res

@app.route('/about')
def about():
    return render_template('about.html', project_info=PROJECT_INFO)



if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)