import streamlit as st
import pandas as pd
from datetime import datetime
import io
import json
import os
import base64

# Custom Exceptions for Operational Guardrails
class AuditValidationError(Exception):
    pass

# --- LOCAL ASSET HELPER (AUTO-DETECTS .JPG, .JPEG, OR .PNG) ---
def find_local_asset(base_name):
    for ext in ["jpg", "jpeg", "png"]:
        path = f"{base_name}.{ext}"
        if os.path.exists(path):
            mime = "image/png" if ext == "png" else "image/jpeg"
            with open(path, "rb") as img_file:
                encoded = base64.b64encode(img_file.read()).decode()
            return path, encoded, mime
    return None, None, None

# --- PERMANENT FILE DATABASE CHANNELS ---
DB_FILE_PATH = "audit_ledger_db.json"

def load_persistent_database():
    if not os.path.exists(DB_FILE_PATH):
        default_seed = [
            {"Audit Date": "2026-12-03", "Occupied Rooms": 34, "Occupancy Rate (%)": 70.8, "Total Revenue (GH₵)": 102000.0, "RevPAR (GH₵)": 2125.0, "Variance (GH₵)": 0.0, "Status": "Balanced"},
            {"Audit Date": "2026-12-04", "Occupied Rooms": 40, "Occupancy Rate (%)": 83.3, "Total Revenue (GH₵)": 120000.0, "RevPAR (GH₵)": 2500.0, "Variance (GH₵)": -50.0, "Status": "Shortage"},
            {"Audit Date": "2026-12-05", "Occupied Rooms": 45, "Occupancy Rate (%)": 93.8, "Total Revenue (GH₵)": 135000.0, "RevPAR (GH₵)": 2812.5, "Variance (GH₵)": 0.0, "Status": "Balanced"}
        ]
        with open(DB_FILE_PATH, "w", encoding="utf-8") as file:
            json.dump(default_seed, file, indent=4)
        return default_seed
    try:
        with open(DB_FILE_PATH, "r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError:
        return []

def save_to_persistent_database(data_array):
    with open(DB_FILE_PATH, "w", encoding="utf-8") as file:
        json.dump(data_array, file, indent=4)

if "audit_database" not in st.session_state:
    st.session_state.audit_database = load_persistent_database()

# --- LOAD LOCAL ASSETS ---
bg_path, bg_b64, bg_mime = find_local_asset("bg")
logo_path, logo_b64, logo_mime = find_local_asset("logo")

# --- PAGE CONFIG & BESPOKE ARCHITECTURAL CSS ---
st.set_page_config(
    page_title="Bigger Audits | Night Audit Command Center",
    page_icon=logo_path if logo_path else "🏛️",
    layout="wide"
)

if bg_b64:
    bg_css = f'background-image: linear-gradient(rgba(15, 17, 21, 0.84), rgba(15, 17, 21, 0.90)), url("data:{bg_mime};base64,{bg_b64}");'
else:
    bg_css = "background-color: #0F1115;"

st.markdown(f"""
<style>
[data-testid="stAppViewContainer"] {{
    {bg_css}
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
}}
[data-testid="stHeader"] {{
    background-color: rgba(0, 0, 0, 0);
}}
[data-testid="stSidebar"] {{
    background-color: rgba(24, 27, 34, 0.80);
    backdrop-filter: blur(14px);
    border-right: 1px solid rgba(224, 122, 95, 0.28);
}}
div[data-testid="stMetric"] {{
    background: rgba(24, 27, 34, 0.75);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(224, 122, 95, 0.35);
    padding: 18px 20px;
    border-radius: 12px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
}}
div[data-testid="stMetricValue"] {{
    color: #E07A5F !important;
    font-weight: 700;
    font-size: 1.85rem !important;
}}
.hero-banner {{
    background: linear-gradient(135deg, rgba(24, 27, 34, 0.84) 0%, rgba(15, 17, 21, 0.90) 100%);
    backdrop-filter: blur(12px);
    padding: 26px 32px;
    border-radius: 16px;
    margin-bottom: 24px;
    border: 1px solid rgba(224, 122, 95, 0.42);
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
}}
.client-badge {{
    background: rgba(42, 157, 143, 0.16);
    border: 1px dashed rgba(42, 157, 143, 0.65);
    border-radius: 12px;
    padding: 14px;
    text-align: center;
}}
</style>
""", unsafe_allow_html=True)

# --- SIDEBAR: BRANDING, CLIENT LOGO UPLOAD & SHIFT INPUTS ---
with st.sidebar:
    if logo_path:
        st.image(logo_path, use_container_width=True)
    else:
        st.markdown("### 🏛️ BIGGER AUDITS")
    
    st.markdown("---")
    st.subheader("🏢 Client White-Label Setup")
    client_name = st.text_input("Property / Company Name", value="Executive Suites & Residences")
    client_logo_file = st.file_uploader("Upload Company Logo (PNG/JPG)", type=["png", "jpg", "jpeg"])
    
    st.markdown("---")
    st.subheader("⚙️ Live Shift Inputs")
    audit_date = st.date_input("Business Audit Operating Date", datetime.now())
    total_rooms = st.number_input("Total Property Inventory", value=50, step=1)
    oos_rooms = st.number_input("Out of Service (OOS) Rooms", value=2, step=1)
    vacant_rooms = st.number_input("Unsold / Vacant Rooms", value=8, step=1)
    standard_rate = st.number_input("Standard Room Rate (GH₵)", value=3000.0, step=100.0)
    
    st.markdown("---")
    st.subheader("💳 Transaction Splits")
    card_split = st.slider("Credit Card Split (%)", min_value=0, max_value=100, value=80)
    momo_split = st.slider("Mobile Money (MoMo) Split (%)", min_value=0, max_value=100 - card_split, value=15)
    physical_cash = st.number_input("Physical Cash Counted (GH₵)", value=2100.0, step=10.0)

# --- CO-BRANDED HERO HEADER ---
if client_logo_file is not None:
    c_bytes = client_logo_file.getvalue()
    c_b64 = base64.b64encode(c_bytes).decode()
    c_mime = client_logo_file.type
    client_logo_html = f'<div style="text-align: center;"><img src="data:{c_mime};base64,{c_b64}" style="max-height: 76px; max-width: 180px; border-radius: 8px; object-fit: contain;"/><div style="color: #2A9D8F; font-size: 11px; font-weight: 600; margin-top: 6px; letter-spacing: 1px;">PREPARED FOR {client_name.upper()}</div></div>'
else:
    client_logo_html = f'<div class="client-badge"><div style="color: #2A9D8F; font-size: 12px; font-weight: 700; letter-spacing: 1px;">CLIENT PARTNER SLOT</div><div style="color: #F1F5F9; font-size: 14px; font-weight: 600; margin-top: 4px;">{client_name}</div><div style="color: #94A3B8; font-size: 11px; margin-top: 2px;">Upload Company Logo in Sidebar</div></div>'

st.markdown(f"""
<div class="hero-banner">
<div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 20px;">
<div style="flex: 2; min-width: 260px;">
<span style="color: #E07A5F; letter-spacing: 2.5px; font-size: 12px; font-weight: 700;">POWERED BY BIGGER AUDITS • NIGHT OPERATIONS SUITE</span>
<h1 style="margin: 6px 0; color: #F8FAFC; font-size: 34px;">Night Audit Command Center</h1>
<p style="color: #CBD5E1; margin: 0; font-size: 15px;">Active Property: <strong style="color: #E07A5F;">{client_name}</strong> • Shift: 8:00 PM – 8:00 AM</p>
</div>
<div style="flex: 1; min-width: 200px; display: flex; justify-content: flex-end;">
{client_logo_html}
</div>
</div>
</div>
""", unsafe_allow_html=True)

# --- ENGINE CALCULATION & VALIDATION ---
try:
    if total_rooms <= 0 or standard_rate < 0 or physical_cash < 0:
        raise AuditValidationError("Inventory and financial inputs must be positive numbers.")
    if (oos_rooms + vacant_rooms) > total_rooms:
        raise AuditValidationError("Combined OOS and Vacant rooms cannot exceed total inventory.")
        
    available_rooms = total_rooms - oos_rooms
    occupied_rooms = available_rooms - vacant_rooms
    occupancy_rate = (occupied_rooms / available_rooms) * 100 if available_rooms > 0 else 0
    
    cash_split = 100 - card_split - momo_split
    total_expected_revenue = occupied_rooms * standard_rate 
    revpar = total_expected_revenue / available_rooms if available_rooms > 0 else 0
    
    expected_cash = total_expected_revenue * (cash_split / 100)
    variance = physical_cash - expected_cash
    status_flag = "Balanced" if variance == 0 else ("Overage" if variance > 0 else "Shortage")

    st.subheader("📊 Real-Time Shift Telemetry")
    row1_col1, row1_col2 = st.columns(2)
    row1_col1.metric("Occupancy Rate", f"{occupancy_rate:.1f}%", f"{occupied_rooms} / {available_rooms} Rooms")
    row1_col2.metric("Gross Room Revenue", f"GH₵ {total_expected_revenue:,.2f}")

    row2_col1, row2_col2 = st.columns(2)
    row2_col1.metric("RevPAR Yield", f"GH₵ {revpar:,.2f}")
    row2_col2.metric("Expected Drawer Cash", f"GH₵ {expected_cash:,.2f}", f"{cash_split}% Share")

    rec_col1, rec_col2 = st.columns([2, 1])
    with rec_col1:
        if variance == 0:
            st.success("✅ **Ledger Balanced Perfectly.** Safe to trigger overnight system day rollover.")
        elif variance > 0:
            st.warning(f"⚠️ **Cash Overage Detected:** Drawer holds **+GH₵ {abs(variance):,.2f}** above system logs.")
        else:
            st.error(f"🚨 **Cash Shortage Detected:** Drawer is **-GH₵ {abs(variance):,.2f}** short. Verify physical receipts.")
            
    with rec_col2:
        if st.button("🚀 Commit Shift to Master Ledger", use_container_width=True):
            if any(entry["Audit Date"] == str(audit_date) for entry in st.session_state.audit_database):
                st.error(f"❌ Date {audit_date} is already logged!")
            else:
                new_log_payload = {
                    "Audit Date": str(audit_date),
                    "Occupied Rooms": int(occupied_rooms),
                    "Occupancy Rate (%)": round(float(occupancy_rate), 1),
                    "Total Revenue (GH₵)": float(total_expected_revenue),
                    "RevPAR (GH₵)": round(float(revpar), 2),
                    "Variance (GH₵)": float(variance),
                    "Status": status_flag
                }
                st.session_state.audit_database.append(new_log_payload)
                save_to_persistent_database(st.session_state.audit_database)
                st.success(f"📦 Committed {audit_date}!")

    st.markdown("#### 💳 Payment Channel Distribution")
    split_df = pd.DataFrame({
        "Channel": ["Credit Card", "Mobile Money (MoMo)", "Physical Cash"],
        "Amount (GH₵)": [
            total_expected_revenue * (card_split / 100),
            total_expected_revenue * (momo_split / 100),
            expected_cash
        ]
    })
    st.bar_chart(split_df.set_index("Channel"), color="#E07A5F", height=320, use_container_width=True)

except AuditValidationError as validation_err:
    st.error(f"💥 **Validation Guard Triggered:** {validation_err}")

# --- HISTORICAL CHARTS & DATABASE ---
df = pd.DataFrame(st.session_state.audit_database).sort_values(by="Audit Date")

st.markdown("---")
st.subheader("📈 Multi-Day Performance Curves")
chart_col1, chart_col2 = st.columns(2)
with chart_col1:
    st.caption("Gross Revenue Trajectory (GH₵)")
    st.area_chart(data=df, x="Audit Date", y="Total Revenue (GH₵)", color="#E07A5F", height=340, use_container_width=True)
with chart_col2:
    st.caption("Property Occupancy Rate (%)")
    st.line_chart(data=df, x="Audit Date", y="Occupancy Rate (%)", color="#2A9D8F", height=340, use_container_width=True)

st.markdown("---")
io_col1, io_col2 = st.columns([4, 1])
with io_col1:
    st.subheader("🗄️ Master Ledger Repository")
with io_col2:
    csv_buffer = io.BytesIO()
    df.to_csv(csv_buffer, index=False, encoding='utf-8')
    csv_buffer.seek(0)
    st.download_button(
        label="📥 Export CSV Report",
        data=csv_buffer,
        file_name=f"night_audit_ledger_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        use_container_width=True
    )

st.dataframe(df, use_container_width=True, hide_index=True)

# --- BESPOKE ENTERPRISE COPYRIGHT FOOTER ---
current_year = datetime.now().year
st.markdown(f"""
<div style="
    margin-top: 48px;
    padding: 20px 24px;
    border-top: 1px solid rgba(224, 122, 95, 0.30);
    background: rgba(24, 27, 34, 0.65);
    backdrop-filter: blur(10px);
    border-radius: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    font-size: 13px;
    color: #94A3B8;
">
    <div>
        <strong style="color: #E07A5F;">BIGGER AUDITS™</strong> &nbsp;•&nbsp; Automated Hospitality & Infrastructure Telemetry
    </div>
    <div>
        © {current_year} <strong style="color: #F1F5F9;">Bigger Audits</strong>. All Rights Reserved.
    </div>
    <div style="color: #2A9D8F; font-weight: 600;">
        Engineered by BIGGER • v1.0
    </div>
</div>
""", unsafe_allow_html=True)