from flask import Blueprint, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_connection

auth_bp = Blueprint("auth", __name__)


def create_user(username, password, role="employee", employee_id=None):
    """
    Create a new user account with a securely hashed password.
    role: 'admin' or 'employee'
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        password_hash = generate_password_hash(password)
        cursor.execute(
            """
            INSERT INTO users (username, password_hash, role, employee_id)
            VALUES (?, ?, ?, ?)
            """,
            (username, password_hash, role, employee_id),
        )
        conn.commit()
        return True, "User created successfully."
    except Exception as e:
        return False, f"Error creating user: {e}"
    finally:
        conn.close()


def verify_user(username, password):
    """
    Check username/password against the database.
    Returns the user row (as dict) if valid, otherwise None.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()

    if user and check_password_hash(user["password_hash"], password):
        return dict(user)
    return None


def current_user():
    """
    Return the logged-in user's info from the session, or None.
    """
    if "user_id" in session:
        return {
            "id": session.get("user_id"),
            "username": session.get("username"),
            "role": session.get("role"),
            "employee_id": session.get("employee_id"),
        }
    return None


def login_required(role=None):
    """
    Decorator to protect routes.
    Usage:
        @login_required()            -> any logged-in user
        @login_required(role="admin") -> only admins
    """
    def decorator(f):
        from functools import wraps

        @wraps(f)
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user:
                flash("Please log in to continue.", "error")
                return redirect(url_for("auth.login"))
            if role and user["role"] != role:
                flash("You do not have permission to access this page.", "error")
                return redirect(url_for("auth.login"))
            return f(*args, **kwargs)
        return wrapped
    return decorator


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = verify_user(username, password)
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["employee_id"] = user["employee_id"]
            flash("Logged in successfully.", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password.", "error")
            return redirect(url_for("auth.login"))

    return "LOGIN PAGE PLACEHOLDER"  # will be replaced once we build the frontend


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("auth.login"))