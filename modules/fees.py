from flask import Blueprint, request, jsonify
from database import get_connection
from modules.auth import login_required
from datetime import datetime

fees_bp = Blueprint("fees", __name__)


# ---------- Core functions ----------

def generate_fee_record(student_id, month, base_fee, discounts=0, fines=0):
    """
    Create a fee record for a student for a given month.
    net_amount = base_fee - discounts + fines
    """
    net_amount = base_fee - discounts + fines
    generated_on = datetime.now().isoformat()

    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Prevent duplicate fee records for the same student + month
        cursor.execute(
            "SELECT id FROM payroll WHERE employee_id = ? AND month = ?",
            (student_id, month),
        )
        if cursor.fetchone():
            return False, "Fee record already exists for this student and month."

        cursor.execute(
            """
            INSERT INTO payroll
                (employee_id, month, base_salary, deductions, bonuses, net_salary, generated_on)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (student_id, month, base_fee, discounts, fines, net_amount, generated_on),
        )
        conn.commit()
        return True, cursor.lastrowid
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def get_fee_records_for_student(student_id):
    """Return all fee records for a single student, most recent first."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM payroll WHERE employee_id = ? ORDER BY month DESC",
        (student_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_fee_record(student_id, month):
    """Return a single fee record for a student for a specific month."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM payroll WHERE employee_id = ? AND month = ?",
        (student_id, month),
    )
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_fee_record(record_id, discounts=None, fines=None):
    """
    Update discounts/fines on an existing fee record and recalculate net_amount.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM payroll WHERE id = ?", (record_id,))
        record = cursor.fetchone()
        if not record:
            return False, "Fee record not found."

        new_discounts = discounts if discounts is not None else record["deductions"]
        new_fines = fines if fines is not None else record["bonuses"]
        new_net = record["base_salary"] - new_discounts + new_fines

        cursor.execute(
            """
            UPDATE payroll
            SET deductions = ?, bonuses = ?, net_salary = ?
            WHERE id = ?
            """,
            (new_discounts, new_fines, new_net, record_id),
        )
        conn.commit()
        return True, "Fee record updated."
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def get_all_fees_for_month(month):
    """Return fee records for every student for a given month (admin view)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM payroll WHERE month = ?", (month,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ---------- Routes ----------

@fees_bp.route("/fees/generate", methods=["POST"])
@login_required(role="admin")
def route_generate_fee():
    data = request.get_json() or {}
    student_id = data.get("student_id")
    month = data.get("month")
    base_fee = data.get("base_fee")

    if not all([student_id, month, base_fee is not None]):
        return jsonify({"error": "student_id, month, and base_fee are required"}), 400

    success, result = generate_fee_record(
        student_id=student_id,
        month=month,
        base_fee=base_fee,
        discounts=data.get("discounts", 0),
        fines=data.get("fines", 0),
    )
    if not success:
        return jsonify({"error": result}), 400
    return jsonify({"message": "Fee record created", "id": result}), 201


@fees_bp.route("/fees/student/<int:student_id>", methods=["GET"])
@login_required()
def route_student_fees(student_id):
    records = get_fee_records_for_student(student_id)
    return jsonify(records)


@fees_bp.route("/fees/student/<int:student_id>/<string:month>", methods=["GET"])
@login_required()
def route_student_fee_for_month(student_id, month):
    record = get_fee_record(student_id, month)
    if not record:
        return jsonify({"error": "No fee record found"}), 404
    return jsonify(record)


@fees_bp.route("/fees/<int:record_id>", methods=["PUT"])
@login_required(role="admin")
def route_update_fee(record_id):
    data = request.get_json() or {}
    success, message = update_fee_record(
        record_id,
        discounts=data.get("discounts"),
        fines=data.get("fines"),
    )
    return jsonify({"message": message}), (200 if success else 400)


@fees_bp.route("/fees/month/<string:month>", methods=["GET"])
@login_required(role="admin")
def route_month_fees(month):
    records = get_all_fees_for_month(month)
    return jsonify(records)