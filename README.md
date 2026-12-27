# Elective Course Selection System

A Streamlit and SQLite app where students choose electives with limited seats.

## Run
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    streamlit run app.py

For admin access, create .streamlit/secrets.toml containing:
    ADMIN_PASSWORD = "your-password"

## Features
- Add electives with seat limits
- Select electives using a private verification code
- Block duplicate selections
- Full courses cannot be selected
- Change or drop choices before the deadline
- View enrolment and seats remaining
- Admin panel with edit, audit log and export

## AI tools used
Claude generated the first version of the app. GitHub Copilot was used to improve the design and features. I ran and tested the app, fixed setup problems with AI help and pushed it using Git.

## Screenshots
See the screenshots folder.
## REST API
Start the API first, in its own terminal:
    uvicorn api:app --reload
Then start the app in a second terminal:
    streamlit run app.py
API documentation: http://127.0.0.1:8000/docs
Tests: python -m pytest test_api.py