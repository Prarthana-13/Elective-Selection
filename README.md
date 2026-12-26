# Elective Course Selection System

A Streamlit and SQLite app where students choose electives with limited seats.

## Run
    python -m venv .venv
    .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    streamlit run app.py

`electives.db` is created on first run.

## Features
- Search, filter, and sort elective courses
- Two-column course cards with seat occupancy and availability badges
- Select up to 3 electives in preference order
- Private verification codes protect student choice changes
- Change or drop choices until the deadline with confirmation
- Student selection summary and downloadable receipt
- Password-protected admin tools
- Add, edit, and delete electives
- Admin dashboard, audit log, and CSV exports
- Database migrations, absolute database path, and lookup indexes

## Configuration
Admin tools require a password. Set either:

```powershell
$env:ADMIN_PASSWORD = "choose-a-strong-password"
```

Or copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and set
`admin_password`. Never commit the real secrets file.

## Database
- `electives(elective_id, course_code, course_name, faculty_name, seat_limit)`
- `selections(selection_id, elective_id, student_name, usn, preference_order, selected_date)`
- `settings(key, value)` stores the deadline

## Assumptions and limits
- Every saved choice reserves one seat.
- Student verification codes are hashed and never stored in plain text.
- Existing selections created before verification codes were introduced need a
  new verification code before they can be managed.
- Admin authentication is a shared password, not individual accounts.

## Test cases
| Test | Expected |
|---|---|
| Same USN selects the same course twice | Rejected |
| Select a full course | Rejected |
| Fourth choice by one student | Rejected |
| Change after the deadline | Rejected |
| Wrong student verification code | Rejected |
| Admin action without password | Blocked |

## AI tools used
Claude generated the first version of the code and this README.
(Add what you tested, changed and debugged yourself.)
