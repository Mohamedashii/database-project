from flask import Blueprint, request, jsonify
from database import get_connection
from modules.auth import login_required, current_user
from datetime import datetime

leaves_bp = Blueprint("leaves", __name__)


# ---------- Core functions ----------

def request_leave(student_id, start_date, end_date, reason=None):
    """
    Submit a new leave request for a student.
    Status starts as 'pending' until an admin approves/rejects it.
    """
    requested_on = datetime.now().isoformat()

    if start_date > end_date:
        return False, "start_date cannot be after end_date."

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO leaves
                (employee_id, start_date, end_date, reason, status, requested_on)
            VALUES (?, ?, ?, ?, 'pending', ?)
            """,
            (student_id, start_date, end_date, reason, requested_on),
        )
        conn.commit()
        return True, cursor.lastrowid
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def get_leave_requests_for_student(student_id):
    """Return all leave requests submitted by a student, most recent first."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM leaves WHERE employee_id = ? ORDER BY requested_on DESC",
        (student_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_pending_leave_requests():
    """Return all pending leave requests (admin review queue)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM leaves WHERE status = 'pending' ORDER BY requested_on ASC"
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def update_leave_status(leave_id, new_status):
    """
    Approve or reject a leave request.
    new_status must be 'approved' or 'rejected'.
    """
    if new_status not in ("approved", "rejected"):
        return False, "new_status must be 'approved' or 'rejected'."

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, status FROM leaves WHERE id = ?", (leave_id,))
        record = cursor.fetchone()
        if not record:
            return False, "Leave request not found."
        if record["status"] != "pending":
            return False, f"Leave request already {record['status']}."

        cursor.execute(
            "UPDATE leaves SET status = ? WHERE id = ?",
            (new_status, leave_id),
        )
        conn.commit()
        return True, f"Leave request {new_status}."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def get_leave_by_id(leave_id):
    """Return a single leave request by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM leaves WHERE id = ?", (leave_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


# ---------- Routes ----------

@leaves_bp.route("/leaves", methods=["POST"])
@login_required()
def route_request_leave():
    data = request.get_json() or {}
    student_id = data.get("student_id")
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    reason = data.get("reason")

    if not all([student_id, start_date, end_date]):
        return jsonify({"error": "student_id, start_date, and end_date are required"}), 400

    success, result = request_leave(student_id, start_date, end_date, reason)
    if not success:
        return jsonify({"error": result}), 400
    return jsonify({"message": "Leave request submitted", "id": result}), 201


@leaves_bp.route("/leaves/student/<int:student_id>", methods=["GET"])
@login_required()
def route_student_leaves(student_id):
    records = get_leave_requests_for_student(student_id)
    return jsonify(records)


@leaves_bp.route("/leaves/pending", methods=["GET"])
@login_required(role="admin")
def route_pending_leaves():
    records = get_pending_leave_requests()
    return jsonify(records)


@leaves_bp.route("/leaves/<int:leave_id>", methods=["GET"])
@login_required()
def route_get_leave(leave_id):
    record = get_leave_by_id(leave_id)
    if not record:
        return jsonify({"error": "Leave request not found"}), 404
    return jsonify(record)


@leaves_bp.route("/leaves/<int:leave_id>/status", methods=["PUT"])
@login_required(role="admin")
def route_update_leave_status(leave_id):
    data = request.get_json() or {}
    new_status = data.get("status")
    if not new_status:
        return jsonify({"error": "status is required ('approved' or 'rejected')"}), 400

    success, message = update_leave_status(leave_id, new_status)
    return jsonify({"message": message}), (200 if success else 400)