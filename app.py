import csv
import hmac
import io
import os
import re
import sqlite3
from datetime import date, timedelta

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

import api_client as db  # all data goes through the REST API

st.set_page_config(
    page_title="Elective Selection",
    page_icon="🎓",
    layout="wide",
)
db.init_db()

dark_mode = st.sidebar.toggle(
    "Dark theme",
    value=False,
    key="dark_theme",
    help="Switch between light and dark colour themes.",
)

palette = (
    {
        "app_bg": "#101827",
        "app_bg_end": "#182237",
        "surface": "#1d293d",
        "surface_alt": "#243249",
        "border": "#3a4a64",
        "text": "#e8edf7",
        "muted": "#aebbd1",
        "hero_start": "#23395b",
        "hero_mid": "#4d3d72",
        "hero_end": "#754c66",
        "hero_text": "#f8f7ff",
        "hero_muted": "#ded8ef",
        "status_open_bg": "#26334c",
        "status_open_text": "#d9dff7",
        "status_open_border": "#4d5d7e",
        "status_closed_bg": "#4a302b",
        "status_closed_text": "#ffd5c4",
        "status_closed_border": "#805246",
        "status_none_bg": "#293548",
        "status_none_text": "#c5d0df",
        "status_none_border": "#45556c",
        "badge_available_bg": "#303e60",
        "badge_available_text": "#d9dff7",
        "badge_fast_bg": "#4a302b",
        "badge_fast_text": "#ffd5c4",
        "badge_full_bg": "#4b2937",
        "badge_full_text": "#ffc5d2",
        "progress_start": "#8ea6d4",
        "progress_end": "#c3a7e8",
        "button_start": "#718ab7",
        "button_end": "#a580ce",
        "focus": "#c5a7ee",
    }
    if dark_mode
    else {
        "app_bg": "#f4f8fb",
        "app_bg_end": "#ffffff",
        "surface": "#ffffff",
        "surface_alt": "#f8fafc",
        "border": "#dce8ef",
        "text": "#12354a",
        "muted": "#607681",
        "hero_start": "#dbe8f6",
        "hero_mid": "#eadcf7",
        "hero_end": "#f7d8df",
        "hero_text": "#3f4566",
        "hero_muted": "#59658a",
        "status_open_bg": "#edf1ff",
        "status_open_text": "#59658a",
        "status_open_border": "#d4dcf5",
        "status_closed_bg": "#fff1e8",
        "status_closed_text": "#9a4a1f",
        "status_closed_border": "#ffd3b8",
        "status_none_bg": "#eef4f8",
        "status_none_text": "#526b78",
        "status_none_border": "#dce8ef",
        "badge_available_bg": "#edf1ff",
        "badge_available_text": "#59658a",
        "badge_fast_bg": "#fff1e8",
        "badge_fast_text": "#9a4a1f",
        "badge_full_bg": "#f8e7ea",
        "badge_full_text": "#8e3a4b",
        "progress_start": "#a8b8d8",
        "progress_end": "#c3b6e8",
        "button_start": "#829bc5",
        "button_end": "#b49bd8",
        "focus": "#7659a8",
    }
)

