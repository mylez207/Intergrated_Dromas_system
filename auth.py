import streamlit as st

VALID_USERNAME = "MAGOGO"
VALID_PASSWORD = "magogo@2026"

def hide_sidebar_nav():
    """Hides the auto-generated page list in the sidebar. Use this ONLY on the
    login screen itself (inside app.py) - never inside require_login(), or a
    blocked page becomes a dead end with no way back."""
    st.markdown("""
    <style>
    [data-testid="stSidebarNav"] { display: none !important; }
    </style>
    """, unsafe_allow_html=True)

def require_login():
    """Call this at the top of every page in pages/ to block direct access
    when the user hasn't logged in via app.py."""
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        st.warning("🔒 Please log in from the main page first.")
        st.page_link("app.py", label="🔑 Go to Login", icon="🔑")
        st.stop()