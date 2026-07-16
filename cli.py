import argparse
import sys
from database import init_db
from modules.auth import create_user
from modules.automation import run_daily_tasks, backup_database
from modules.atm import init_wallet_table, deposit, withdraw, get_or_create_wallet, get_transaction_history

from modules.students import (
    create_student, get_all_students, get_student_by_id,
    update_student, delete_student,
)
from modules.attendance import (
    check_in, check_out, mark_absent, get_attendance_for_student,
)
from modules.fees import (
    generate_fee_record, get_fee_records_for_student,
)
from modules.leaves import (
    request_leave, get_leave_requests_for_student,
    get_pending_leave_requests, update_leave_status,
)
from modules.contacts import get_all_contacts, search_contacts


# ============================================================
# Argparse command functions (for scripted / one-off usage)
# ============================================================

def cmd_init_db(args):
    init_db()
    init_wallet_table()
    print("Database and wallet tables initialized.")


def cmd_create_admin(args):
    success, message = create_user(args.username, args.password, role="admin")
    print(message)
    if not success:
        sys.exit(1)


def cmd_create_user(args):
    success, message = create_user(
        args.username, args.password, role="employee", employee_id=args.student_id
    )
    print(message)
    if not success:
        sys.exit(1)


def cmd_backup(args):
    print(f"Backup created at: {backup_database()}")


def cmd_run_daily(args):
    results = run_daily_tasks()
    print("Daily tasks completed:")
    for key, value in results.items():
        print(f"  {key}: {value}")


def build_parser():
    parser = argparse.ArgumentParser(prog="cli.py", description="SmartEMS command-line administration tool")
    subparsers = parser.add_subparsers(dest="command")  # not required anymore -> allows menu mode

    p_init = subparsers.add_parser("init-db", help="Create all database tables")
    p_init.set_defaults(func=cmd_init_db)

    p_admin = subparsers.add_parser("create-admin", help="Create an admin user")
    p_admin.add_argument("--username", required=True)
    p_admin.add_argument("--password", required=True)
    p_admin.set_defaults(func=cmd_create_admin)

    p_user = subparsers.add_parser("create-user", help="Create a student-linked login")
    p_user.add_argument("--username", required=True)
    p_user.add_argument("--password", required=True)
    p_user.add_argument("--student-id", type=int, dest="student_id", required=True)
    p_user.set_defaults(func=cmd_create_user)

    p_backup = subparsers.add_parser("backup", help="Create a database backup")
    p_backup.set_defaults(func=cmd_backup)

    p_daily = subparsers.add_parser("run-daily", help="Run end-of-day automation tasks")
    p_daily.set_defaults(func=cmd_run_daily)

    return parser


# ============================================================
# Interactive menu mode
# ============================================================

def pause():
    input("\nPress Enter to continue...")


def menu_add_student():
    print("\n-- Add Student --")
    name = input("Full name: ").strip()
    email = input("Email: ").strip()
    phone = input("Phone (optional): ").strip() or None
    department = input("Department (optional): ").strip() or None
    position = input("Position/Grade (optional): ").strip() or None
    salary = input("Fee base amount (optional, default 0): ").strip()
    salary = float(salary) if salary else 0

    success, result = create_student(name, email, phone, department, position, salary)
    print(f"Created student with ID {result}." if success else f"Error: {result}")
    pause()


def menu_list_students():
    print("\n-- All Students --")
    students = get_all_students()
    if not students:
        print("No students found.")
    for s in students:
        print(f"[{s['id']}] {s['full_name']} | {s['email']} | {s['department']} | status={s['status']}")
    pause()


def menu_update_student():
    print("\n-- Update Student --")
    sid = input("Student ID: ").strip()
    if not sid.isdigit():
        print("Invalid ID.")
        return pause()
    student = get_student_by_id(int(sid))
    if not student:
        print("Student not found.")
        return pause()

    print("Leave a field blank to keep it unchanged.")
    fields = {}
    for key in ["full_name", "email", "phone", "department", "position"]:
        val = input(f"{key} [{student[key]}]: ").strip()
        if val:
            fields[key] = val
    salary = input(f"salary [{student['salary']}]: ").strip()
    if salary:
        fields["salary"] = float(salary)

    success, message = update_student(int(sid), **fields)
    print(message)
    pause()


def menu_delete_student():
    print("\n-- Deactivate Student --")
    sid = input("Student ID: ").strip()
    if sid.isdigit():
        success, message = delete_student(int(sid))
        print(message)
    else:
        print("Invalid ID.")
    pause()


def menu_check_in():
    sid = input("\nStudent ID to check in: ").strip()
    if sid.isdigit():
        success, message = check_in(int(sid))
        print(message)
    pause()


def menu_check_out():
    sid = input("\nStudent ID to check out: ").strip()
    if sid.isdigit():
        success, message = check_out(int(sid))
        print(message)
    pause()


def menu_mark_absent():
    sid = input("\nStudent ID to mark absent: ").strip()
    target_date = input("Date (YYYY-MM-DD, blank for today): ").strip() or None
    if sid.isdigit():
        success, message = mark_absent(int(sid), target_date)
        print(message)
    pause()


def menu_view_attendance():
    sid = input("\nStudent ID: ").strip()
    if sid.isdigit():
        records = get_attendance_for_student(int(sid))
        if not records:
            print("No attendance records.")
        for r in records:
            print(f"{r['date']} | in={r['check_in']} out={r['check_out']} status={r['status']}")
    pause()