theme_css = """
    <style>
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(180deg, __APP_BG__ 0%, __APP_BG_END__ 42%);
        color: __TEXT__;
    }
    [data-testid="stHeader"],
    [data-testid="stSidebar"] {
        background: transparent;
    }
    [data-testid="stSidebar"] > div {
        background: __SURFACE__;
        border-right: 1px solid __BORDER__;
    }
    [data-testid="stMainBlockContainer"] {
        padding-top: 2rem;
        padding-bottom: 4rem;
    }
    .hero {
        position: relative;
        overflow: hidden;
        padding: 1.55rem 1.75rem;
        border: 1px solid __BORDER__;
        border-radius: 18px;
        background: linear-gradient(120deg, __HERO_START__ 0%, __HERO_MID__ 55%, __HERO_END__ 100%);
        margin-bottom: 1.25rem;
        box-shadow: 0 12px 28px rgba(18,53,74,.16);
    }
    .hero h1 {
        margin: 0;
        color: __HERO_TEXT__;
        font-size: 2.25rem;
    }
    .hero p { margin: .35rem 0 0; color: __HERO_MUTED__; }
    [data-testid="stMetric"] {
        background: __SURFACE__;
        border: 1px solid __BORDER__;
        border-radius: 14px;
        padding: 1rem;
        box-shadow: 0 4px 16px rgba(18,53,74,.05);
    }
    [data-testid="stMetricLabel"] { color: __MUTED__; }
    [data-testid="stMetricValue"] { color: __TEXT__; }
    [data-testid="stTabs"] { margin-top: 1.25rem; }
    [data-testid="stForm"] {
        border: 1px solid __BORDER__;
        border-radius: 16px;
        padding: 1.25rem;
        background: __SURFACE__;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: __SURFACE__;
        border-color: __BORDER__ !important;
    }
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stCaptionContainer"],
    [data-testid="stWidgetLabel"] {
        color: __TEXT__;
    }
    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stSelectbox"] div[role="combobox"] {
        background: __SURFACE_ALT__;
        color: __TEXT__;
        border-color: __BORDER__;
    }
    [data-testid="stDataFrame"] {
        background: __SURFACE__;
        border: 1px solid __BORDER__;
        border-radius: 12px;
    }
    .status-bar {
        display: flex;
        align-items: center;
        padding: .75rem 1rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        font-weight: 600;
    }
    .status-open {
        background: __STATUS_OPEN_BG__;
        color: __STATUS_OPEN_TEXT__;
        border: 1px solid __STATUS_OPEN_BORDER__;
    }
    .status-closed {
        background: __STATUS_CLOSED_BG__;
        color: __STATUS_CLOSED_TEXT__;
        border: 1px solid __STATUS_CLOSED_BORDER__;
    }
    .status-none {
        background: __STATUS_NONE_BG__;
        color: __STATUS_NONE_TEXT__;
        border: 1px solid __STATUS_NONE_BORDER__;
    }
    .badge {
        display: inline-block;
        padding: .25rem .55rem;
        border-radius: 999px;
        font-size: .78rem;
        font-weight: 700;
    }
    .badge-available {
        background: __BADGE_AVAILABLE_BG__;
        color: __BADGE_AVAILABLE_TEXT__;
    }
    .badge-fast {
        background: __BADGE_FAST_BG__;
        color: __BADGE_FAST_TEXT__;
    }
    .badge-full {
        background: __BADGE_FULL_BG__;
        color: __BADGE_FULL_TEXT__;
    }
    [data-testid="stProgress"] > div > div {
        background: linear-gradient(90deg, __PROGRESS_START__, __PROGRESS_END__);
    }
    [data-testid="stButton"] button[kind="primary"] {
        background: linear-gradient(90deg, __BUTTON_START__, __BUTTON_END__);
        border: none;
    }
    [data-testid="stButton"] button:focus-visible,
    [data-testid="stTextInput"] input:focus-visible,
    [data-testid="stSelectbox"] div[role="combobox"]:focus-visible {
        outline: 3px solid __FOCUS__ !important;
        outline-offset: 2px;
    }
    @media (max-width: 700px) {
        [data-testid="stMainBlockContainer"] { padding: 1rem .75rem 3rem; }
        .hero { padding: 1.2rem; }
        .hero h1 { font-size: 1.75rem; }
    }
    </style>
    """

for name, value in palette.items():
    theme_css = theme_css.replace(f"__{name.upper()}__", value)

st.markdown(theme_css, unsafe_allow_html=True)


def run(action, message):
    """Run a database action and surface expected failures."""
    try:
        action()
    except (ValueError, sqlite3.Error) as exc:
        st.error(str(exc))
    else:
        st.session_state.flash = message
        st.rerun()


def valid_usn(value):
    return bool(re.fullmatch(r"[A-Za-z0-9]{5,20}", value.strip()))


def csv_download(rows, filename):
    output = io.StringIO()
    if rows:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return output.getvalue(), filename


def admin_password():
    try:
        configured = st.secrets.get("admin_password")
    except StreamlitSecretNotFoundError:
        configured = None
    return configured or os.getenv("ADMIN_PASSWORD")


def verify_admin(password):
    configured = admin_password()
    if not configured:
        raise ValueError(
            "Admin password is not configured. Set ADMIN_PASSWORD or "
            "admin_password in .streamlit/secrets.toml."
        )
    if not hmac.compare_digest(password, configured):
        raise ValueError("Incorrect admin password.")


def receipt_text(student_choices):
    lines = [
        "Elective selection receipt",
        f"USN: {student_choices[0]['usn']}",
        f"Student: {student_choices[0]['student_name']}",
        "",
    ]
    for choice in student_choices:
        lines.append(
            f"{choice['preference_order']}. {choice['course_code']} - "
            f"{choice['course_name']} ({choice['faculty_name']})"
        )
    return "\n".join(lines)


