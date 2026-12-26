"""Database layer and business rules for elective selection."""

import hashlib
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

DB_PATH = Path(__file__).with_name("electives.db")
MAX_CHOICES = 3


@contextmanager
def connect(write=False):
    con = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        con.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield con
        con.execute("COMMIT")
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def _timestamp():
    return datetime.now().isoformat(timespec="seconds")


def _hash_code(code):
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _ensure_column(con, table, column, definition):
    columns = {row["name"] for row in con.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        con.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db():
    with connect(write=True) as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS electives(
            elective_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT NOT NULL UNIQUE,
            course_name TEXT NOT NULL,
            faculty_name TEXT NOT NULL,
            seat_limit INTEGER NOT NULL CHECK(seat_limit > 0),
            created_at TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT '')"""
        )
        con.execute(
            """CREATE TABLE IF NOT EXISTS selections(
            selection_id INTEGER PRIMARY KEY AUTOINCREMENT,
            elective_id INTEGER NOT NULL REFERENCES electives(elective_id),
            student_name TEXT NOT NULL,
            usn TEXT NOT NULL,
            preference_order INTEGER NOT NULL,
            selected_date TEXT NOT NULL,
            verification_code_hash TEXT,
            created_at TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT '',
            UNIQUE(usn, elective_id),
            UNIQUE(usn, preference_order))"""
        )
        con.execute(
            "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)"
        )
        con.execute(
            """CREATE TABLE IF NOT EXISTS audit_log(
            audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            usn TEXT,
            elective_id INTEGER,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL)"""
        )
        _ensure_column(con, "electives", "created_at", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(con, "electives", "updated_at", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(con, "selections", "verification_code_hash", "TEXT")
        _ensure_column(con, "selections", "created_at", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(con, "selections", "updated_at", "TEXT NOT NULL DEFAULT ''")
        now = _timestamp()
        con.execute(
            "UPDATE electives SET created_at=? WHERE created_at=''", (now,)
        )
        con.execute(
            "UPDATE electives SET updated_at=? WHERE updated_at=''", (now,)
        )
        con.execute(
            "UPDATE selections SET created_at=? WHERE created_at=''", (now,)
        )
        con.execute(
            "UPDATE selections SET updated_at=? WHERE updated_at=''", (now,)
        )
        con.execute(
            "CREATE INDEX IF NOT EXISTS idx_selections_usn ON selections(usn)"
        )
        con.execute(
            "CREATE INDEX IF NOT EXISTS idx_selections_elective "
            "ON selections(elective_id)"
        )
        con.execute(
            "CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at)"
        )


def _audit(con, action, details, usn=None, elective_id=None):
    con.execute(
        "INSERT INTO audit_log(action, usn, elective_id, details, created_at) "
        "VALUES(?,?,?,?,?)",
        (action, usn, elective_id, details, _timestamp()),
    )


def get_deadline():
    with connect() as con:
        row = con.execute(
            "SELECT value FROM settings WHERE key='deadline'"
        ).fetchone()
    return date.fromisoformat(row["value"]) if row else None


def set_deadline(day):
    with connect(write=True) as con:
        con.execute(
            "INSERT OR REPLACE INTO settings VALUES('deadline', ?)",
            (day.isoformat(),),
        )


def _check_deadline():
    deadline = get_deadline()
    if deadline and date.today() > deadline:
        raise ValueError(f"The deadline ({deadline}) has passed.")


def add_elective(code, name, faculty, seats):
    code, name, faculty = code.strip().upper(), name.strip(), faculty.strip()
    if not (code and name and faculty) or seats < 1:
        raise ValueError("Fill in every field and give at least 1 seat.")
    try:
        now = _timestamp()
        with connect(write=True) as con:
            con.execute(
                "INSERT INTO electives(course_code, course_name, faculty_name, "
                "seat_limit, created_at, updated_at) VALUES(?,?,?,?,?,?)",
                (code, name, faculty, int(seats), now, now),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Course code {code} already exists.") from exc


def update_elective(elective_id, code, name, faculty, seats):
    code, name, faculty = code.strip().upper(), name.strip(), faculty.strip()
    if not (code and name and faculty) or seats < 1:
        raise ValueError("Fill in every field and give at least 1 seat.")
    try:
        with connect(write=True) as con:
            row = con.execute(
                "SELECT * FROM electives WHERE elective_id=?", (elective_id,)
            ).fetchone()
            if row is None:
                raise ValueError("Elective not found.")
            enrolled = con.execute(
                "SELECT COUNT(*) AS count FROM selections WHERE elective_id=?",
                (elective_id,),
            ).fetchone()["count"]
            if int(seats) < enrolled:
                raise ValueError(
                    f"Seat limit cannot be below the {enrolled} current selections."
                )
            con.execute(
                "UPDATE electives SET course_code=?, course_name=?, faculty_name=?, "
                "seat_limit=?, updated_at=? WHERE elective_id=?",
                (code, name, faculty, int(seats), _timestamp(), elective_id),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Course code {code} already exists.") from exc


def delete_elective(elective_id):
    with connect(write=True) as con:
        row = con.execute(
            "SELECT * FROM electives WHERE elective_id=?", (elective_id,)
        ).fetchone()
        if row is None:
            raise ValueError("Elective not found.")
        enrolled = con.execute(
            "SELECT COUNT(*) FROM selections WHERE elective_id=?", (elective_id,)
        ).fetchone()[0]
        if enrolled:
            raise ValueError(
                "Cannot delete a course with selections. Drop them first."
            )
        con.execute("DELETE FROM electives WHERE elective_id=?", (elective_id,))


def enrolment():
    with connect() as con:
        return [
            dict(r)
            for r in con.execute(
                """
                SELECT e.*, COUNT(s.selection_id) AS enrolled,
                       e.seat_limit - COUNT(s.selection_id) AS remaining
                FROM electives e LEFT JOIN selections s USING(elective_id)
                GROUP BY e.elective_id ORDER BY e.course_code
                """
            )
        ]


def dashboard():
    with connect() as con:
        totals = con.execute(
            """SELECT COUNT(*) AS courses,
            COALESCE(SUM(seat_limit),0) AS seats FROM electives"""
        ).fetchone()
        selections = con.execute(
            """SELECT COUNT(*) AS selections,
            COUNT(DISTINCT usn) AS students FROM selections"""
        ).fetchone()
        full = con.execute(
            """SELECT COUNT(*) AS full FROM (
                SELECT e.elective_id
                FROM electives e LEFT JOIN selections s USING(elective_id)
                GROUP BY e.elective_id
                HAVING COUNT(s.selection_id) >= e.seat_limit
            )"""
        ).fetchone()
    return {
        "courses": totals["courses"],
        "seats": totals["seats"],
        "selections": selections["selections"],
        "students": selections["students"],
        "full": full["full"],
    }


def student_choices(usn):
    with connect() as con:
        return [
            dict(r)
            for r in con.execute(
                """
                SELECT s.*, e.course_code, e.course_name, e.faculty_name
                FROM selections s JOIN electives e USING(elective_id)
                WHERE s.usn=? ORDER BY s.preference_order
                """,
                (usn.strip().upper(),),
            )
        ]


def verify_student(usn, verification_code):
    usn = usn.strip().upper()
    code = verification_code.strip()
    if not code:
        raise ValueError("Enter your verification code.")
    with connect() as con:
        rows = con.execute(
            "SELECT verification_code_hash FROM selections WHERE usn=?", (usn,)
        ).fetchall()
    if not rows or any(
        row["verification_code_hash"] != _hash_code(code) for row in rows
    ):
        raise ValueError("USN or verification code is incorrect.")


def _check_seat(con, elective_id):
    row = con.execute(
        """SELECT seat_limit -
        (SELECT COUNT(*) FROM selections WHERE elective_id=?) AS remaining
        FROM electives WHERE elective_id=?""",
        (elective_id, elective_id),
    ).fetchone()
    if row is None or row["remaining"] <= 0:
        raise ValueError("No seats left in that elective.")


def select_elective(elective_id, name, usn, verification_code):
    name, usn = name.strip(), usn.strip().upper()
    verification_code = verification_code.strip()
    if not (name and usn):
        raise ValueError("Enter your name and USN.")
    if len(verification_code) < 4:
        raise ValueError("Use a verification code with at least 4 characters.")
    _check_deadline()
    with connect(write=True) as con:
        rows = con.execute(
            "SELECT * FROM selections WHERE usn=?", (usn,)
        ).fetchall()
        if any(r["elective_id"] == elective_id for r in rows):
            raise ValueError("You have already selected this elective.")
        if len(rows) >= MAX_CHOICES:
            raise ValueError(f"You can hold at most {MAX_CHOICES} electives.")
        if rows and rows[0]["student_name"].casefold() != name.casefold():
            raise ValueError("This USN is registered under a different name.")
        if rows and any(
            r["verification_code_hash"] != _hash_code(verification_code)
            for r in rows
        ):
            raise ValueError("This USN uses a different verification code.")
        _check_seat(con, elective_id)
        used = {r["preference_order"] for r in rows}
        pref = min(set(range(1, MAX_CHOICES + 1)) - used)
        now = _timestamp()
        con.execute(
            "INSERT INTO selections(elective_id, student_name, usn, preference_order,"
            " selected_date, verification_code_hash, created_at, updated_at)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (
                elective_id,
                name,
                usn,
                pref,
                date.today().isoformat(),
                _hash_code(verification_code),
                now,
                now,
            ),
        )
        _audit(
            con,
            "selected",
            f"Preference {pref} selected",
            usn,
            elective_id,
        )
    return pref


def change_elective(selection_id, new_elective_id, verification_code):
    verify_student(
        con_usn_for_selection(selection_id), verification_code
    )
    _check_deadline()
    with connect(write=True) as con:
        old = con.execute(
            "SELECT * FROM selections WHERE selection_id=?", (selection_id,)
        ).fetchone()
        if old is None:
            raise ValueError("Selection not found.")
        if con.execute(
            "SELECT 1 FROM selections WHERE usn=? AND elective_id=?",
            (old["usn"], new_elective_id),
        ).fetchone():
            raise ValueError("You have already selected that elective.")
        _check_seat(con, new_elective_id)
        con.execute(
            "UPDATE selections SET elective_id=?, selected_date=?, updated_at=? "
            "WHERE selection_id=?",
            (
                new_elective_id,
                date.today().isoformat(),
                _timestamp(),
                selection_id,
            ),
        )
        _audit(
            con,
            "changed",
            f"Selection {selection_id} changed",
            old["usn"],
            new_elective_id,
        )


def drop_selection(selection_id, verification_code):
    verify_student(
        con_usn_for_selection(selection_id), verification_code
    )
    _check_deadline()
    with connect(write=True) as con:
        old = con.execute(
            "SELECT * FROM selections WHERE selection_id=?", (selection_id,)
        ).fetchone()
        if old is None:
            raise ValueError("Selection not found.")
        con.execute(
            "DELETE FROM selections WHERE selection_id=?", (selection_id,)
        )
        _audit(
            con,
            "dropped",
            f"Selection {selection_id} dropped",
            old["usn"],
            old["elective_id"],
        )


def con_usn_for_selection(selection_id):
    with connect() as con:
        row = con.execute(
            "SELECT usn FROM selections WHERE selection_id=?", (selection_id,)
        ).fetchone()
    if row is None:
        raise ValueError("Selection not found.")
    return row["usn"]


def audit_log():
    with connect() as con:
        return [
            dict(r)
            for r in con.execute(
                "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT 100"
            )
        ]


def selection_export():
    with connect() as con:
        return [
            dict(r)
            for r in con.execute(
                """SELECT s.selection_id, s.usn, s.student_name,
                s.preference_order, s.selected_date, s.created_at, s.updated_at,
                e.course_code, e.course_name, e.faculty_name
                FROM selections s JOIN electives e USING(elective_id)
                ORDER BY s.usn, s.preference_order"""
            )
        ]
