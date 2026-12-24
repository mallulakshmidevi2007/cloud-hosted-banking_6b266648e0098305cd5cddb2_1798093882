from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps
from pathlib import Path
import sqlite3
from datetime import date

app = Flask(__name__)
app.secret_key = "change-this-demo-secret-key"
DB_PATH = Path(__file__).with_name("bankinsight.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            account_number TEXT NOT NULL UNIQUE,
            balance REAL NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            kind TEXT NOT NULL,
            amount REAL NOT NULL,
            note TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );
        """)
        count = db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        if count == 0:
            samples = [
                ("Ananya Rao", "ananya@example.com", "9876543210", "BI1001", 12500.00),
                ("Rahul Kumar", "rahul@example.com", "9876501234", "BI1002", 8400.00),
                ("Priya Sharma", "priya@example.com", "9123456780", "BI1003", 21600.00),
            ]
            db.executemany(
                "INSERT INTO customers(name,email,phone,account_number,balance) VALUES(?,?,?,?,?)",
                samples
            )
        db.commit()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if username == "admin" and password == "admin123":
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "error")
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as db:
        total_customers = db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        total_balance = db.execute("SELECT COALESCE(SUM(balance),0) FROM customers").fetchone()[0]
        total_transactions = db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        recent = db.execute("""
            SELECT t.*, c.name, c.account_number
            FROM transactions t JOIN customers c ON c.id=t.customer_id
            ORDER BY t.id DESC LIMIT 8
        """).fetchall()
        customers = db.execute("SELECT * FROM customers ORDER BY id DESC LIMIT 5").fetchall()
        totals = db.execute("""
            SELECT kind, COALESCE(SUM(amount),0) AS total
            FROM transactions GROUP BY kind
        """).fetchall()
    amounts = {"Deposit": 0, "Withdrawal": 0}
    for item in totals:
        amounts[item["kind"]] = item["total"]
    return render_template("dashboard.html", total_customers=total_customers,
        total_balance=total_balance, total_transactions=total_transactions,
        recent=recent, customers=customers, amounts=amounts)

@app.route("/customers", methods=["GET", "POST"])
@login_required
def customers_page():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        account = request.form.get("account_number", "").strip()
        try:
            opening = float(request.form.get("opening_balance", "0"))
            if not name or not email or not phone or not account or opening < 0:
                raise ValueError
            with get_db() as db:
                db.execute("INSERT INTO customers(name,email,phone,account_number,balance) VALUES(?,?,?,?,?)",
                           (name, email, phone, account, opening))
                db.commit()
            flash("Customer added successfully.", "success")
        except (ValueError, sqlite3.IntegrityError):
            flash("Please enter valid details. Account number must be unique and balance cannot be negative.", "error")
        return redirect(url_for("customers_page"))
    search = request.args.get("q", "").strip()
    with get_db() as db:
        customers = db.execute("""
            SELECT * FROM customers
            WHERE name LIKE ? OR account_number LIKE ? OR phone LIKE ?
            ORDER BY id DESC
        """, (f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()
    return render_template("customers.html", customers=customers, search=search)

@app.route("/transactions", methods=["GET", "POST"])
@login_required
def transactions_page():
    if request.method == "POST":
        try:
            customer_id = int(request.form.get("customer_id", "0"))
            kind = request.form.get("kind", "")
            amount = float(request.form.get("amount", "0"))
            note = request.form.get("note", "").strip() or kind
            if kind not in ("Deposit", "Withdrawal") or amount <= 0:
                raise ValueError
            with get_db() as db:
                customer = db.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone()
                if customer is None:
                    raise ValueError
                if kind == "Withdrawal" and customer["balance"] < amount:
                    flash("Insufficient balance. Withdrawal was not processed.", "error")
                    return redirect(url_for("transactions_page"))
                new_balance = customer["balance"] + amount if kind == "Deposit" else customer["balance"] - amount
                db.execute("UPDATE customers SET balance=? WHERE id=?", (new_balance, customer_id))
                db.execute("INSERT INTO transactions(customer_id,kind,amount,note,created_at) VALUES(?,?,?,?,?)",
                           (customer_id, kind, amount, note, date.today().isoformat()))
                db.commit()
            flash(f"{kind} completed successfully.", "success")
        except (ValueError, TypeError):
            flash("Enter a valid customer and an amount greater than zero.", "error")
        return redirect(url_for("transactions_page"))
    with get_db() as db:
        customers = db.execute("SELECT * FROM customers ORDER BY name").fetchall()
        transactions = db.execute("""
            SELECT t.*, c.name, c.account_number FROM transactions t
            JOIN customers c ON c.id=t.customer_id ORDER BY t.id DESC LIMIT 50
        """).fetchall()
    return render_template("transactions.html", customers=customers, transactions=transactions)

@app.route("/reports")
@login_required
def reports():
    with get_db() as db:
        rows = db.execute("""
            SELECT kind, COUNT(*) AS count, COALESCE(SUM(amount),0) AS total
            FROM transactions GROUP BY kind
        """).fetchall()
        top = db.execute("SELECT name, account_number, balance FROM customers ORDER BY balance DESC LIMIT 5").fetchall()
        customer_count = db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        total_balance = db.execute("SELECT COALESCE(SUM(balance),0) FROM customers").fetchone()[0]
    summary = {"Deposit": {"count": 0, "total": 0}, "Withdrawal": {"count": 0, "total": 0}}
    for row in rows:
        summary[row["kind"]] = {"count": row["count"], "total": row["total"]}
    return render_template("reports.html", summary=summary, top=top,
                           customer_count=customer_count, total_balance=total_balance)

@app.route("/health")
def health():
    return {"status": "ok", "application": "BankInsight"}

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
