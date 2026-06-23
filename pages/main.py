import streamlit as st
import pickle
import pandas as pd
import os
from datetime import date

from auth import require_login
require_login()

st.set_page_config(page_title="Main - Prediction", page_icon="🔮", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #EAF3FB; }
[data-testid="stSidebar"] { background-color: #D6E9F8; }
h1, h2, h3 { color: #1B4965; }
.stButton > button[kind="primary"] { background-color: #2E75B6; border-color: #2E75B6; }
.stButton > button[kind="primary"]:hover { background-color: #1B4965; border-color: #1B4965; }
</style>
""", unsafe_allow_html=True)

st.title("🔮 Road Reserve Performance Prediction")

DATA_FILE = "data/road_data.csv"
os.makedirs("data", exist_ok=True)
SCALE_MIN, SCALE_MAX = 1, 5

# ── Load model pipeline ────────────────────────────────────────────────────────
@st.cache_resource
def load_model():
    with open("model.pkl", "rb") as f:
        return pickle.load(f)

try:
    pipeline = load_model()
except FileNotFoundError:
    st.error("❌ model.pkl not found. Please place your trained model in the project root.")
    st.stop()

sig_vars = pipeline["sig_vars"]
coefficients = pipeline["coefficients"]
intercept = pipeline["intercept"]

VAR_LABELS = {
    "DCSR": "DCSR — Drainage Condition & Surface Rating",
    "VER":  "VER — Vegetation & Erosion Rating",
    "SDOF": "SDOF — Structural Damage & Overall Functionality",
    "CBS":  "CBS — Carriageway/Base Structural Score",
    "TRBD": "TRBD — Traffic & Road Base Deterioration",
    "URAR": "URAR — Urban/Rural Access Rating",
    "SRD":  "SRD — Surface Roughness & Defects",
    "RFD":  "RFD — Reserve/Right-of-Way Functional Damage",
}

ALL_COLUMNS = (["road_id", "road_name", "division", "road_type", "length_km"]
               + sig_vars
               + ["performance_score", "condition", "date_assessed", "assessed_by"])

def load_data():
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        for col in ALL_COLUMNS:
            if col not in df.columns:
                df[col] = None
        return df[ALL_COLUMNS]
    df = pd.DataFrame(columns=ALL_COLUMNS)
    df.to_csv(DATA_FILE, index=False)
    return df

def predict_score(values: dict) -> float:
    raw = intercept + sum(coefficients[v] * values[v] for v in sig_vars)
    return max(0, min(100, round(raw, 1)))

def score_to_condition(score):
    if score >= 70:   return "Good",     "#2ecc71"
    elif score >= 50: return "Fair",     "#f39c12"
    elif score >= 30: return "Poor",     "#e67e22"
    else:             return "Critical", "#e74c3c"

# ── Recommended actions by overall performance band ───────────────────────────
BAND_RECOMMENDATIONS = {
    "Good": "✅ Road reserve is in good condition. Continue routine monitoring and scheduled maintenance — no urgent intervention needed.",
    "Fair": "🟡 Road reserve is functioning adequately but showing early signs of decline. Schedule preventive maintenance within the next quarter to avoid further deterioration.",
    "Poor": "🟠 Road reserve condition is below acceptable standard. Plan corrective maintenance within 1 month, prioritizing the lowest-scoring factors below.",
    "Critical": "🔴 Road reserve is in critical condition. Urgent intervention required within 2 weeks — risk of further structural or functional failure if left unaddressed.",
}

tab1, tab2 = st.tabs(["📝 Manual Entry", "📤 Upload Field Data"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Manual entry: pure model demo, just factor scores → prediction
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader(f"Factor Scores ({SCALE_MIN}–{SCALE_MAX} Likert scale)")
    st.caption(f"{SCALE_MIN} = Very Poor, {SCALE_MAX} = Excellent")

    inputs = {}
    n_cols = 4
    for row_start in range(0, len(sig_vars), n_cols):
        row_vars = sig_vars[row_start:row_start + n_cols]
        cols = st.columns(len(row_vars))
        for col, var in zip(cols, row_vars):
            full_name = VAR_LABELS.get(var, var).split("—")[-1].strip()
            with col:
                st.markdown(
                    f"<div style='font-weight:700;color:#1B4965;font-size:1rem;'>{var}</div>"
                    f"<div style='font-size:0.72rem;color:#5A7A93;margin-bottom:6px;line-height:1.2;'>{full_name}</div>",
                    unsafe_allow_html=True
                )
                inputs[var] = st.slider("", SCALE_MIN, SCALE_MAX, value=3, key=f"manual_{var}",
                                         label_visibility="collapsed")

    predict_btn = st.button("🔍 Predict Performance", type="primary", use_container_width=True)

    if predict_btn:
        score = predict_score(inputs)
        condition, color = score_to_condition(score)

        st.markdown("---")
        col_result, col_recs = st.columns([1, 1])

        with col_result:
            st.markdown(f"""
            <div style="background:{color}22; border-left:6px solid {color};
                        border-radius:8px; padding:20px;">
                <h2 style="color:{color}; margin:0;">Performance Index: {score}/100</h2>
                <h3 style="color:{color}; margin:4px 0;">Condition: {condition}</h3>
            </div>
            """, unsafe_allow_html=True)

            with st.expander("See calculation breakdown"):
                st.write(f"Intercept: {intercept}")
                for v in sig_vars:
                    st.write(f"+ {coefficients[v]} × {v} ({inputs[v]}) = {coefficients[v] * inputs[v]:.4f}")

        with col_recs:
            st.subheader("📋 Recommended Actions")
            st.info(BAND_RECOMMENDATIONS[condition])

            factor_recs = []
            for var in sig_vars:
                val = inputs[var]
                full = VAR_LABELS.get(var, var).split("—")[-1].strip()
                if val <= 2:
                    factor_recs.append(f"🔴 **{var} — {full}**: Critical ({val}/{SCALE_MAX}). Urgent action within 2 weeks.")
                elif val == 3:
                    factor_recs.append(f"🟠 **{var} — {full}**: Below target ({val}/{SCALE_MAX}). Address within 1 month.")
                elif val == 4:
                    factor_recs.append(f"🟡 **{var} — {full}**: Acceptable ({val}/{SCALE_MAX}). Monitor at next routine inspection.")

            if factor_recs:
                for r in factor_recs:
                    st.warning(r)
            else:
                st.success("✅ All individual factors score 5/5 — no specific action needed.")

        st.session_state["last_prediction"] = {**inputs, "performance_score": score, "condition": condition}

    if "last_prediction" in st.session_state:
        with st.expander("💾 Save this result to the system (optional)"):
            road_name = st.text_input("Road Name / ID (optional)", key="save_road_name")
            if st.button("Save", key="save_manual_btn"):
                df = load_data()
                row = st.session_state["last_prediction"].copy()
                row["road_id"] = f"RD{len(df)+1:04d}"
                row["road_name"] = road_name if road_name else f"Unnamed-{row['road_id']}"
                row["division"] = None
                row["road_type"] = None
                row["length_km"] = None
                row["date_assessed"] = str(date.today())
                row["assessed_by"] = None
                df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
                df.to_csv(DATA_FILE, index=False)
                st.success(f"✅ Saved as {row['road_id']}. View it on the Download page.")
                del st.session_state["last_prediction"]

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Upload field data CSV, batch predict
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("Upload New Field Data")
    st.caption(f"CSV must include these factor columns: {', '.join(sig_vars)} (each scored {SCALE_MIN}–{SCALE_MAX}). "
               f"Optional columns: road_name, division, road_type, length_km, assessed_by.")

    uploaded = st.file_uploader("Choose a CSV file", type=["csv"], key="batch_upload")

    if uploaded is not None:
        new_data = pd.read_csv(uploaded)

        missing = [v for v in sig_vars if v not in new_data.columns]
        if missing:
            st.error(f"❌ This file is missing required factor columns: {', '.join(missing)}. Cannot predict.")
        else:
            st.markdown("**Preview:**")
            st.dataframe(new_data.head(10), use_container_width=True)

            if st.button("🔍 Run Predictions on This File", type="primary", use_container_width=True):
                results = new_data.copy()
                results["performance_score"] = results.apply(
                    lambda r: predict_score({v: r[v] for v in sig_vars}), axis=1
                )
                results["condition"] = results["performance_score"].apply(lambda s: score_to_condition(s)[0])

                st.success(f"✅ Predicted {len(results)} records.")
                st.dataframe(results, use_container_width=True)
                st.session_state["batch_results"] = results

    if "batch_results" in st.session_state:
        if st.button("💾 Save All Predictions to System", use_container_width=True):
            df = load_data()
            results = st.session_state["batch_results"].copy()

            for col in ALL_COLUMNS:
                if col not in results.columns:
                    results[col] = None
            if results["road_id"].isna().all():
                results["road_id"] = [f"RD{len(df)+i+1:04d}" for i in range(len(results))]
            if results["date_assessed"].isna().all():
                results["date_assessed"] = str(date.today())

            df = pd.concat([df, results[ALL_COLUMNS]], ignore_index=True)
            df.to_csv(DATA_FILE, index=False)
            st.success(f"✅ Saved {len(results)} records. View them on the Download page.")
            del st.session_state["batch_results"]