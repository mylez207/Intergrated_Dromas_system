import streamlit as st
import pandas as pd
import os
from io import BytesIO
from fpdf import FPDF

from auth import require_login
require_login()

st.set_page_config(page_title="Download Results", page_icon="📄", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #EAF3FB; }
[data-testid="stSidebar"] { background-color: #D6E9F8; }
h1, h2, h3 { color: #1B4965; }
.stButton > button[kind="primary"] { background-color: #2E75B6; border-color: #2E75B6; }
.stButton > button[kind="primary"]:hover { background-color: #1B4965; border-color: #1B4965; }
</style>
""", unsafe_allow_html=True)

st.title("📄 Download Predicted Results")

DATA_FILE = "data/road_data.csv"

if not os.path.exists(DATA_FILE):
    st.info("No predictions saved yet. Go to the Main page to predict and save some results first.")
    st.stop()

df = pd.read_csv(DATA_FILE)

if len(df) == 0:
    st.info("No predictions saved yet. Go to the Main page to predict and save some results first.")
    st.stop()

st.subheader(f"All Predicted Results ({len(df)} records)")

# ── Filters ────────────────────────────────────────────────────────────────────
col1, col2 = st.columns(2)
with col1:
    division_filter = st.multiselect("Filter by Division", options=sorted(df["division"].dropna().unique()))
with col2:
    condition_filter = st.multiselect("Filter by Condition", options=sorted(df["condition"].dropna().unique()))

filtered = df.copy()
if division_filter:
    filtered = filtered[filtered["division"].isin(division_filter)]
if condition_filter:
    filtered = filtered[filtered["condition"].isin(condition_filter)]

st.dataframe(filtered, use_container_width=True)

st.markdown("---")
st.subheader("Export")

col_csv, col_xlsx, col_pdf = st.columns(3)

# CSV
with col_csv:
    st.download_button(
        "⬇️ Download CSV",
        data=filtered.to_csv(index=False),
        file_name="dromas_predictions.csv",
        mime="text/csv",
        use_container_width=True
    )

# Excel
with col_xlsx:
    excel_buffer = BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        filtered.to_excel(writer, index=False, sheet_name="Predictions")
    st.download_button(
        "⬇️ Download Excel",
        data=excel_buffer.getvalue(),
        file_name="dromas_predictions.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )

# PDF
def build_pdf(data: pd.DataFrame) -> bytes:
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "DROMAS - Road Reserve Performance Report", ln=True, align="C")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 8, f"Total records: {len(data)}", ln=True)
    pdf.ln(2)

    cols = ["road_id", "road_name", "division", "performance_score", "condition", "date_assessed"]
    cols = [c for c in cols if c in data.columns]
    col_width = (pdf.w - 20) / len(cols)

    pdf.set_font("Helvetica", "B", 8)
    for c in cols:
        pdf.cell(col_width, 8, str(c), border=1)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    for _, row in data.iterrows():
        for c in cols:
            pdf.cell(col_width, 7, str(row[c])[:25], border=1)
        pdf.ln()

    return bytes(pdf.output(dest="S"))

with col_pdf:
    pdf_bytes = build_pdf(filtered)
    st.download_button(
        "⬇️ Download PDF",
        data=pdf_bytes,
        file_name="dromas_predictions.pdf",
        mime="application/pdf",
        use_container_width=True
    )