import os
from decimal import Decimal, InvalidOperation
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection, initialize_db


app = Flask(__name__)

# Secret key: use an environment variable for public deployment.
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "local-development-key-change-before-deployment"
)

# Session security
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("FLASK_ENV") == "production"
)

# Enable CSRF protection
csrf = CSRFProtect(app)

# Initialize database
initialize_db()


def get_valid_amount(value):
    """Validate and return an amount with two decimal places."""
    try:
        amount = Decimal(value).quantize(Decimal("0.01"))

        if not amount.is_finite() or amount <= 0:
            return None

        if amount > Decimal("1000000000"):
            return None

        return float(amount)

    except (InvalidOperation, ValueError, TypeError):
        return None


def login_required():
    if "user_id" not in session:
        flash("Please login first.", "error")
        return False
    return True


# HOME
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)
        conn = get_db_connection()

        try:
            cursor = conn.execute(
                """
                INSERT INTO users (username, email, password)
                VALUES (?, ?, ?)
                """,
                (username, email, hashed_password)
            )

            conn.execute(
                "INSERT INTO accounts (user_id, balance) VALUES (?, ?)",
                (cursor.lastrowid, 0)
            )

            conn.commit()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for("login"))

        except Exception:
            conn.rollback()
            flash("Registration failed. Email may already exist.", "error")

        finally:
            conn.close()

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# DASHBOARD
@app.route("/dashboard")
def dashboard():

    if not login_required():
        return redirect(url_for("login"))

    conn = get_db_connection()

    account = conn.execute(
        "SELECT * FROM accounts WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()

    if account is None:
        conn.close()
        session.clear()
        flash("Account not found.", "error")
        return redirect(url_for("login"))

    transactions = conn.execute(
        """
        SELECT * FROM transactions
        WHERE account_id = ?
        ORDER BY date DESC
        """,
        (account["id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        account=account,
        transactions=transactions
    )


# DEPOSIT
@app.route("/deposit", methods=["GET", "POST"])
def deposit():

    if not login_required():
        return redirect(url_for("login"))

    if request.method == "POST":

        amount = get_valid_amount(request.form.get("amount", ""))

        if amount is None:
            flash("Enter a valid positive amount.", "error")
            return redirect(url_for("deposit"))

        conn = get_db_connection()

        try:
            conn.execute("BEGIN IMMEDIATE")

            account = conn.execute(
                "SELECT * FROM accounts WHERE user_id = ?",
                (session["user_id"],)
            ).fetchone()

            if account is None:
                conn.rollback()
                flash("Account not found.", "error")
                return redirect(url_for("dashboard"))

            conn.execute(
                "UPDATE accounts SET balance = balance + ? WHERE id = ?",
                (amount, account["id"])
            )

            conn.execute(
                """
                INSERT INTO transactions
                (account_id, transaction_type, amount)
                VALUES (?, ?, ?)
                """,
                (account["id"], "Deposit", amount)
            )

            conn.commit()
            flash("Deposit successful!", "success")

        except Exception:
            conn.rollback()
            flash("Deposit failed. Please try again.", "error")

        finally:
            conn.close()

        return redirect(url_for("dashboard"))

    return render_template("deposit.html")


# WITHDRAW
@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():

    if not login_required():
        return redirect(url_for("login"))

    if request.method == "POST":

        amount = get_valid_amount(request.form.get("amount", ""))

        if amount is None:
            flash("Enter a valid positive amount.", "error")
            return redirect(url_for("withdraw"))

        conn = get_db_connection()

        try:
            conn.execute("BEGIN IMMEDIATE")

            account = conn.execute(
                "SELECT * FROM accounts WHERE user_id = ?",
                (session["user_id"],)
            ).fetchone()

            if account is None or account["balance"] < amount:
                conn.rollback()
                flash("Insufficient balance or account not found.", "error")
                return redirect(url_for("withdraw"))

            conn.execute(
                "UPDATE accounts SET balance = balance - ? WHERE id = ?",
                (amount, account["id"])
            )

            conn.execute(
                """
                INSERT INTO transactions
                (account_id, transaction_type, amount)
                VALUES (?, ?, ?)
                """,
                (account["id"], "Withdrawal", amount)
            )

            conn.commit()
            flash("Withdrawal successful!", "success")

        except Exception:
            conn.rollback()
            flash("Withdrawal failed. Please try again.", "error")

        finally:
            conn.close()

        return redirect(url_for("dashboard"))

    return render_template("withdraw.html")


# TRANSFER
@app.route("/transfer", methods=["GET", "POST"])
def transfer():

    if not login_required():
        return redirect(url_for("login"))

    if request.method == "POST":

        amount = get_valid_amount(request.form.get("amount", ""))
        recipient_email = request.form.get(
            "recipient_email", ""
        ).strip().lower()

        if amount is None:
            flash("Enter a valid positive amount.", "error")
            return redirect(url_for("transfer"))

        if not recipient_email:
            flash("Enter recipient email.", "error")
            return redirect(url_for("transfer"))

        conn = get_db_connection()

        try:
            conn.execute("BEGIN IMMEDIATE")

            sender = conn.execute(
                "SELECT * FROM accounts WHERE user_id = ?",
                (session["user_id"],)
            ).fetchone()

            recipient = conn.execute(
                """
                SELECT accounts.*
                FROM accounts
                JOIN users ON accounts.user_id = users.id
                WHERE users.email = ?
                """,
                (recipient_email,)
            ).fetchone()

            if sender is None or recipient is None:
                conn.rollback()
                flash("Sender or recipient account not found.", "error")
                return redirect(url_for("transfer"))

            if sender["id"] == recipient["id"]:
                conn.rollback()
                flash("You cannot transfer to your own account.", "error")
                return redirect(url_for("transfer"))

            if sender["balance"] < amount:
                conn.rollback()
                flash("Insufficient balance.", "error")
                return redirect(url_for("transfer"))

            conn.execute(
                "UPDATE accounts SET balance = balance - ? WHERE id = ?",
                (amount, sender["id"])
            )

            conn.execute(
                "UPDATE accounts SET balance = balance + ? WHERE id = ?",
                (amount, recipient["id"])
            )

            conn.execute(
                """
                INSERT INTO transactions
                (account_id, transaction_type, amount)
                VALUES (?, ?, ?)
                """,
                (sender["id"], "Transfer Sent", amount)
            )

            conn.execute(
                """
                INSERT INTO transactions
                (account_id, transaction_type, amount)
                VALUES (?, ?, ?)
                """,
                (recipient["id"], "Transfer Received", amount)
            )

            conn.commit()
            flash("Transfer successful!", "success")

        except Exception:
            conn.rollback()
            flash("Transfer failed. Please try again.", "error")

        finally:
            conn.close()

        return redirect(url_for("dashboard"))

    return render_template("transfer.html")


# LOGOUT
@app.route("/logout", methods=["POST"])
def logout():

    session.clear()
    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# RUN APPLICATION
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)