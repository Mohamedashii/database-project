import sqlite3
from config import Config


def get_connection():
    """
    Create and return a new SQLite database connection.
    Each function/request should open its own connection and close it when done.
    """
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # lets us access columns by name, e.g. row["username"]
    conn.execute("PRAGMA foreign_keys = ON")  # enforce foreign key constraints
    return conn


def init_db():
    """
    Create all required tables if they don't already exist.
    Safe to call every time the app starts.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Users table (login credentials + role)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'employee',  -- 'admin' or 'employee'
            employee_id INTEGER,
            FOREIGN KEY (employee_id) REFERENCES employees (id)
        )
    """)

    # Employees table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            department TEXT,
            position TEXT,
            salary REAL DEFAULT 0,
            date_joined TEXT,
            status TEXT DEFAULT 'active'  -- 'active' or 'inactive'
        )
    """)

    # Attendance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            check_in TEXT,
            check_out TEXT,
            status TEXT DEFAULT 'present',  -- 'present', 'absent', 'late'
            FOREIGN KEY (employee_id) REFERENCES employees (id)
        )
    """)

    # Leave requests table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leaves (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            reason TEXT,
            status TEXT DEFAULT 'pending',  -- 'pending', 'approved', 'rejected'
            requested_on TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees (id)
        )
    """)

    # Payroll table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payroll (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            month TEXT NOT NULL,          -- e.g. '2026-07'
            base_salary REAL NOT NULL,
            deductions REAL DEFAULT 0,
            bonuses REAL DEFAULT 0,
            net_salary REAL NOT NULL,
            generated_on TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees (id)
        )
    """)

    conn.commit()
    conn.close()
    print("Database initialized successfully.")


if __name__ == "__main__":
    # Allows running: python database.py
    init_db()