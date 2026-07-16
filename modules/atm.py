from flask import Blueprint, request, jsonify
from database import get_connection
from modules.auth import login_required

atm_bp = Blueprint("atm", __name__)


# ---------- Setup: wallets table ----------
# This module manages its own small table since it's a bonus feature,
# separate from the core employees/attendance/payroll/leaves tables.

def init_wallet_table():
    """Create the wallets table if it doesn't exist. Call once at startup."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wallets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER UNIQUE NOT NULL,
            balance REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (student_id) REFERENCES employees (id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wallet_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            type TEXT NOT NULL,       -- 'deposit' or 'withdraw'
            amount REAL NOT NULL,
            balance_after REAL NOT NULL,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES employees (id)
        )
    """)
    conn.commit()
    conn.close()


# ---------- Core functions ----------

def get_or_create_wallet(student_id):
    """Fetch a student's wallet, creating one with 0 balance if it doesn't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM wallets WHERE student_id = ?", (student_id,))
    wallet = cursor.fetchone()

    if not wallet:
        cursor.execute(
            "INSERT INTO wallets (student_id, balance) VALUES (?, 0)",
            (student_id,),
        )
        conn.commit()
        cursor.execute("SELECT * FROM wallets WHERE student_id = ?", (student_id,))
        wallet = cursor.fetchone()

    conn.close()
    return dict(wallet)


def deposit(student_id, amount):
    """Add funds to a student's wallet."""
    if amount <= 0:
        return False, "Deposit amount must be positive."

    conn = get_connection()
    cursor = conn.cursor()
    try:
        wallet = get_or_create_wallet(student_id)
        new_balance = wallet["balance"] + amount

        cursor.execute(
            "UPDATE wallets SET balance = ? WHERE student_id = ?",
            (new_balance, student_id),
        )
        cursor.execute(
            """
            INSERT INTO wallet_transactions (student_id, type, amount, balance_after)
            VALUES (?, 'deposit', ?, ?)
            """,
            (student_id, amount, new_balance),
        )
        conn.commit()
        return True, {"new_balance": new_balance}
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def withdraw(student_id, amount):
    """Withdraw funds from a student's wallet, if sufficient balance exists."""
    if amount <= 0:
        return False, "Withdrawal amount must be positive."

    conn = get_connection()
    cursor = conn.cursor()
    try:
        wallet = get_or_create_wallet(student_id)
        if wallet["balance"] < amount:
            return False, "Insufficient balance."

        new_balance = wallet["balance"] - amount

        cursor.execute(
            "UPDATE wallets SET balance = ? WHERE student_id = ?",
            (new_balance, student_id),
        )
        cursor.execute(
            """
            INSERT INTO wallet_transactions (student_id, type, amount, balance_after)
            VALUES (?, 'withdraw', ?, ?)
            """,
            (student_id, amount, new_balance),
        )
        conn.commit()
        return True, {"new_balance": new_balance}
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def get_transaction_history(student_id):
    """Return all wallet transactions for a student, most recent first."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM wallet_transactions WHERE student_id = ? ORDER BY timestamp DESC",
        (student_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ---------- Routes ----------

@atm_bp.route("/wallet/<int:student_id>", methods=["GET"])
@login_required()
def route_get_wallet(student_id):
    wallet = get_or_create_wallet(student_id)
    return jsonify(wallet)


@atm_bp.route("/wallet/<int:student_id>/deposit", methods=["POST"])
@login_required()
def route_deposit(student_id):
    data = request.get_json() or {}
    amount = data.get("amount")
    if amount is None:
        return jsonify({"error": "amount is required"}), 400

    success, result = deposit(student_id, amount)
    return jsonify(result if success else {"error": result}), (200 if success else 400)


@atm_bp.route("/wallet/<int:student_id>/withdraw", methods=["POST"])
@login_required()
def route_withdraw(student_id):
    data = request.get_json() or {}
    amount = data.get("amount")
    if amount is None:
        return jsonify({"error": "amount is required"}), 400

    success, result = withdraw(student_id, amount)
    return jsonify(result if success else {"error": result}), (200 if success else 400)


@atm_bp.route("/wallet/<int:student_id>/transactions", methods=["GET"])
@login_required()
def route_transactions(student_id):
    return jsonify(get_transaction_history(student_id))