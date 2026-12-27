"""Calls the REST API. Has the same function names as db.py, so app.py can use it."""
import os
from datetime import date

import requests
import streamlit as st

from api import configured_password

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
MAX_CHOICES = 3


def _call(method, path, admin=False, code=None, **kwargs):
    headers = {}
    if admin:
        headers["X-Admin-Password"] = configured_password() or ""
    if code is not None:
        headers["X-Verification-Code"] = code.strip()
    try:
        response = requests.request(method, API_URL + path, headers=headers, timeout=10, **kwargs)
    except requests.RequestException:
        st.error("The API is not running. Start it with: uvicorn api:app --reload")
        st.stop()
    if not response.ok:
        raise ValueError(str(response.json().get("detail", "Request failed.")))
    return response.json()


def init_db():
    _call("GET", "/deadline")


def get_deadline():
    value = _call("GET", "/deadline")["deadline"]
    return date.fromisoformat(value) if value else None


def set_deadline(day):
    _call("PUT", "/deadline", admin=True, json={"deadline": day.isoformat()})


def enrolment():
    return _call("GET", "/electives")


def _course(code, name, faculty, seats):
    return {"course_code": code, "course_name": name, "faculty_name": faculty,
            "seat_limit": int(seats)}


def add_elective(code, name, faculty, seats):
    _call("POST", "/electives", admin=True, json=_course(code, name, faculty, seats))


def update_elective(elective_id, code, name, faculty, seats):
    _call("PUT", f"/electives/{elective_id}", admin=True, json=_course(code, name, faculty, seats))


def delete_elective(elective_id):
    _call("DELETE", f"/electives/{elective_id}", admin=True)


def select_elective(elective_id, name, usn, verification_code):
    body = {"elective_id": elective_id, "student_name": name, "usn": usn,
            "verification_code": verification_code}
    return _call("POST", "/selections", json=body)["preference_order"]


def verify_student(usn, verification_code):
    _call("POST", f"/students/{usn.strip()}/verify", code=verification_code)
    st.session_state.api_code = verification_code


def student_choices(usn):
    return _call("GET", f"/students/{usn.strip()}/choices",
                 code=st.session_state.get("api_code", ""))


def change_elective(selection_id, new_elective_id, verification_code):
    _call("PUT", f"/selections/{selection_id}",
          json={"new_elective_id": new_elective_id, "verification_code": verification_code})


def drop_selection(selection_id, verification_code):
    _call("DELETE", f"/selections/{selection_id}", code=verification_code)


def dashboard():
    return _call("GET", "/admin/dashboard", admin=True)


def audit_log():
    return _call("GET", "/admin/audit", admin=True)


def selection_export():
    return _call("GET", "/admin/selections", admin=True)