def menu_generate_fee():
    print("\n-- Generate Fee Record --")
    sid = input("Student ID: ").strip()
    month = input("Month (e.g. 2026-07): ").strip()
    base_fee = input("Base fee amount: ").strip()
    discounts = input("Discounts (default 0): ").strip() or 0
    fines = input("Fines (default 0): ").strip() or 0

    if sid.isdigit() and month and base_fee:
        success, result = generate_fee_record(
            int(sid), month, float(base_fee), float(discounts), float(fines)
        )
        print(f"Fee record created (id={result})." if success else f"Error: {result}")
    else:
        print("Missing required fields.")
    pause()


def menu_view_fees():
    sid = input("\nStudent ID: ").strip()
    if sid.isdigit():
        records = get_fee_records_for_student(int(sid))
        if not records:
            print("No fee records.")
        for r in records:
            print(f"{r['month']} | base={r['base_salary']} net={r['net_salary']}")
    pause()


def menu_request_leave():
    print("\n-- Request Leave --")
    sid = input("Student ID: ").strip()
    start = input("Start date (YYYY-MM-DD): ").strip()
    end = input("End date (YYYY-MM-DD): ").strip()
    reason = input("Reason (optional): ").strip() or None

    if sid.isdigit() and start and end:
        success, result = request_leave(int(sid), start, end, reason)
        print(f"Leave request submitted (id={result})." if success else f"Error: {result}")
    else:
        print("Missing required fields.")
    pause()


def menu_pending_leaves():
    print("\n-- Pending Leave Requests --")
    records = get_pending_leave_requests()
    if not records:
        print("No pending requests.")
    for r in records:
        print(f"[{r['id']}] student={r['employee_id']} {r['start_date']} to {r['end_date']} reason={r['reason']}")
    pause()


def menu_decide_leave():
    lid = input("\nLeave request ID: ").strip()
    decision = input("Decision (approved/rejected): ").strip()
    if lid.isdigit() and decision in ("approved", "rejected"):
        success, message = update_leave_status(int(lid), decision)
        print(message)
    else:
        print("Invalid input.")
    pause()


def menu_contacts():
    print("\n-- Contacts --")
    keyword = input("Search keyword (blank for all): ").strip()
    results = search_contacts(keyword) if keyword else get_all_contacts()
    if not results:
        print("No contacts found.")
    for c in results:
        print(f"[{c['id']}] {c['full_name']} | {c['email']} | {c['phone']} | {c['department']}")
    pause()


def menu_wallet():
    print("\n-- Wallet --")
    sid = input("Student ID: ").strip()
    if not sid.isdigit():
        print("Invalid ID.")
        return pause()
    sid = int(sid)
    print("1. View balance  2. Deposit  3. Withdraw  4. Transaction history")
    choice = input("Choice: ").strip()

    if choice == "1":
        print(get_or_create_wallet(sid))
    elif choice == "2":
        amount = float(input("Amount to deposit: ").strip())
        success, result = deposit(sid, amount)
        print(result)
    elif choice == "3":
        amount = float(input("Amount to withdraw: ").strip())
        success, result = withdraw(sid, amount)
        print(result)
    elif choice == "4":
        for t in get_transaction_history(sid):
            print(f"{t['timestamp']} | {t['type']} | {t['amount']} | balance_after={t['balance_after']}")
    pause()


def menu_admin_setup():
    print("\n-- Setup --")
    print("1. Init DB  2. Create admin  3. Create student login  4. Backup now  5. Run daily tasks")
    choice = input("Choice: ").strip()

    if choice == "1":
        init_db()
        init_wallet_table()
        print("Initialized.")
    elif choice == "2":
        u = input("Username: ").strip()
        p = input("Password: ").strip()
        success, message = create_user(u, p, role="admin")
        print(message)
    elif choice == "3":
        u = input("Username: ").strip()
        p = input("Password: ").strip()
        sid = input("Student ID: ").strip()
        success, message = create_user(u, p, role="employee", employee_id=int(sid))
        print(message)
    elif choice == "4":
        print(f"Backup created at: {backup_database()}")
    elif choice == "5":
        results = run_daily_tasks()
        for key, value in results.items():
            print(f"  {key}: {value}")
    pause()


MENU_OPTIONS = {
    "1": ("Add student", menu_add_student),
    "2": ("List students", menu_list_students),
    "3": ("Update student", menu_update_student),
    "4": ("Deactivate student", menu_delete_student),
    "5": ("Check in", menu_check_in),
    "6": ("Check out", menu_check_out),
    "7": ("Mark absent", menu_mark_absent),
    "8": ("View attendance", menu_view_attendance),
    "9": ("Generate fee record", menu_generate_fee),
    "10": ("View fee records", menu_view_fees),
    "11": ("Request leave", menu_request_leave),
    "12": ("View pending leaves", menu_pending_leaves),
    "13": ("Approve/reject leave", menu_decide_leave),
    "14": ("Contacts directory", menu_contacts),
    "15": ("Wallet (ATM)", menu_wallet),
    "16": ("Setup / admin tools", menu_admin_setup),
    "0": ("Exit", None),
}


def run_menu():
    while True:
        print("\n===== SmartEMS CLI =====")
        for key, (label, _) in MENU_OPTIONS.items():
            print(f"{key}. {label}")
        choice = input("Select an option: ").strip()

        if choice == "0":
            print("Goodbye.")
            break
        elif choice in MENU_OPTIONS:
            MENU_OPTIONS[choice][1]()
        else:
            print("Invalid choice, try again.")


# ============================================================
# Entry point
# ============================================================

def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.command is None:
        # No subcommand given -> launch interactive menu
        run_menu()
    else:
        args.func(args)


if __name__ == "__main__":
    main()