import csv
import io
from flask import Blueprint, request, jsonify, Response
from database import get_connection
from modules.auth import login_required

reports_bp = Blueprint("reports", __name__)


# ---------- Core functions ----------

def generate_attendance_report(start_date=None, end_date=None, student_id=None):
    """
    Return attendance records joined with student names, optionally
    filtered by date range and/or a specific student.
    """
    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT a.id, a.date, a.check_in, a.check_out, a.status,
               e.id AS student_id, e.full_name, e.department
        FROM attendance a
        JOIN employees e ON a.employee_id = e.id
        WHERE 1 = 1
    """
    params = []

    if start_date:
        query += " AND a.date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND a.date <= ?"
        params.append(end_date)
    if student_id:
        query += " AND a.employee_id = ?"
        params.append(student_id)

    query += " ORDER BY a.date DESC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def generate_fees_report(month=None):
    """
    Return fee records joined with student names, optionally filtered by month.
    """
    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT p.id, p.month, p.base_salary AS base_fee, p.deductions AS discounts,
               p.bonuses AS fines, p.net_salary AS net_amount, p.generated_on,
               e.id AS student_id, e.full_name, e.department
        FROM payroll p
        JOIN employees e ON p.employee_id = e.id
        WHERE 1 = 1
    """
    params = []

    if month:
        query += " AND p.month = ?"
        params.append(month)

    query += " ORDER BY p.month DESC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def generate_leaves_report(status=None):
    """
    Return leave requests joined with student names, optionally filtered by status.
    """
    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT l.id, l.start_date, l.end_date, l.reason, l.status, l.requested_on,
               e.id AS student_id, e.full_name, e.department
        FROM leaves l
        JOIN employees e ON l.employee_id = e.id
        WHERE 1 = 1
    """
    params = []

    if status:
        query += " AND l.status = ?"
        params.append(status)

    query += " ORDER BY l.requested_on DESC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def rows_to_csv(rows):
    """
    Convert a list of dicts into an in-memory CSV string.
    Returns empty string if rows is empty.
    """
    if not rows:
        return ""

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


# ---------- Routes ----------

@reports_bp.route("/reports/attendance", methods=["GET"])
@login_required(role="admin")
def route_attendance_report():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    student_id = request.args.get("student_id")

    rows = generate_attendance_report(start_date, end_date, student_id)

    if request.args.get("format") == "csv":
        csv_data = rows_to_csv(rows)
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=attendance_report.csv"},
        )
    return jsonify(rows)


@reports_bp.route("/reports/fees", methods=["GET"])
@login_required(role="admin")
def route_fees_report():
    month = request.args.get("month")
    rows = generate_fees_report(month)

    if request.args.get("format") == "csv":
        csv_data = rows_to_csv(rows)
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=fees_report.csv"},
        )
    return jsonify(rows)


@reports_bp.route("/reports/leaves", methods=["GET"])
@login_required(role="admin")
def route_leaves_report():
    status = request.args.get("status")
    rows = generate_leaves_report(status)

    if request.args.get("format") == "csv":
        csv_data = rows_to_csv(rows)
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=leaves_report.csv"},
        )
    return jsonify(rows)