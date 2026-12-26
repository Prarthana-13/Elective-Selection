from datetime import date, timedelta

import streamlit as st

import db

st.set_page_config(page_title="Elective Selection", page_icon="🎓")
db.init_db()


def run(action, message):
    """Run a database action, then refresh the page or show why it failed."""
    try:
        action()
    except ValueError as e:
        st.error(str(e))
    else:
        st.session_state.flash = message
        st.rerun()


st.title("Elective selection")
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

deadline = db.get_deadline()
st.caption(f"Choices can be made or changed until {deadline}." if deadline else "No deadline set yet.")

electives = db.enrolment()
labels = {e["elective_id"]: f'{e["course_code"]} {e["course_name"]} ({e["remaining"]} seats left)'
          for e in electives}

seats_tab, select_tab, change_tab, admin_tab = st.tabs(["Seats", "Select", "Change or drop", "Admin"])

with seats_tab:
    if not electives:
        st.info("No electives yet. Add one in the Admin tab.")
    for e in electives:
        st.progress(min(e["enrolled"] / e["seat_limit"], 1.0),
                    text=f'{e["course_code"]} {e["course_name"]}, {e["faculty_name"]}: '
                         f'{e["enrolled"]} enrolled, {e["remaining"]} remaining')

with select_tab:
    with st.form("select"):
        name = st.text_input("Student name")
        usn = st.text_input("USN")
        choice = st.selectbox("Elective", list(labels), format_func=labels.get)
        st.caption(f"Add up to {db.MAX_CHOICES}, one at a time, most wanted first.")
        if st.form_submit_button("Select elective", disabled=not electives):
            run(lambda: db.select_elective(choice, name, usn), "Elective selected.")

with change_tab:
    lookup = st.text_input("Your USN", key="lookup")
    mine = db.student_choices(lookup) if lookup else []
    if lookup and not mine:
        st.info("No selections found for this USN.")
    if mine:
        st.dataframe([{"Preference": s["preference_order"], "Code": s["course_code"],
                       "Course": s["course_name"], "Date": s["selected_date"]} for s in mine],
                     hide_index=True)
        picks = {s["selection_id"]: f'{s["course_code"]} {s["course_name"]}' for s in mine}
        old = st.selectbox("Selection to change", list(picks), format_func=picks.get)
        new = st.selectbox("New elective", list(labels), format_func=labels.get)
        left, right = st.columns(2)
        if left.button("Change elective"):
            run(lambda: db.change_elective(old, new), "Elective changed.")
        if right.button("Drop selection"):
            run(lambda: db.drop_selection(old), "Selection dropped.")

with admin_tab:
    with st.form("add", clear_on_submit=False):
        code = st.text_input("Course code")
        course = st.text_input("Course name")
        faculty = st.text_input("Faculty name")
        seats = st.number_input("Seat limit", min_value=1, value=30, step=1)
        if st.form_submit_button("Add elective"):
            run(lambda: db.add_elective(code, course, faculty, seats), "Elective added.")
    day = st.date_input("Selection deadline", value=deadline or date.today() + timedelta(days=7))
    if st.button("Save deadline"):
        run(lambda: db.set_deadline(day), "Deadline saved.")
