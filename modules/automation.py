import shutil
import os
from datetime import date, datetime
from database import get_connection
from config import Config
from modules.students import get_all_students
from modules.attendance import mark_absent


def auto_mark_absentees(target_date=None):
    """
    For a given date (defaults to today), find every active student who has
    NO attendance record at all and mark them absent.
    Intended to run once at end-of-day via a scheduler (see run_daily_tasks()).
    """
    target_date = target_date or date.today().isoformat()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT employee_id FROM attendance WHERE date = ?",
        (target_date,),
    )
    already_recorded = {row["employee_id"] for row in cursor.fetchall()}
    conn.close()

    students = get_all_students(status="active")
    marked = []

    for student in students:
        if student["id"] not in already_recorded:
            success, _ = mark_absent(student["id"], target_date)
            if success:
                marked.append(student["id"])

    return {
        "date": target_date,
        "students_marked_absent": marked,
        "count": len(marked),
    }


def backup_database(backup_dir=None):
    """
    Copy the SQLite database file to a timestamped backup file.
    Returns the path to the backup file created.
    """
    backup_dir = backup_dir or os.path.join(os.path.dirname(Config.DATABASE_PATH), "backups")
    os.makedirs(backup_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"ems_backup_{timestamp}.db"
    backup_path = os.path.join(backup_dir, backup_filename)

    shutil.copy2(Config.DATABASE_PATH, backup_path)
    return backup_path


def cleanup_old_backups(backup_dir=None, keep_last=7):
    """
    Delete old backups, keeping only the most recent `keep_last` files.
    Useful to prevent the backups folder from growing forever.
    """
    backup_dir = backup_dir or os.path.join(os.path.dirname(Config.DATABASE_PATH), "backups")
    if not os.path.exists(backup_dir):
        return []

    backups = sorted(
        [f for f in os.listdir(backup_dir) if f.startswith("ems_backup_")],
        reverse=True,  # newest first
    )

    to_delete = backups[keep_last:]
    deleted = []
    for filename in to_delete:
        os.remove(os.path.join(backup_dir, filename))
        deleted.append(filename)

    return deleted


def export_attendance_csv():
    """
    Export today's attendance to the CSV path defined in config.py.
    Overwrites the file each time it's called.
    """
    import csv

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT a.date, a.check_in, a.check_out, a.status, e.full_name, e.department
        FROM attendance a
        JOIN employees e ON a.employee_id = e.id
        WHERE a.date = ?
        """,
        (date.today().isoformat(),),
    )
    rows = cursor.fetchall()
    conn.close()

    with open(Config.ATTENDANCE_CSV_PATH, "w", newline="") as f:
        if rows:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows([dict(row) for row in rows])

    return Config.ATTENDANCE_CSV_PATH


def run_daily_tasks():
    """
    Single entry point to run all end-of-day tasks together.
    Meant to be called from a scheduler (cron, Windows Task Scheduler,
    or a simple `while True` loop with APScheduler — see note below).
    """
    results = {}
    results["absentees"] = auto_mark_absentees()
    results["backup_path"] = backup_database()
    results["deleted_backups"] = cleanup_old_backups()
    results["csv_export_path"] = export_attendance_csv()
    return results


if __name__ == "__main__":
    # Allows running: python -m modules.automation
    output = run_daily_tasks()
    print("Daily automation tasks completed:")
    for key, value in output.items():
        print(f"  {key}: {value}")