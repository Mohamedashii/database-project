from flask import Blueprint, request, jsonify
from database import get_connection
from modules.auth import login_required
from datetime import date

students_bp = Blueprint("students", __name__)


# ---------- Core CRUD functions ----------

def create_student(full_name, email, phone=None, department=None,
                    position=None, salary=0, date_joined=None):
    """Insert a new student record."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO employees
                (full_name, email, phone, department, position, salary, date_joined, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'active')
            """,
            (
                full_name,
                email,
                phone,
                department,
                position,
                salary,
                date_joined or date.today().isoformat(),
            ),
        )
        conn.commit()
        return True, cursor.lastrowid
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def get_all_students(status=None):
    """Return all students, optionally filtered by status ('active'/'inactive')."""
    conn = get_connection()
    cursor = conn.cursor()
    if status:
        cursor.execute("SELECT * FROM employees WHERE status = ?", (status,))
    else:
        cursor.execute("SELECT * FROM employees")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_student_by_id(student_id):
    """Return a single student by ID, or None if not found."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM employees WHERE id = ?", (student_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_student(student_id, **fields):
    """
    Update one or more fields for a student.
    Usage: update_student(3, department="Science", salary=0)
    """
    if not fields:
        return False, "No fields provided to update."

    allowed = {"full_name", "email", "phone", "department", "position", "salary", "status"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return False, "No valid fields provided."

    set_clause = ", ".join(f"{key} = ?" for key in updates)
    values = list(updates.values()) + [student_id]

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(f"UPDATE employees SET {set_clause} WHERE id = ?", values)
        conn.commit()
        if cursor.rowcount == 0:
            return False, "Student not found."
        return True, "Student updated successfully."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def delete_student(student_id):
    """
    Soft-delete: mark student as 'inactive' instead of removing the row,
    so attendance/fees/leave history stays intact.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE employees SET status = 'inactive' WHERE id = ?", (student_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return False, "Student not found."
        return True, "Student marked as inactive."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


# ---------- Routes (JSON API, since there's no templates/ folder) ----------

@students_bp.route("/students", methods=["GET"])
@login_required()
def list_students():
    status = request.args.get("status")
    return jsonify(get_all_students(status))


@students_bp.route("/students/<int:student_id>", methods=["GET"])
@login_required()
def get_student(student_id):
    student = get_student_by_id(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    return jsonify(student)


@students_bp.route("/students", methods=["POST"])
@login_required(role="admin")
def add_student():
    data = request.get_json() or {}
    required = ["full_name", "email"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    success, result = create_student(
        full_name=data["full_name"],
        email=data["email"],
        phone=data.get("phone"),
        department=data.get("department"),
        position=data.get("position"),
        salary=data.get("salary", 0),
        date_joined=data.get("date_joined"),
    )
    if not success:
        return jsonify({"error": result}), 400
    return jsonify({"message": "Student created", "id": result}), 201


@students_bp.route("/students/<int:student_id>", methods=["PUT"])
@login_required(role="admin")
def edit_student(student_id):
    data = request.get_json() or {}
    success, message = update_student(student_id, **data)
    status_code = 200 if success else 400
    return jsonify({"message": message}), status_code


@students_bp.route("/students/<int:student_id>", methods=["DELETE"])
@login_required(role="admin")
def remove_student(student_id):
    success, message = delete_student(student_id)
    status_code = 200 if success else 404
    return jsonify({"message": message}), status_code