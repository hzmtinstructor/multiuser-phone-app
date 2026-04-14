import streamlit as st
import pandas as pd
from datetime import datetime
from io import StringIO
from supabase import create_client

# -------------------------
# CONFIG
# -------------------------
SUPABASE_URL = "YOUR_URL"
SUPABASE_KEY = "YOUR_KEY"
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

CHECKLIST_ITEMS = [
    "Set up to Allison","Packet Made","Packet Completed","Packet Delivered",
    "OSFM Portal","Notifications","Packet Picked Up","Test Graded",
    "Completed Class to Allison","OSFM Report Confirmed","Class Visitation"
]

STATUS_OPTIONS = ["Not Started", "Complete", "Not Applicable"]

# -------------------------
# AUTH
# -------------------------
st.title("🔥 Class Dashboard")

menu = ["Login", "Sign Up"]
choice = st.sidebar.selectbox("Menu", menu)

if choice == "Sign Up":
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Create Account"):
        supabase.auth.sign_up({"email": email, "password": password})
        st.success("Account created")

if choice == "Login":
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        user = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        st.session_state.user = user

# -------------------------
# MAIN APP
# -------------------------
if "user" in st.session_state:

    user = st.session_state.user
    user_id = user.user.id
    email = user.user.email

    # 👇 DEFINE ADMIN USERS HERE
    ADMIN_USERS = ["your@email.com"]

    is_admin = email in ADMIN_USERS

    st.success(f"Logged in as {email}")

    # -------------------------
    # LOAD DATA
    # -------------------------
    if is_admin:
        response = supabase.table("classes").select("*").execute()
    else:
        response = supabase.table("classes").select("*").eq("user_id", user_id).execute()

    classes_data = {row["id"]: row for row in response.data}

    # -------------------------
    # SEARCH
    # -------------------------
    search = st.text_input("🔍 Search").lower()

    # -------------------------
    # EXPORT CSV
    # -------------------------
    def generate_csv():
        rows = []
        for row in classes_data.values():
            data = row["data"]
            rows.append({"Class Name": row["class_name"], **data})
        df = pd.DataFrame(rows)
        output = StringIO()
        df.to_csv(output, index=False)
        return output.getvalue()

    st.download_button("⬇️ Download CSV", generate_csv(), "report.csv")

    # -------------------------
    # IMPORT CSV
    # -------------------------
    uploaded = st.file_uploader("📤 Upload CSV", type=["csv"])
    if uploaded:
        df = pd.read_csv(uploaded)
        for _, r in df.iterrows():
            supabase.table("classes").insert({
                "user_id": user_id,
                "class_name": r["Class Name"],
                "data": r.to_dict()
            }).execute()
        st.success("Imported")
        st.rerun()

    # -------------------------
    # ADD CLASS
    # -------------------------
    with st.expander("➕ Add Class", expanded=False):

        name = st.text_input("Class Name")
        course = st.text_input("Course Code")
        instructor = st.text_input("Instructor")

        c1, c2 = st.columns(2)
        start = c1.date_input("Start Date")
        end = c2.date_input("End Date")

        location = st.text_input("Location")

        checklist = {}
        for item in CHECKLIST_ITEMS:
            checklist[item] = st.selectbox(item, STATUS_OPTIONS, key=f"new_{item}")

        if st.button("💾 Save Class"):
            data = {
                "course_code": course,
                "instructor": instructor,
                "start_date": str(start),
                "end_date": str(end),
                "location": location,
                **checklist
            }

            supabase.table("classes").insert({
                "user_id": user_id,
                "class_name": name,
                "data": data
            }).execute()

            st.success("Saved")
            st.rerun()

    # -------------------------
    # DISPLAY + EDIT + DELETE
    # -------------------------
    st.subheader("📋 Classes")

    for row_id, row in classes_data.items():

        cls = row["class_name"]
        data = row["data"]

        if search and search not in cls.lower():
            continue

        completed = sum(
            1 for item in CHECKLIST_ITEMS
            if data.get(item) in ["Complete", "Not Applicable"]
        )

        pct = completed / len(CHECKLIST_ITEMS)

        with st.expander(f"{cls} ({completed}/{len(CHECKLIST_ITEMS)})"):

            st.progress(pct)

            # EDIT FIELDS
            new_name = st.text_input("Class Name", cls, key=f"name_{row_id}")
            new_course = st.text_input("Course Code", data.get("course_code",""), key=f"course_{row_id}")
            new_inst = st.text_input("Instructor", data.get("instructor",""), key=f"inst_{row_id}")

            c1, c2 = st.columns(2)
            new_start = c1.text_input("Start Date", data.get("start_date",""), key=f"start_{row_id}")
            new_end = c2.text_input("End Date", data.get("end_date",""), key=f"end_{row_id}")

            new_loc = st.text_input("Location", data.get("location",""), key=f"loc_{row_id}")

            updated_checklist = {}
            for item in CHECKLIST_ITEMS:
                updated_checklist[item] = st.selectbox(
                    item,
                    STATUS_OPTIONS,
                    index=STATUS_OPTIONS.index(data.get(item, "Not Started")),
                    key=f"{row_id}_{item}"
                )

            col1, col2 = st.columns(2)

            # SAVE EDIT
            if col1.button("💾 Update", key=f"update_{row_id}"):

                updated_data = {
                    "course_code": new_course,
                    "instructor": new_inst,
                    "start_date": new_start,
                    "end_date": new_end,
                    "location": new_loc,
                    **updated_checklist
                }

                supabase.table("classes").update({
                    "class_name": new_name,
                    "data": updated_data
                }).eq("id", row_id).execute()

                st.success("Updated")
                st.rerun()

            # DELETE
            if col2.button("🗑️ Delete", key=f"delete_{row_id}"):

                supabase.table("classes").delete().eq("id", row_id).execute()

                st.warning("Deleted")
                st.rerun()
