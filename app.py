"""app.py: CampusGuide main page for local, Colab, and Streamlit Cloud.

The Groq key is read in this order:
1. Streamlit Secrets (Streamlit Community Cloud, or .streamlit/secrets.toml locally)
2. The GROQ_API_KEY environment variable (Colab or your own computer)

The key is never written in this file.
"""
import os

import pandas as pd
import streamlit as st

import db
import utils

# The Groq model name lives in one place so it is easy to change later.
GROQ_MODEL = "llama-3.3-70b-versatile"


def get_groq_key() -> str | None:
    """Return the Groq API key from Streamlit Secrets or the environment, or None if missing."""
    try:
        key = st.secrets.get("GROQ_API_KEY")  # no error if the secrets file does not exist
    except Exception:
        key = None
    return key or os.environ.get("GROQ_API_KEY")


def combine_date_time(day, clock) -> str:
    """Join a date and a time into the 'YYYY-MM-DDTHH:MM' text that db.py stores."""
    return f"{day.isoformat()}T{clock.strftime('%H:%M')}"


def split_deadline(text: str):
    """Split stored deadline text back into a date and a time for the form widgets."""
    parsed = utils.parse_deadline(text)
    return parsed.date(), parsed.time().replace(second=0, microsecond=0)


def flash(message: str) -> None:
    """Save a success message, then refresh the page so the table shows new data."""
    st.session_state["flash"] = message
    st.rerun()


# ---------- Page setup ----------
st.set_page_config(page_title="CampusGuide", page_icon="🎓", layout="wide")
db.init_db()  # creates the tables the first time the app runs

with st.sidebar:
    st.header("Settings")
    if get_groq_key():
        st.success("Groq key found. AI features are ready.")
    else:
        st.warning("No GROQ_API_KEY set. AI features stay off until you add one.")
    st.caption(f"Groq model: {GROQ_MODEL}")

st.title("🎓 CampusGuide")
st.header("Academic Tracker")

# Show a message saved by flash() before the last refresh.
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

# ---------- 1. Add a new item ----------
with st.expander("➕ Add a new item", expanded=True):
    with st.form("add_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        new_type = col1.selectbox("Type", db.ITEM_TYPES)
        new_title = col1.text_input("Title", placeholder="e.g. Chapter 4 quiz")
        new_subject = col2.text_input("Subject", placeholder="e.g. Math")
        new_date = col2.date_input("Deadline date")
        new_time = col2.time_input("Deadline time")
        add_clicked = st.form_submit_button("Save item")

    if add_clicked:
        try:
            db.add_item(new_type, new_title, new_subject, combine_date_time(new_date, new_time))
            flash("Item saved.")
        except ValueError as error:
            st.error(str(error))  # show the problem and keep the rest of the page working

# ---------- 2. Show all items with color labels ----------
st.subheader("Your items")
items = utils.enrich_items(db.list_items())

if not items:
    st.info("No items yet. Add your first quiz, assignment, project, or presentation above.")
else:
    table_rows = [
        {
            "ID": item["id"],
            "Type": item["item_type"],
            "Title": item["title"],
            "Subject": item["subject"],
            "Deadline": item["deadline_text"],
            "Time left": item["time_left"],
            "Status": item["status"],
            "Urgency": item["urgency"],
        }
        for item in items
    ]
    df = pd.DataFrame(table_rows)

    # Color each whole row by its urgency (red, orange, yellow, green, grey).
    def color_rows(row):
        color = utils.get_color(row["Urgency"])
        return [f"background-color: {color}; color: black"] * len(row)

    st.dataframe(df.style.apply(color_rows, axis=1), hide_index=True)

    # ---------- 3. Edit, mark done, or delete one item ----------
    st.subheader("Edit, finish, or delete")
    options = {f"#{i['id']} - {i['title']} ({i['item_type']})": i for i in items}
    choice = st.selectbox("Choose an item", list(options.keys()))
    selected = options[choice]
    sel_date, sel_time = split_deadline(selected["deadline"])

    with st.form("edit_form"):
        col1, col2 = st.columns(2)
        edit_type = col1.selectbox(
            "Type", db.ITEM_TYPES, index=db.ITEM_TYPES.index(selected["item_type"])
        )
        edit_title = col1.text_input("Title", value=selected["title"])
        edit_status = col1.selectbox(
            "Status", db.ITEM_STATUSES, index=db.ITEM_STATUSES.index(selected["status"])
        )
        edit_subject = col2.text_input("Subject", value=selected["subject"])
        edit_date = col2.date_input("Deadline date", value=sel_date)
        edit_time = col2.time_input("Deadline time", value=sel_time)
        save_clicked = st.form_submit_button("Save changes")

    if save_clicked:
        try:
            db.update_item(
                selected["id"], edit_type, edit_title, edit_subject,
                combine_date_time(edit_date, edit_time), edit_status,
            )
            flash("Changes saved.")
        except ValueError as error:
            st.error(str(error))

    col_done, col_delete = st.columns(2)
    if col_done.button("✅ Mark as done", use_container_width=True):
        db.set_item_status(selected["id"], "Done")
        flash(f"'{selected['title']}' marked as done.")

    confirm_delete = col_delete.checkbox("I want to delete this item")
    if col_delete.button("🗑️ Delete item", use_container_width=True, disabled=not confirm_delete):
        db.delete_item(selected["id"])
        flash(f"'{selected['title']}' deleted.")
