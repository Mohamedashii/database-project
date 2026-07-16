from flask import Blueprint, request, jsonify
from database import get_connection
from modules.auth import login_required

contacts_bp = Blueprint("contacts", __name__)


# ---------- Core functions ----------

def get_all_contacts(department=None):
    """
    Return a simplified contact list (name, email, phone, department)
    for all active students, optionally filtered by department.
    """
    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT id, full_name, email, phone, department
        FROM employees
        WHERE status = 'active'
    """
    params = []

    if department:
        query += " AND department = ?"
        params.append(department)

    query += " ORDER BY full_name ASC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def search_contacts(keyword):
    """
    Search contacts by name, email, or phone (partial match).
    """
    conn = get_connection()
    cursor = conn.cursor()
    like_pattern = f"%{keyword}%"
    cursor.execute(
        """
        SELECT id, full_name, email, phone, department
        FROM employees
        WHERE status = 'active'
          AND (full_name LIKE ? OR email LIKE ? OR phone LIKE ?)
        ORDER BY full_name ASC
        """,
        (like_pattern, like_pattern, like_pattern),
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_contact_by_id(student_id):
    """Return contact info for a single student."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, full_name, email, phone, department
        FROM employees
        WHERE id = ? AND status = 'active'
        """,
        (student_id,),
    )
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_contacts_by_department():
    """
    Return contacts grouped by department, e.g.:
    { "Science": [...], "Commerce": [...] }
    """
    contacts = get_all_contacts()
    grouped = {}
    for c in contacts:
        dept = c["department"] or "Unassigned"
        grouped.setdefault(dept, []).append(c)
    return grouped


# ---------- Routes ----------

@contacts_bp.route("/contacts", methods=["GET"])
@login_required()
def route_list_contacts():
    department = request.args.get("department")
    return jsonify(get_all_contacts(department))


@contacts_bp.route("/contacts/search", methods=["GET"])
@login_required()
def route_search_contacts():
    keyword = request.args.get("q", "").strip()
    if not keyword:
        return jsonify({"error": "query param 'q' is required"}), 400
    return jsonify(search_contacts(keyword))


@contacts_bp.route("/contacts/<int:student_id>", methods=["GET"])
@login_required()
def route_get_contact(student_id):
    contact = get_contact_by_id(student_id)
    if not contact:
        return jsonify({"error": "Contact not found"}), 404
    return jsonify(contact)


@contacts_bp.route("/contacts/grouped", methods=["GET"])
@login_required()
def route_grouped_contacts():
    return jsonify(get_contacts_by_department())