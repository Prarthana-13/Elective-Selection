"""REST API for elective selection. Run: uvicorn api:app --reload"""
import hmac
import os
import tomllib
from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import db

app = FastAPI(title="Elective Selection API")
db.init_db()


class Elective(BaseModel):
    course_code: str
    course_name: str
    faculty_name: str
    seat_limit: int


class Selection(BaseModel):
    elective_id: int
    student_name: str
    usn: str
    verification_code: str


class Change(BaseModel):
    new_elective_id: int
    verification_code: str


class Deadline(BaseModel):
    deadline: date


@app.exception_handler(ValueError)
def rule_error(request: Request, exc: ValueError):
    """Turn a broken business rule into the matching HTTP status."""
    text = str(exc)
    if "not found" in text:
        status = 404
    elif "incorrect" in text or "different verification code" in text:
        status = 401
    elif any(w in text for w in ("already", "No seats", "at most", "Cannot", "deadline")):
        status = 409
    else:
        status = 400
    return JSONResponse({"detail": text}, status_code=status)


def configured_password():
    path = Path(__file__).with_name(".streamlit") / "secrets.toml"
    secrets = tomllib.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    return (secrets.get("admin_password") or secrets.get("ADMIN_PASSWORD")
            or os.getenv("ADMIN_PASSWORD"))


def admin(x_admin_password: str = Header("")):
    expected = configured_password()
    if not expected or not hmac.compare_digest(x_admin_password.encode(), expected.encode()):
        raise HTTPException(401, "Admin password is missing or incorrect.")


@app.get("/electives")
def list_electives():
    return db.enrolment()


@app.post("/electives", status_code=201, dependencies=[Depends(admin)])
def create_elective(e: Elective):
    db.add_elective(e.course_code, e.course_name, e.faculty_name, e.seat_limit)
    return {"message": "Elective added."}


@app.put("/electives/{elective_id}", dependencies=[Depends(admin)])
def edit_elective(elective_id: int, e: Elective):
    db.update_elective(elective_id, e.course_code, e.course_name, e.faculty_name, e.seat_limit)
    return {"message": "Elective updated."}


@app.delete("/electives/{elective_id}", dependencies=[Depends(admin)])
def remove_elective(elective_id: int):
    db.delete_elective(elective_id)
    return {"message": "Elective deleted."}


@app.post("/selections", status_code=201)
def create_selection(s: Selection):
    preference = db.select_elective(s.elective_id, s.student_name, s.usn, s.verification_code)
    return {"preference_order": preference}


@app.get("/students/{usn}/choices")
def choices(usn: str, x_verification_code: str = Header("")):
    if db.student_choices(usn):
        db.verify_student(usn, x_verification_code)
    rows = db.student_choices(usn)
    for row in rows:
        row.pop("verification_code_hash", None)
    return rows


@app.post("/students/{usn}/verify")
def verify(usn: str, x_verification_code: str = Header("")):
    db.verify_student(usn, x_verification_code)
    return {"verified": True}


@app.put("/selections/{selection_id}")
def update_selection(selection_id: int, c: Change):
    db.change_elective(selection_id, c.new_elective_id, c.verification_code)
    return {"message": "Elective changed."}


@app.delete("/selections/{selection_id}")
def delete_selection(selection_id: int, x_verification_code: str = Header("")):
    db.drop_selection(selection_id, x_verification_code)
    return {"message": "Selection dropped."}


@app.get("/deadline")
def read_deadline():
    return {"deadline": db.get_deadline()}


@app.put("/deadline", dependencies=[Depends(admin)])
def write_deadline(d: Deadline):
    db.set_deadline(d.deadline)
    return {"message": "Deadline saved."}


@app.get("/admin/dashboard", dependencies=[Depends(admin)])
def dashboard():
    return db.dashboard()


@app.get("/admin/audit", dependencies=[Depends(admin)])
def audit():
    return db.audit_log()


@app.get("/admin/selections", dependencies=[Depends(admin)])
def all_selections():
    return db.selection_export()
