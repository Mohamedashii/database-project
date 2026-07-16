from flask import Blueprint, request, jsonify
from database import get_connection
from modules.auth import login_required
from datetime import date, datetime

attendance_bp = Blueprint("attendance", __name__)


# ---------- Core functions ----------

def check_in(student_id):
    """
    Mark a student as checked in for today.
    Prevents duplicate check-ins on the same date.
    """
    today = date.today().isoformat()
    now = datetime.now().strftime("%H:%M:%S")

    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Prevent duplicate check-in for the same day
        cursor.execute(
            "SELECT id FROM attendance WHERE employee_id = ? AND date = ?",
            (student_id, today),
        )
        if cursor.fetchone():
            return False, "Student already checked in today."

        cursor.execute(
            """
            INSERT INTO attendance (employee_id, date, check_in, status)
            VALUES (?, ?, ?, 'present')
            """,
            (student_id, today, now),
        )
        conn.commit()
        return True, f"Checked in at {now}."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def check_out(student_id):
    """
    Mark a student as checked out for today.
    Requires a check-in record to already exist for today.
    """
    today = date.today().isoformat()
    now = datetime.now().strftime("%H:%M:%S")

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, check_out FROM attendance WHERE employee_id = ? AND date = ?",
            (student_id, today),
        )
        record = cursor.fetchone()

        if not record:
            return False, "No check-in record found for today."
        if record["check_out"]:
            return False, "Student already checked out today."

        cursor.execute(
            "UPDATE attendance SET check_out = ? WHERE id = ?",
            (now, record["id"]),
        )
        conn.commit()
        return True, f"Checked out at {now}."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def mark_absent(student_id, on_date=None):
    """
    Manually mark a student absent for a given date (defaults to today).
    Used by admins/teachers, or by an automated end-of-day job.
    """
    target_date = on_date or date.today().isoformat()

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id FROM attendance WHERE employee_id = ? AND date = ?",
            (student_id, target_date),
        )
        if cursor.fetchone():
            return False, "Attendance record already exists for this date."

        cursor.execute(
            """
            INSERT INTO attendance (employee_id, date, status)
            VALUES (?, ?, 'absent')
            """,
            (student_id, target_date),
        )
        conn.commit()
        return True, "Marked absent."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def get_attendance_for_student(student_id, start_date=None, end_date=None):
    """Return attendance history for one student, optionally within a date range."""
    conn = get_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM attendance WHERE employee_id = ?"
    params = [student_id]

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)

    query += " ORDER BY date DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_attendance_for_date(target_date):
    """Return attendance records for all students on a given date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM attendance WHERE date = ?", (target_date,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ---------- Routes ----------

@attendance_bp.route("/attendance/check-in", methods=["POST"])
@login_required()
def route_check_in():
    data = request.get_json() or {}
    student_id = data.get("student_id")
    if not student_id:
        return jsonify({"error": "student_id is required"}), 400

    success, message = check_in(student_id)
    return jsonify({"message": message}), (200 if success else 400)


@attendance_bp.route("/attendance/check-out", methods=["POST"])
@login_required()
def route_check_out():
    data = request.get_json() or {}
    student_id = data.get("student_id")
    if not student_id:
        return jsonify({"error": "student_id is required"}), 400

    success, message = check_out(student_id)
    return jsonify({"message": message}), (200 if success else 400)


@attendance_bp.route("/attendance/mark-absent", methods=["POST"])
@login_required(role="admin")
def route_mark_absent():
    data = request.get_json() or {}
    student_id = data.get("student_id")
    target_date = data.get("date")
    if not student_id:
        return jsonify({"error": "student_id is required"}), 400

    success, message = mark_absent(student_id, target_date)
    return jsonify({"message": message}), (200 if success else 400)


@attendance_bp.route("/attendance/student/<int:student_id>", methods=["GET"])
@login_required()
def route_student_attendance(student_id):
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    records = get_attendance_for_student(student_id, start_date, end_date)
    return jsonify(records)


@attendance_bp.route("/attendance/date/<string:target_date>", methods=["GET"])
@login_required(role="admin")
def route_date_attendance(target_date):
    records = get_attendance_for_date(target_date)
    return jsonify(records)