st.markdown(
    """
    <div class="hero">
        <h1>Elective selection</h1>
        <p>Compare courses, reserve preferences, and manage selections in one place.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

deadline = db.get_deadline()
electives = db.enrolment()
total_seats = sum(e["seat_limit"] for e in electives)
remaining_seats = sum(max(e["remaining"], 0) for e in electives)
filled_seats = sum(e["enrolled"] for e in electives)
utilization = round(filled_seats / total_seats * 100) if total_seats else 0
days_left = (deadline - date.today()).days if deadline else None

if deadline and days_left >= 0:
    status_class, status_text = (
        "status-open",
        f"Selection is open — {days_left} day(s) remaining",
    )
elif deadline:
    status_class, status_text = (
        "status-closed",
        f"Selection closed on {deadline.strftime('%d %b %Y')}",
    )
else:
    status_class, status_text = (
        "status-none",
        "No selection deadline has been set",
    )
st.markdown(
    f'<div class="status-bar {status_class}">{status_text}</div>',
    unsafe_allow_html=True,
)

metric_left, metric_mid, metric_right, metric_far_right = st.columns(4)
metric_left.metric("Electives", len(electives))
metric_mid.metric("Seats available", remaining_seats)
metric_right.metric("Seat utilization", f"{utilization}%")
metric_far_right.metric(
    "Deadline",
    deadline.strftime("%d %b %Y") if deadline else "Not set",
)

with st.expander("How it works"):
    st.markdown(
        """
        1. Enter your name, USN, and a private verification code.
        2. Choose one elective at a time in your preferred order.
        3. Use the same USN and verification code to review, change, or drop choices.
        """
    )
st.progress(1 / 3, text="Step 1 of 3 — review available courses")

labels = {
    e["elective_id"]: f'{e["course_code"]} — {e["course_name"]} '
    f'({e["remaining"]} seats left)'
    for e in electives
}
available_labels = {
    elective_id: label
    for elective_id, label in labels.items()
    if next(e["remaining"] for e in electives if e["elective_id"] == elective_id) > 0
}

seats_tab, select_tab, change_tab, admin_tab = st.tabs(
    ["📊 Courses", "➕ Select", "🔄 Manage choices", "⚙️ Admin"]
)

with seats_tab:
    if not electives:
        st.info("No electives yet. Add one in the Admin tab.")
    else:
        search_col, filter_col, sort_col = st.columns([3, 1, 1])
        query = search_col.text_input(
            "Search courses",
            placeholder="Course code, name, or faculty",
        ).strip().casefold()
        availability = filter_col.selectbox(
            "Availability",
            ["All courses", "Seats available", "Full courses"],
        )
        sort_by = sort_col.selectbox(
            "Sort",
            ["Course code", "Seats available", "Faculty"],
        )
        shown = [
            e
            for e in electives
            if query
            in f'{e["course_code"]} {e["course_name"]} {e["faculty_name"]}'.casefold()
        ]
        if availability == "Seats available":
            shown = [e for e in shown if e["remaining"] > 0]
        elif availability == "Full courses":
            shown = [e for e in shown if e["remaining"] <= 0]
        if sort_by == "Seats available":
            shown.sort(key=lambda e: e["remaining"], reverse=True)
        elif sort_by == "Faculty":
            shown.sort(key=lambda e: e["faculty_name"].casefold())
        else:
            shown.sort(key=lambda e: e["course_code"].casefold())

        st.caption(
            f"Showing {len(shown)} of {len(electives)} courses · "
            f"{remaining_seats} of {total_seats} seats available."
        )
        if not shown:
            st.info("No courses match your search and availability filter.")
        for i in range(0, len(shown), 2):
            columns = st.columns(2)
            for column, e in zip(columns, shown[i : i + 2]):
                with column.container(border=True):
                    status = (
                        "Full"
                        if e["remaining"] <= 0
                        else "Filling fast"
                        if e["remaining"] <= 5
                        else "Available"
                    )
                    badge_class = (
                        "badge-full"
                        if e["remaining"] <= 0
                        else "badge-fast"
                        if e["remaining"] <= 5
                        else "badge-available"
                    )
                    st.markdown(
                        f'<span class="badge {badge_class}">{status}</span>',
                        unsafe_allow_html=True,
                    )
                    st.subheader(e["course_name"])
                    st.markdown(
                        f"**{e['course_code']}** · Faculty: {e['faculty_name']}"
                    )
                    occupied = round(e["enrolled"] / e["seat_limit"] * 100)
                    st.progress(
                        min(e["enrolled"] / e["seat_limit"], 1.0),
                        text=f"{occupied}% occupied · "
                        f"{max(e['remaining'], 0)} of {e['seat_limit']} seats left",
                    )

with select_tab:
    st.subheader("Reserve an elective")
    st.caption(
        f"Choose up to {db.MAX_CHOICES} electives. "
        "Your first selection is your first preference."
    )
    if deadline and date.today() > deadline:
        st.warning("The selection deadline has passed.")
    with st.form("select"):
        name = st.text_input("Student name", placeholder="Enter your full name")
        usn = st.text_input("USN", placeholder="e.g. 1AB23CS001")
        verification_code = st.text_input(
            "Private verification code",
            type="password",
            help="Use this code later to manage your choices.",
        )
        choice = None
        if available_labels:
            choice = st.selectbox(
                "Elective",
                list(available_labels),
                format_func=available_labels.get,
            )
        else:
            st.warning("No electives currently have seats available.")
        submitted = st.form_submit_button(
            "Reserve elective",
            type="primary",
            disabled=not available_labels,
            use_container_width=True,
        )
        if submitted:
            if not name.strip():
                st.error("Enter your name.")
            elif not valid_usn(usn):
                st.error("USN must contain 5–20 letters or numbers.")
            elif len(verification_code.strip()) < 4:
                st.error("Use a verification code with at least 4 characters.")
            else:
                run(
                    lambda: db.select_elective(
                        choice,
                        name,
                        usn,
                        verification_code,
                    ),
                    "Elective selected.",
                )

with change_tab:
    st.subheader("Find and manage your selections")
    if "verified_usn" not in st.session_state:
        with st.form("lookup"):
            lookup = st.text_input("Your USN", placeholder="e.g. 1AB23CS001")
            lookup_code = st.text_input(
                "Private verification code",
                type="password",
            )
            if st.form_submit_button("Verify and view choices", type="primary"):
                if not valid_usn(lookup):
                    st.error("USN must contain 5–20 letters or numbers.")
                else:
                    try:
                        db.verify_student(lookup, lookup_code)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        st.session_state.verified_usn = lookup.strip().upper()
                        st.rerun()
    else:
        st.caption(f"Verified USN: {st.session_state.verified_usn}")
        if st.button("Use a different USN"):
            st.session_state.pop("verified_usn")
            st.rerun()

    mine = (
        db.student_choices(st.session_state.verified_usn)
        if "verified_usn" in st.session_state
        else []
    )
    if mine:
        choice_col, preference_col = st.columns(2)
        choice_col.metric("Current choices", len(mine))
        preference_col.metric("Choices remaining", db.MAX_CHOICES - len(mine))
        st.dataframe(
            [
                {
                    "Preference": s["preference_order"],
                    "Code": s["course_code"],
                    "Course": s["course_name"],
                    "Faculty": s["faculty_name"],
                    "Selected": s["selected_date"],
                }
                for s in mine
            ],
            hide_index=True,
            use_container_width=True,
        )
        st.download_button(
            "Download selection receipt",
            receipt_text(mine),
            f"{mine[0]['usn']}-selection.txt",
            "text/plain",
            use_container_width=True,
        )
        picks = {
            s["selection_id"]: f'{s["course_code"]} — {s["course_name"]}'
            for s in mine
        }
        old = st.selectbox(
            "Selection to manage",
            list(picks),
            format_func=picks.get,
        )
        current = next(s for s in mine if s["selection_id"] == old)
        selected_ids = {s["elective_id"] for s in mine}
        change_labels = {
            elective_id: label
            for elective_id, label in available_labels.items()
            if elective_id not in selected_ids
        }
        st.caption(f"Changing preference {current['preference_order']}.")
        new = None
        if change_labels:
            new = st.selectbox(
                "Replace with",
                list(change_labels),
                format_func=change_labels.get,
            )
        else:
            st.info("No other elective with available seats can be selected.")
        confirmation_code = st.text_input(
            "Verification code for this action",
            type="password",
            key="manage_code",
        )
        confirm_change = st.checkbox(
            "I confirm I want to replace this selection."
        )
        confirm_drop = st.checkbox(
            "I confirm I want to permanently drop this selection."
        )
        left, right = st.columns(2)
        if left.button(
            "Change elective",
            type="primary",
            disabled=not change_labels or not confirm_change,
            use_container_width=True,
        ):
            run(
                lambda: db.change_elective(old, new, confirmation_code),
                "Elective changed.",
            )
        if right.button(
            "Drop selection",
            disabled=not confirm_drop,
            use_container_width=True,
        ):
            run(
                lambda: db.drop_selection(old, confirmation_code),
                "Selection dropped.",
            )

with admin_tab:
    if not st.session_state.get("admin_authenticated", False):
        st.subheader("Admin sign-in")
        configured_password = admin_password()
        if not configured_password:
            st.warning(
                "Set ADMIN_PASSWORD or admin_password in "
                ".streamlit/secrets.toml before using admin tools."
            )
        with st.form("admin_login"):
            password = st.text_input("Admin password", type="password")
            if st.form_submit_button("Sign in", type="primary"):
                try:
                    verify_admin(password)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.session_state.admin_authenticated = True
                    st.rerun()
    else:
        if st.button("Sign out"):
            st.session_state.admin_authenticated = False
            st.rerun()
        stats = db.dashboard()
        metric_a, metric_b, metric_c, metric_d = st.columns(4)
        metric_a.metric("Courses", stats["courses"])
        metric_b.metric("Selections", stats["selections"])
        metric_c.metric("Students", stats["students"])
        metric_d.metric("Full courses", stats["full"])

        add_tab, edit_tab, deadline_tab, audit_tab, export_tab = st.tabs(
            ["Add", "Edit / delete", "Deadline", "Audit log", "Export"]
        )
        with add_tab:
            with st.form("add", clear_on_submit=False):
                code = st.text_input("Course code", placeholder="e.g. CS401")
                course = st.text_input("Course name", placeholder="Course title")
                faculty = st.text_input("Faculty name", placeholder="Instructor")
                seats = st.number_input("Seat limit", min_value=1, value=30, step=1)
                if st.form_submit_button("Add elective", use_container_width=True):
                    run(
                        lambda: db.add_elective(code, course, faculty, seats),
                        "Elective added.",
                    )
        with edit_tab:
            if electives:
                edit_labels = {
                    e["elective_id"]: f'{e["course_code"]} — {e["course_name"]}'
                    for e in electives
                }
                edit_id = st.selectbox(
                    "Elective",
                    list(edit_labels),
                    format_func=edit_labels.get,
                )
                selected = next(
                    e for e in electives if e["elective_id"] == edit_id
                )
                with st.form("edit"):
                    edit_code = st.text_input(
                        "Course code",
                        value=selected["course_code"],
                    )
                    edit_name = st.text_input(
                        "Course name",
                        value=selected["course_name"],
                    )
                    edit_faculty = st.text_input(
                        "Faculty name",
                        value=selected["faculty_name"],
                    )
                    edit_seats = st.number_input(
                        "Seat limit",
                        min_value=1,
                        value=int(selected["seat_limit"]),
                        step=1,
                    )
                    if st.form_submit_button("Save changes", use_container_width=True):
                        run(
                            lambda: db.update_elective(
                                edit_id,
                                edit_code,
                                edit_name,
                                edit_faculty,
                                edit_seats,
                            ),
                            "Elective updated.",
                        )
                confirm_delete = st.checkbox(
                    "I confirm I want to delete this elective."
                )
                if st.button(
                    "Delete elective",
                    disabled=not confirm_delete,
                    use_container_width=True,
                ):
                    run(
                        lambda: db.delete_elective(edit_id),
                        "Elective deleted.",
                    )
            else:
                st.info("No electives to edit.")
        with deadline_tab:
            st.caption("Students cannot make changes after this date.")
            day = st.date_input(
                "Selection deadline",
                value=deadline or date.today() + timedelta(days=7),
            )
            if st.button("Save deadline", use_container_width=True):
                run(lambda: db.set_deadline(day), "Deadline saved.")
        with audit_tab:
            audit = db.audit_log()
            st.dataframe(audit, hide_index=True, use_container_width=True)
        with export_tab:
            course_csv, _ = csv_download(electives, "enrolment.csv")
            selections_csv, _ = csv_download(
                db.selection_export(),
                "selections.csv",
            )
            st.download_button(
                "Download course enrolment",
                course_csv,
                "enrolment.csv",
                "text/csv",
                use_container_width=True,
            )
            st.download_button(
                "Download student selections",
                selections_csv,
                "selections.csv",
                "text/csv",
                use_container_width=True,
            )
