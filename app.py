import streamlit as st
import pandas as pd
import os

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="DROMAS - Road Reserve Management",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Professional light-blue theme ─────────────────────────────────────────────
st.markdown("""
<style>
.stApp {
    background-color: #EAF3FB;
}
[data-testid="stSidebar"] {
    background-color: #D6E9F8;
}
h1, h2, h3 {
    color: #1B4965;
}
.stButton > button[kind="primary"] {
    background-color: #2E75B6;
    border-color: #2E75B6;
}
.stButton > button[kind="primary"]:hover {
    background-color: #1B4965;
    border-color: #1B4965;
}
</style>
""", unsafe_allow_html=True)

# ── Simple login gate ──────────────────────────────────────────────────────────
VALID_USERNAME = "MAGOGO"
VALID_PASSWORD = "magogo@2026"

def check_login():
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if st.session_state.logged_in:
        return True

    st.title("🛣️ DROMAS Login")
    st.markdown("Please sign in to access the Road Reserve Management System.")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

        if submitted:
            if username == VALID_USERNAME and password == VALID_PASSWORD:
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("❌ Incorrect username or password.")

    return False

if not check_login():
    st.stop()

# ── Logout button in sidebar ──────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"👤 Logged in as **{VALID_USERNAME}**")
    if st.button("Log out"):
        st.session_state.logged_in = False
        st.rerun()

# ── Auto-create data file if missing ─────────────────────────────────────────
DATA_FILE = "data/road_data.csv"
os.makedirs("data", exist_ok=True)

if not os.path.exists(DATA_FILE):
    df = pd.DataFrame(columns=[
        "road_id", "road_name", "division", "road_type", "length_km",
        "DCSR", "VER", "SDOF", "CBS", "TRBD", "URAR", "SRD", "RFD",
        "performance_score", "condition", "date_assessed", "assessed_by"
    ])
    df.to_csv(DATA_FILE, index=False)

# ── Homepage content ──────────────────────────────────────────────────────────
st.title("🛣️ DROMAS Road Reserve Maintenance Management System")
st.subheader("Morogoro District Council — TARURA")
st.markdown("---")

df = pd.read_csv(DATA_FILE)
col1, col2 = st.columns(2)
with col1:
    st.metric("Total Roads Assessed", len(df))
with col2:
    avg_score = round(df["performance_score"].mean(), 1) if len(df) > 0 else 0
    st.metric("Avg Performance Index", avg_score, delta="out of 100")

st.markdown("---")
st.markdown("""
### 📌 How to Use This System
| Page | Purpose |
|------|---------|
| 🔮 Main | Enter factor scores manually, or upload a CSV of new field data, to get performance predictions |
| 📄 Download | View all saved predictions and export them as CSV, Excel, or PDF |
""")

st.info("👈 Use the sidebar to go to the Main page and start predicting")