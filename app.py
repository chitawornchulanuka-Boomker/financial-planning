# -*- coding: utf-8 -*-
"""
COSMIC WEALTH COMMAND - GLASS-HUD RETIREMENT PLANNER & 5+1 CLOUD POCKETS
Developed with Python, Streamlit, Pandas, and Plotly
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
import base64
import json
import requests
import threading
import urllib.parse

# Set page config for wide HUD view
st.set_page_config(
    page_title="COSMIC WEALTH COMMAND // STREAMLIT HUD",
    page_icon="🎛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# PROMPTPAY EMVCO DYNAMIC QR GENERATOR
# ==========================================
def generate_promptpay_qr_url(target, amount=None):
    if not target:
        target = "0812345678"
    target = str(target).replace("-", "").replace(" ", "").strip()
    if len(target) == 10 and target.startswith("0"):
        formatted_target = "0066" + target[1:]
        target_type = "01"
    elif len(target) == 13:
        formatted_target = target
        target_type = "02"
    else:
        formatted_target = target
        target_type = "01"
        
    aid = "A000000677010111"
    subtag_aid = f"00{len(aid):02d}{aid}"
    subtag_target = f"{target_type}{len(formatted_target):02d}{formatted_target}"
    tag29_value = subtag_aid + subtag_target
    tag29 = f"29{len(tag29_value):02d}{tag29_value}"
    
    tag00 = "000201"
    tag01 = "010212" if amount is not None and amount > 0 else "010211"
    tag58 = "5802TH"
    tag53 = "5303764"
    
    tag54 = ""
    if amount is not None and amount > 0:
        amt_str = f"{amount:.2f}"
        tag54 = f"54{len(amt_str):02d}{amt_str}"
        
    data_to_crc = tag00 + tag01 + tag29 + tag58 + tag53 + tag54 + "6304"
    
    crc = 0xFFFF
    for ch in data_to_crc.encode("utf-8"):
        crc ^= (ch << 8)
        for _ in range(8):
            if (crc & 0x8000):
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    crc_hex = f"{crc:04X}"
    payload = data_to_crc + crc_hex
    
    return f"https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=8&data={urllib.parse.quote(payload)}"

# ==========================================
# DEFAULT DATA DEFINITIONS (TIMELINE STARTS AUGUST 26)
# ==========================================
default_freelance = [
    {"Job Name": "Freelance Design", "Expected Amount (฿)": 4000.0, "Volatility Risk (%)": 50.0},
    {"Job Name": "OT Income", "Expected Amount (฿)": 0.0, "Volatility Risk (%)": 0.0}
]

default_liabilities = [
    {"Debt Name": "P.3 Kbnk Boss Fight", "Current Balance (฿)": 26000.0, "Interest Rate (% p.a.)": 16.0, "Normal Payment (฿)": 5000.0, "Start Month": 1, "Payoff Priority": 1},
    {"Debt Name": "P.4 Mom's Angel Investor", "Current Balance (฿)": 18000.0, "Interest Rate (% p.a.)": 0.0, "Normal Payment (฿)": 1330.0, "Start Month": 6, "Payoff Priority": 2},
    {"Debt Name": "Car Loan", "Current Balance (฿)": 448565.0, "Interest Rate (% p.a.)": 0.0, "Normal Payment (฿)": 4300.0, "Start Month": 1, "Payoff Priority": 3}
]

default_recipient_info = {
    "Fuel & Fortress": {"type": "พร้อมเพย์", "target": "0812345678"},
    "Daily Ammo": {"type": "พร้อมเพย์", "target": "0812345678"},
    "Emergency Parachute": {"type": "พร้อมเพย์", "target": "0812345678"},
    "Happiness Tank": {"type": "พร้อมเพย์", "target": "0812345678"},
    "P.3 Kbnk Boss Fight": {"type": "พร้อมเพย์", "target": "0812345678"},
    "P.4 Mom's Angel Investor": {"type": "พร้อมเพย์", "target": "0812345678"},
    "Car Loan": {"type": "พร้อมเพย์", "target": "0812345678"}
}

# Timeline shifted to start in August 2026 immediately
month_labels = [
    "Month 1 (ส.ค. 26)", "Month 2 (ก.ย. 26)", "Month 3 (ต.ค. 26)", "Month 4 (พ.ย. 26)", "Month 5 (ธ.ค. 26)", "Month 6 (ม.ค. 27)",
    "Month 7 (ก.พ. 27)", "Month 8 (มี.ค. 27)", "Month 9 (เม.ย. 27)", "Month 10 (พ.ค. 27)", "Month 11 (มิ.ย. 27)", "Month 12 (ก.ค. 27)",
    "Month 13 (ส.ค. 27)", "Month 14 (ก.ย. 27)", "Month 15 (ต.ค. 27)", "Month 16 (พ.ย. 27)", "Month 17 (ธ.ค. 27)", "Month 18 (ม.ค. 28)"
]

GITHUB_REPO = "chitawornchulanuka-Boomker/financial-planning"
FILE_PATH = "data.json"

def get_github_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }

def load_from_github(token):
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{FILE_PATH}"
        r = requests.get(url, headers=get_github_headers(token), timeout=5)
        if r.status_code == 200:
            data = r.json()
            content_b64 = data["content"]
            content_str = base64.b64decode(content_b64).decode("utf-8")
            return json.loads(content_str), data["sha"]
    except Exception:
        pass
    return None, None

def save_to_github(token, data_dict):
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{FILE_PATH}"
        _, existing_sha = load_from_github(token)
        content_bytes = json.dumps(data_dict, ensure_ascii=False, indent=2).encode("utf-8")
        content_b64 = base64.b64encode(content_bytes).decode("utf-8")
        payload = {
            "message": "Update financial records database [skip ci]",
            "content": content_b64
        }
        if existing_sha:
            payload["sha"] = existing_sha
        requests.put(url, headers=get_github_headers(token), json=payload, timeout=5)
    except Exception:
        pass

def get_secret(key):
    try:
        return st.secrets.get(key, None)
    except Exception:
        return None

def save_data_auto():
    token = get_secret("GITHUB_TOKEN")
    if token:
        backup_data = {
            "monthly_records": st.session_state.monthly_records,
            "freelance_list": st.session_state.freelance_list,
            "liabilities_list": st.session_state.liabilities_list,
            "annual_income_inputs": st.session_state.annual_income_inputs,
            "annual_expense_inputs": st.session_state.annual_expense_inputs,
            "annual_deduction_inputs": st.session_state.annual_deduction_inputs,
            "recipient_info": st.session_state.recipient_info
        }
        thread = threading.Thread(target=save_to_github, args=(token, backup_data))
        thread.start()

# ==========================================
# DEFAULT ANNUAL PLAN DATA DEFINITIONS
# ==========================================
default_annual_income = {
    "40(1)": {"val": 324000.0, "deduct_type": "เหมา", "actual_exp": 0.0},
    "40(2)": {"val": 48000.0, "deduct_type": "เหมา", "actual_exp": 0.0},
    "40(3)": {"val": 0.0, "deduct_type": "เหมา", "actual_exp": 0.0},
    "40(4)": {"val": 0.0, "deduct_type": "เหมา", "actual_exp": 0.0},
    "40(5)": {"val": 0.0, "deduct_type": "เหมา", "actual_exp": 0.0},
    "40(6)": {"val": 0.0, "deduct_type": "เหมา", "actual_exp": 0.0},
    "40(7)": {"val": 0.0, "deduct_type": "เหมา", "actual_exp": 0.0},
    "40(8)": {"val": 0.0, "deduct_type": "เหมา", "actual_exp": 0.0}
}
default_annual_expense = {
    "fixed": 164040.0,
    "variable": 208500.0,
    "debt_interest": 0.0
}
default_annual_deductions = {
    "social_security": 9000.0,
    "life_insurance": 0.0,
    "health_insurance": 0.0,
    "ssf": 0.0,
    "rmf": 0.0,
    "thaiesg": 0.0
}

# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================
token = get_secret("GITHUB_TOKEN")
if token and "github_loaded" not in st.session_state:
    loaded_data, _ = load_from_github(token)
    if loaded_data:
        st.session_state.monthly_records = loaded_data.get("monthly_records", {})
        st.session_state.freelance_list = loaded_data.get("freelance_list", default_freelance)
        st.session_state.liabilities_list = loaded_data.get("liabilities_list", default_liabilities)
        st.session_state.annual_income_inputs = loaded_data.get("annual_income_inputs", default_annual_income)
        st.session_state.annual_expense_inputs = loaded_data.get("annual_expense_inputs", default_annual_expense)
        st.session_state.annual_deduction_inputs = loaded_data.get("annual_deduction_inputs", default_annual_deductions)
        st.session_state.recipient_info = loaded_data.get("recipient_info", default_recipient_info)
    st.session_state.github_loaded = True

if "freelance_list" not in st.session_state:
    st.session_state.freelance_list = default_freelance

if "liabilities_list" not in st.session_state:
    st.session_state.liabilities_list = default_liabilities

if "recipient_info" not in st.session_state:
    st.session_state.recipient_info = default_recipient_info

if "monthly_records" not in st.session_state:
    st.session_state.monthly_records = {}

if "annual_income_inputs" not in st.session_state:
    st.session_state.annual_income_inputs = default_annual_income

if "annual_expense_inputs" not in st.session_state:
    st.session_state.annual_expense_inputs = default_annual_expense

if "annual_deduction_inputs" not in st.session_state:
    st.session_state.annual_deduction_inputs = default_annual_deductions

for label in month_labels:
    if label not in st.session_state.monthly_records:
        st.session_state.monthly_records[label] = {
            "checklist": {},
            "actual_payments": {}
        }

# Pre-populate Option A for Month 1 (ส.ค. 26) as selected by the user
m1_label = "Month 1 (ส.ค. 26)"
if m1_label in st.session_state.monthly_records:
    record = st.session_state.monthly_records[m1_label]
    if not record["actual_payments"]:
        # Pre-set checklist tasks to done
        record["checklist"]["p1_fortress"] = True
        record["checklist"]["p2_ammo"] = True
        record["checklist"]["debt_P.3 Kbnk Boss Fight"] = True
        record["checklist"]["free_OT Income"] = True
        record["checklist"]["free_Freelance Design"] = True
        record["checklist"]["p5_parachute"] = True
        record["checklist"]["p6_happiness"] = True
        
        # Override actual cash flow values based on Option A mathematics
        record["actual_payments"]["OT Income"] = 10000.0
        record["actual_payments"]["Emergency Parachute"] = 8180.0
        record["actual_payments"]["Happiness Tank"] = 1520.0

# ==========================================
# DIALOG MODALS FOR DATA EDITING (TAB 2)
# ==========================================
@st.dialog("📝 แก้ไขรายละเอียดรายรับเสริม")
def edit_freelance_dialog(idx, job):
    edit_name = st.text_input("ชื่องานเสริม/ฟรีแลนซ์", value=job['Job Name'])
    edit_amt = st.number_input("รายรับคาดหวัง (฿)", min_value=0.0, value=job['Expected Amount (฿)'], step=500.0)
    edit_risk = st.slider("ความเสี่ยงความผันผวน (%)", min_value=0, max_value=100, value=int(job['Volatility Risk (%)']), step=5)
    
    if st.button("💾 บันทึกการแก้ไข", use_container_width=True):
        if edit_name.strip():
            st.session_state.freelance_list[idx] = {
                "Job Name": edit_name,
                "Expected Amount (฿)": edit_amt,
                "Volatility Risk (%)": edit_risk
            }
            save_data_auto()
            st.rerun()
        else:
            st.error("กรุณาระบุชื่อภารกิจ")

@st.dialog("📝 แก้ไขรายละเอียดหนี้สิน")
def edit_debt_dialog(idx, debt):
    edit_debt_name = st.text_input("ชื่อหนี้สิน", value=debt['Debt Name'])
    edit_debt_bal = st.number_input("ยอดหนี้คงเหลือ (฿)", min_value=0.0, value=debt['Current Balance (฿)'], step=500.0)
    edit_debt_rate = st.number_input("อัตราดอกเบี้ยรายปี (%)", min_value=0.0, max_value=100.0, value=debt['Interest Rate (% p.a.)'], step=0.5)
    edit_debt_pmt = st.number_input("ยอดจ่ายปกติรายเดือน (฿)", min_value=0.0, value=debt['Normal Payment (฿)'], step=100.0)
    edit_debt_start = st.number_input("เดือนที่เริ่มชำระ (Month 1-18)", min_value=1, max_value=18, value=int(debt['Start Month']))
    edit_debt_priority = st.number_input("ลำดับความสำคัญในการชำระ (1 = โปะแรกสุด)", min_value=1, max_value=10, value=int(debt['Payoff Priority']))
    
    if st.button("💾 บันทึกการแก้ไข", use_container_width=True):
        if edit_debt_name.strip():
            st.session_state.liabilities_list[idx] = {
                "Debt Name": edit_debt_name,
                "Current Balance (฿)": edit_debt_bal,
                "Interest Rate (% p.a.)": edit_debt_rate,
                "Normal Payment (฿)": edit_debt_pmt,
                "Start Month": edit_debt_start,
                "Payoff Priority": edit_debt_priority
            }
            save_data_auto()
            st.rerun()
        else:
            st.error("กรุณาระบุชื่อหนี้สิน")

# ==========================================
# PREMIUM CLASSIC GLASS-HUD CSS OVERRIDES
# ==========================================
st.markdown("""
<style>
    /* Main Background & Text Color */
    .stApp {
        background-color: #0B0D11;
        color: #F1F5F9;
        font-family: 'Outfit', sans-serif;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: rgba(24, 27, 32, 0.9) !important;
        border-right: 1px solid rgba(34, 38, 47, 0.8) !important;
    }
    
    /* Glassmorphic card custom element */
    .glass-card {
        background: rgba(24, 27, 32, 0.55);
        border: 1px solid rgba(34, 38, 47, 0.6);
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.4);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        margin-bottom: 1.25rem;
    }
    
    .pocket-card {
        background: #13171F;
        border-radius: 12px;
        border: 1.5px solid rgba(255, 255, 255, 0.05);
        padding: 1.25rem;
        position: relative;
        font-family: 'Outfit', sans-serif;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5);
        transition: all 0.2s ease;
        margin-bottom: 1rem;
    }
    
    .pocket-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.7);
    }
    
    .pocket-border-green { border-color: rgba(57, 231, 137, 0.4); }
    .pocket-border-red { border-color: rgba(239, 68, 68, 0.4); }
    .pocket-border-pink { border-color: rgba(217, 70, 239, 0.4); }
    .pocket-border-magenta { border-color: rgba(236, 72, 153, 0.55); }
    
    .pocket-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.75rem;
    }
    
    .pocket-badge-id {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-weight: bold;
        font-size: 0.75rem;
    }
    
    .badge-p1 { background: rgba(57, 231, 137, 0.1); color: #39E789; border: 1px solid #39E789; }
    .badge-p2 { background: rgba(57, 231, 137, 0.1); color: #39E789; border: 1px solid #39E789; }
    .badge-p3 { background: rgba(239, 68, 68, 0.1); color: #EF4444; border: 1px solid #EF4444; }
    .badge-p4 { background: rgba(217, 70, 239, 0.1); color: #D946EF; border: 1px solid #D946EF; }
    .badge-p5 { background: rgba(57, 231, 137, 0.1); color: #39E789; border: 1px solid #39E789; }
    .badge-p6 { background: rgba(236, 72, 153, 0.1); color: #EC4899; border: 1px solid #EC4899; }
    
    .pocket-title-group {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .pocket-title {
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        font-size: 1rem;
        color: #F1F5F9;
    }
    
    .pocket-subtitle {
        font-size: 0.75rem;
        color: #64748B;
    }
    
    .pocket-amount {
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        font-size: 1.4rem;
    }
    
    .amount-green { color: #39E789; text-shadow: 0 0 10px rgba(57,231,137,0.3); }
    .amount-red { color: #EF4444; text-shadow: 0 0 10px rgba(239,68,68,0.3); }
    .amount-pink { color: #D946EF; text-shadow: 0 0 10px rgba(217,70,239,0.3); }
    .amount-magenta { color: #EC4899; text-shadow: 0 0 10px rgba(236,72,153,0.3); }
    
    .pocket-phase-tag {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        padding: 1px 6px;
        border-radius: 3px;
        margin-bottom: 0.5rem;
        display: inline-block;
    }
    .phase-tag-green { background: rgba(57, 231, 137, 0.08); color: #39E789; border: 1px solid rgba(57, 231, 137, 0.2); }
    .phase-tag-pink { background: rgba(217, 70, 239, 0.08); color: #D946EF; border: 1px solid rgba(217, 70, 239, 0.2); }
    .phase-tag-magenta { background: rgba(236, 72, 153, 0.08); color: #EC4899; border: 1px solid rgba(236, 72, 153, 0.2); }
    
    .pocket-body-list {
        list-style: none;
        padding-left: 0;
        margin-top: 0.5rem;
        font-size: 0.85rem;
        color: #94A3B8;
        line-height: 1.6;
    }
    
    .pocket-body-list li {
        margin-bottom: 4px;
    }
    
    .pocket-footer-tip {
        margin-top: 0.75rem;
        padding: 0.5rem 0.75rem;
        border-radius: 6px;
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.04);
        font-size: 0.75rem;
        color: #E2E8F0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    /* Boss fight progress HP */
    .hp-bar-container {
        margin-top: 0.5rem;
    }
    .hp-label-group {
        display: flex;
        justify-content: space-between;
        font-size: 0.7rem;
        font-family: 'JetBrains Mono', monospace;
        color: #94A3B8;
        margin-bottom: 2px;
    }
    .hp-bar-bg {
        height: 6px;
        background: #1E293B;
        border-radius: 3px;
        overflow: hidden;
    }
    .hp-bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #EF4444, #F87171);
        box-shadow: 0 0 8px rgba(239, 68, 68, 0.5);
        transition: width 0.3s ease;
    }
    
    /* SVG radial layout */
    .parachute-layout {
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    
    /* Typography settings */
    h1, h2, h3, h4, h5, h6 {
        font-family: 'JetBrains Mono', 'Fira Code', monospace !important;
        letter-spacing: 0.05em !important;
    }
    
    /* Tab buttons styling */
    button[data-baseweb="tab"] {
        font-family: 'JetBrains Mono', monospace !important;
        background-color: transparent !important;
        color: #64748B !important;
        border: 1px solid transparent !important;
        border-radius: 4px 4px 0 0 !important;
        padding: 8px 16px !important;
    }
    
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #39E789 !important;
        border-color: rgba(57, 231, 137, 0.3) !important;
        border-bottom-color: #0B0D11 !important;
        background-color: rgba(57, 231, 137, 0.05) !important;
        text-shadow: 0 0 10px rgba(57, 231, 137, 0.4) !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# SIDEBAR CONTROLS
# ==========================================
st.sidebar.markdown("<h2 style='color: #39E789; text-shadow: 0 0 8px rgba(57,231,137,0.3);'>INPUT CONTROL</h2>", unsafe_allow_html=True)

# Section 1: Personal Info
st.sidebar.markdown("### 👤 Personal Info")
current_age = st.sidebar.number_input("Current Age (อายุปัจจุบัน)", min_value=15, max_value=99, value=30, step=1)
retire_age = st.sidebar.number_input("Target Retirement Age (อายุเป้าหมายเกษียณ)", min_value=current_age+1, max_value=100, value=55, step=1)

# Section 2: Cash Flow
st.sidebar.markdown("### 📥 ที่มาของเงิน (Income Sources)")
monthly_income = st.sidebar.number_input("Regular Income (รายรับประจำต่อเดือน)", min_value=0.0, value=27000.0, step=1000.0)

# Volatility Filter
income_volatility = st.sidebar.checkbox("จำลองรายรับเสริมผันผวนติดลบ 50% (Volatility Filter)", value=True)

# Expected Return Rate
st.sidebar.markdown("### 📡 Expected Return")
risk_selection = st.sidebar.selectbox(
    "Expected Return Rate",
    options=["Low Risk (3% p.a.)", "Medium Risk (5% p.a.)", "High Risk (8% p.a.)"],
    index=1
)
if "3%" in risk_selection:
    inv_return_rate = 0.03
    risk_label = "Low"
elif "5%" in risk_selection:
    inv_return_rate = 0.05
    risk_label = "Medium"
else:
    inv_return_rate = 0.08
    risk_label = "High"

# Global Variables
monthly_expenses = 21400.0
inflation_rate = 0.03

# Calculate freelance inflow from session state list globally
raw_supp_inflow_global = 0.0
for job in st.session_state.freelance_list:
    expected = float(job.get("Expected Amount (฿)", 0.0))
    risk = float(job.get("Volatility Risk (%)", 0.0))
    raw_supp_inflow_global += expected * (1.0 - risk / 100.0)

supp_inflow = raw_supp_inflow_global * 0.50 if income_volatility else raw_supp_inflow_global
total_inflow = monthly_income + supp_inflow

# Helper to render the 4 metrics beautifully
def render_metric_card(title, value, subtext, color_class):
    border_color = "rgba(57, 231, 137, 0.4)" if "green" in color_class else "rgba(239, 68, 68, 0.4)" if "red" in color_class else "rgba(217, 70, 239, 0.4)" if "pink" in color_class else "rgba(236, 72, 153, 0.55)"
    raw_html = f"""
    <div class="pocket-card" style="border-color: {border_color}; background: rgba(19, 23, 31, 0.6); padding: 1.25rem; height: 100%;">
        <div style="font-size: 0.8rem; color: #64748B; font-weight: bold; font-family: 'JetBrains Mono', monospace; text-transform: uppercase; letter-spacing: 0.05em;">{title}</div>
        <div class="pocket-amount {color_class}" style="font-size: 1.75rem; margin: 6px 0;">฿{value:,.2f}</div>
        <div style="font-size: 0.72rem; color: #94A3B8;">{subtext}</div>
    </div>
    """
    return " ".join([line.strip() for line in raw_html.split("\n") if line.strip()])

def render_tax_brackets_bar(active_rate):
    rates = [0.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0]
    steps_html = ""
    for r in rates:
        is_active = r == active_rate
        bg_color = "rgba(57, 231, 137, 0.2)" if is_active else "rgba(255, 255, 255, 0.02)"
        border_color = "#39E789" if is_active else "rgba(255, 255, 255, 0.05)"
        text_color = "#39E789" if is_active else "#64748B"
        glow = "box-shadow: 0 0 10px rgba(57, 231, 137, 0.4);" if is_active else ""
        
        item_html = f"""
        <div style="flex: 1; text-align: center; padding: 6px; background: {bg_color}; border: 1px solid {border_color}; border-radius: 6px; margin: 0 2px; {glow}">
            <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; font-weight: bold; color: {text_color};">{r:.0f}%</span>
        </div>
        """
        steps_html += " ".join([line.strip() for line in item_html.split("\n") if line.strip()])
    
    wrapper_html = f"""
    <div style="display: flex; justify-content: space-between; margin-top: 10px;">
        {steps_html}
    </div>
    """
    return " ".join([line.strip() for line in wrapper_html.split("\n") if line.strip()])

# ==========================================
# TABS SETUP WITH PLACEHOLDERS
# ==========================================
tab0, tab1, tab2, tab3, tab4 = st.tabs([
    "📊 แผนการเงิน & ภาษีรายปี (Annual Sandbox)",
    "📱 5+1 CLOUD POCKETS (ผู้ช่วยรายเดือน)", 
    "⚙️ จัดการข้อมูล (รายรับเสริม & หนี้สิน)",
    "💳 รายละเอียดหนี้สินและการเติบโต", 
    "🌌 แผนเกษียณเป้าหมาย (Retirement Plan)"
])

with tab0:
    st.markdown("### 📊 Annual Financial & Tax Sandbox")
    st.markdown("วิเคราะห์และวางแผนงบประมาณรายปีพร้อมการคำนวณภาษีเงินได้บุคคลธรรมดาแยกมาตรา 40(1) - 40(8) แบบเรียลไทม์")
    
    # 1. Math engine computations
    # Gross Income
    i1_val = st.session_state.annual_income_inputs["40(1)"]["val"]
    i2_val = st.session_state.annual_income_inputs["40(2)"]["val"]
    i3_val = st.session_state.annual_income_inputs["40(3)"]["val"]
    i4_val = st.session_state.annual_income_inputs["40(4)"]["val"]
    i5_val = st.session_state.annual_income_inputs["40(5)"]["val"]
    i6_val = st.session_state.annual_income_inputs["40(6)"]["val"]
    i7_val = st.session_state.annual_income_inputs["40(7)"]["val"]
    i8_val = st.session_state.annual_income_inputs["40(8)"]["val"]
    
    total_gross = i1_val + i2_val + i3_val + i4_val + i5_val + i6_val + i7_val + i8_val
    
    # Deductible Expenses
    # 40(1) and 40(2) combined cap 100k standard
    type1 = st.session_state.annual_income_inputs["40(1)"]["deduct_type"]
    type2 = st.session_state.annual_income_inputs["40(2)"]["deduct_type"]
    exp1 = i1_val * 0.50 if type1 == "เหมา" else st.session_state.annual_income_inputs["40(1)"]["actual_exp"]
    exp2 = i2_val * 0.50 if type2 == "เหมา" else st.session_state.annual_income_inputs["40(2)"]["actual_exp"]
    
    if type1 == "เหมา" and type2 == "เหมา":
        deduct_1_2 = min(100000.0, exp1 + exp2)
    else:
        deduct_1_2 = exp1 + exp2
        
    # 40(3) Copyright
    type3 = st.session_state.annual_income_inputs["40(3)"]["deduct_type"]
    deduct_3 = min(100000.0, i3_val * 0.50) if type3 == "เหมา" else st.session_state.annual_income_inputs["40(3)"]["actual_exp"]
    
    # 40(5) Rental standard 30%
    type5 = st.session_state.annual_income_inputs["40(5)"]["deduct_type"]
    deduct_5 = i5_val * 0.30 if type5 == "เหมา" else st.session_state.annual_income_inputs["40(5)"]["actual_exp"]
    
    # 40(6) Professional standard 30%
    type6 = st.session_state.annual_income_inputs["40(6)"]["deduct_type"]
    deduct_6 = i6_val * 0.30 if type6 == "เหมา" else st.session_state.annual_income_inputs["40(6)"]["actual_exp"]
    
    # 40(7) Construction standard 60%
    type7 = st.session_state.annual_income_inputs["40(7)"]["deduct_type"]
    deduct_7 = i7_val * 0.60 if type7 == "เหมา" else st.session_state.annual_income_inputs["40(7)"]["actual_exp"]
    
    # 40(8) Business standard 60%
    type8 = st.session_state.annual_income_inputs["40(8)"]["deduct_type"]
    deduct_8 = i8_val * 0.60 if type8 == "เหมา" else st.session_state.annual_income_inputs["40(8)"]["actual_exp"]
    
    total_deduct_exp = deduct_1_2 + deduct_3 + deduct_5 + deduct_6 + deduct_7 + deduct_8
    net_income_before_ded = max(0.0, total_gross - total_deduct_exp)
    
    # Tax Deductions
    personal_ded = 60000.0
    soc_sec = st.session_state.annual_deduction_inputs["social_security"]
    life_ins = st.session_state.annual_deduction_inputs["life_insurance"]
    health_ins = st.session_state.annual_deduction_inputs["health_insurance"]
    
    insurance_ded = min(100000.0, life_ins + min(25000.0, health_ins))
    
    ssf_val = min(st.session_state.annual_deduction_inputs["ssf"], min(200000.0, total_gross * 0.30))
    rmf_val = min(st.session_state.annual_deduction_inputs["rmf"], min(500000.0, total_gross * 0.30))
    thaiesg_val = min(st.session_state.annual_deduction_inputs["thaiesg"], min(300000.0, total_gross * 0.30))
    
    retirement_cap = min(500000.0, ssf_val + rmf_val)
    
    total_tax_deductions = personal_ded + soc_sec + insurance_ded + retirement_cap + thaiesg_val
    taxable_inc = max(0.0, net_income_before_ded - total_tax_deductions)
    
    # Progressive Tax Calculation
    tax_bill = 0.0
    brackets = [
        (150000, 0.00),
        (300000, 0.05),
        (500000, 0.10),
        (750000, 0.15),
        (1000000, 0.20),
        (2000000, 0.25),
        (5000000, 0.30),
        (float('inf'), 0.35)
    ]
    
    rem_taxable = taxable_inc
    prev_limit = 0
    active_rate = 0.0
    for limit, rate in brackets:
        r_size = limit - prev_limit
        if rem_taxable > r_size:
            tax_bill += r_size * rate
            rem_taxable -= r_size
            prev_limit = limit
        else:
            tax_bill += rem_taxable * rate
            active_rate = rate * 100.0
            break
            
    # Compute Top Metrics
    exp_fixed = st.session_state.annual_expense_inputs["fixed"]
    exp_var = st.session_state.annual_expense_inputs["variable"]
    exp_interest = st.session_state.annual_expense_inputs["debt_interest"]
    
    total_expenses = exp_fixed + exp_var + exp_interest + tax_bill
    total_investments = insurance_ded + retirement_cap + thaiesg_val
    remaining_balance = total_gross - total_expenses - total_investments
    
    # 2. Render 4 shortcut summary cards
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    with m_col1:
        st.markdown(render_metric_card("รายได้รวมทั้งปี (Total Income)", total_gross, "รวมมาตรา 40(1) ถึง 40(8)", "amount-green"), unsafe_allow_html=True)
    with m_col2:
        st.markdown(render_metric_card("รายจ่ายรวมทั้งปี (Total Expenses)", total_expenses, f"ฟิกซ์ + ผันแปร + ภาษี ฿{tax_bill:,.0f}", "amount-red"), unsafe_allow_html=True)
    with m_col3:
        st.markdown(render_metric_card("เงินลงทุนรวมทั้งปี (Total Investments)", total_investments, "กองทุนลดหย่อนภาษี + ประกัน", "amount-pink"), unsafe_allow_html=True)
    with m_col4:
        st.markdown(render_metric_card("เงินคงเหลือรวมทั้งปี (Remaining Balance)", remaining_balance, "รายรับหักรายจ่ายและการลงทุน", "amount-magenta"), unsafe_allow_html=True)
        
    st.markdown("---")
    
    # 3. Two columns for input forms and Tax visuals
    col_left, col_right = st.columns([6, 4])
    
    with col_left:
        st.markdown("#### 💼 ตารางกรอกรายรับ มาตรา 40 (Income Table)")
        
        income_types = [
            ("40(1)", "มาตรา 40(1) เงินเดือน / ค่าจ้างพึงประเมิน"),
            ("40(2)", "มาตรา 40(2) ฟรีแลนซ์ / รับจ้าง / ค่านายหน้า"),
            ("40(3)", "มาตรา 40(3) ค่าลิขสิทธิ์ / สิทธิบัตร / กู๊ดวิลล์"),
            ("40(4)", "มาตรา 40(4) ดอกเบี้ย / เงินปันผล / คริปโต"),
            ("40(5)", "มาตรา 40(5) รายได้จากการเช่าทรัพย์สิน"),
            ("40(6)", "มาตรา 40(6) วิชาชีพอิสระ (แพทย์/กฎหมาย/บัญชี)"),
            ("40(7)", "มาตรา 40(7) งานรับเหมาก่อสร้างและจัดหาวัสดุ"),
            ("40(8)", "มาตรา 40(8) รายได้จากธุรกิจ การค้า เกษตรกรรม")
        ]
        
        for code, label_name in income_types:
            r_col1, r_col2, r_col3, r_col4 = st.columns([2.5, 1.5, 1.0, 1.0])
            with r_col1:
                st.markdown(f"<div style='font-family: monospace; font-size: 0.85rem; padding-top: 25px;'>{label_name}</div>", unsafe_allow_html=True)
            with r_col2:
                v_val = st.number_input(
                    "จำนวนเงินต่อปี (฿)", 
                    min_value=0.0, 
                    value=float(st.session_state.annual_income_inputs[code]["val"]), 
                    step=1000.0, 
                    key=f"ann_inc_val_{code}"
                )
                if v_val != st.session_state.annual_income_inputs[code]["val"]:
                    st.session_state.annual_income_inputs[code]["val"] = v_val
                    save_data_auto()
                    st.rerun()
            with r_col3:
                if code in ["40(4)"]:
                    st.markdown("<div style='font-size: 0.72rem; color: #64748B; padding-top: 35px; text-align: center;'>หักค่าใช้จ่ายไม่ได้</div>", unsafe_allow_html=True)
                else:
                    d_type = st.selectbox(
                        "ประเภทหัก", 
                        options=["หักเหมา", "ตามจริง"], 
                        index=0 if st.session_state.annual_income_inputs[code]["deduct_type"] == "เหมา" else 1,
                        key=f"ann_inc_dt_{code}"
                    )
                    mapping = {"หักเหมา": "เหมา", "ตามจริง": "จริง"}
                    if mapping[d_type] != st.session_state.annual_income_inputs[code]["deduct_type"]:
                        st.session_state.annual_income_inputs[code]["deduct_type"] = mapping[d_type]
                        save_data_auto()
                        st.rerun()
            with r_col4:
                if code not in ["40(4)"] and st.session_state.annual_income_inputs[code]["deduct_type"] == "จริง":
                    act_exp = st.number_input(
                        "ค่าใช้จ่ายจริง (฿)", 
                        min_value=0.0, 
                        value=float(st.session_state.annual_income_inputs[code]["actual_exp"]), 
                        step=500.0, 
                        key=f"ann_inc_ae_{code}"
                    )
                    if act_exp != st.session_state.annual_income_inputs[code]["actual_exp"]:
                        st.session_state.annual_income_inputs[code]["actual_exp"] = act_exp
                        save_data_auto()
                        st.rerun()
                else:
                    st.write("")
            st.markdown("<hr style='margin: 4px 0; border-color: rgba(255,255,255,0.01);'>", unsafe_allow_html=True)
            
        st.markdown("#### 💸 รายจ่ายทั่วไปประจำปี (Annual Operating Expenses)")
        exp_col1, exp_col2, exp_col3 = st.columns(3)
        with exp_col1:
            val_fixed = st.number_input("รายจ่ายคงที่ต่อปี (฿)", min_value=0.0, value=float(exp_fixed), step=1000.0)
            if val_fixed != exp_fixed:
                st.session_state.annual_expense_inputs["fixed"] = val_fixed
                save_data_auto()
                st.rerun()
        with exp_col2:
            val_var = st.number_input("รายจ่ายกินใช้ต่อปี (฿)", min_value=0.0, value=float(exp_var), step=1000.0)
            if val_var != exp_var:
                st.session_state.annual_expense_inputs["variable"] = val_var
                save_data_auto()
                st.rerun()
        with exp_col3:
            val_interest = st.number_input("ดอกเบี้ยจ่ายหนี้สินต่อปี (฿)", min_value=0.0, value=float(exp_interest), step=500.0)
            if val_interest != exp_interest:
                st.session_state.annual_expense_inputs["debt_interest"] = val_interest
                save_data_auto()
                st.rerun()
                
    with col_right:
        st.markdown("#### 🛡️ เงินลงทุน & ค่าลดหย่อนภาษี (Deductions & Investments)")
        
        val_soc = st.number_input("เงินสมทบประกันสังคมรายปี (฿)", min_value=0.0, max_value=9000.0, value=float(soc_sec), step=500.0)
        if val_soc != soc_sec:
            st.session_state.annual_deduction_inputs["social_security"] = val_soc
            save_data_auto()
            st.rerun()
            
        val_life = st.number_input("เบี้ยประกันชีวิตทั่วไปสะสม (฿)", min_value=0.0, value=float(life_ins), step=1000.0)
        if val_life != life_ins:
            st.session_state.annual_deduction_inputs["life_insurance"] = val_life
            save_data_auto()
            st.rerun()
            
        val_health = st.number_input("เบี้ยประกันสุขภาพสะสม (฿)", min_value=0.0, value=float(health_ins), step=1000.0)
        if val_health != health_ins:
            st.session_state.annual_deduction_inputs["health_insurance"] = val_health
            save_data_auto()
            st.rerun()
            
        val_ssf = st.number_input("ซื้อกองทุนลดหย่อนภาษี SSF (฿)", min_value=0.0, value=float(st.session_state.annual_deduction_inputs["ssf"]), step=5000.0)
        if val_ssf != st.session_state.annual_deduction_inputs["ssf"]:
            st.session_state.annual_deduction_inputs["ssf"] = val_ssf
            save_data_auto()
            st.rerun()
            
        val_rmf = st.number_input("ซื้อกองทุนเพื่อการเกษียณ RMF (฿)", min_value=0.0, value=float(st.session_state.annual_deduction_inputs["rmf"]), step=5000.0)
        if val_rmf != st.session_state.annual_deduction_inputs["rmf"]:
            st.session_state.annual_deduction_inputs["rmf"] = val_rmf
            save_data_auto()
            st.rerun()
            
        val_esg = st.number_input("ซื้อกองทุนยั่งยืน ThaiESG (฿)", min_value=0.0, value=float(st.session_state.annual_deduction_inputs["thaiesg"]), step=5000.0)
        if val_esg != st.session_state.annual_deduction_inputs["thaiesg"]:
            st.session_state.annual_deduction_inputs["thaiesg"] = val_esg
            save_data_auto()
            st.rerun()
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        st.markdown("<h5 style='color: #39E789; font-family: monospace; font-weight: bold;'>⚡ PROGRESSIVE TAX BRACKET GAUGE</h5>", unsafe_allow_html=True)
        st.markdown(render_tax_brackets_bar(active_rate), unsafe_allow_html=True)
        
        tax_summary_html = f"""
        <div class="pocket-card pocket-border-green" style="margin-top: 1rem; padding: 1rem; background: rgba(19, 23, 31, 0.7); height: auto;">
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; color: #64748B; margin-bottom: 6px;">TAX CALCULATION SUMMARY</div>
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; line-height: 1.6;">
                <span style="color: #94A3B8;">เงินได้พึงประเมินรวมทั้งปี:</span>
                <span style="color: #F1F5F9; font-weight: bold;">฿{total_gross:,.2f}</span>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; line-height: 1.6;">
                <span style="color: #94A3B8;">หักค่าใช้จ่ายตามมาตรา:</span>
                <span style="color: #EF4444; font-weight: bold;">-฿{total_deduct_exp:,.2f}</span>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; line-height: 1.6;">
                <span style="color: #94A3B8;">หักค่าลดหย่อนภาษีรวม:</span>
                <span style="color: #EF4444; font-weight: bold;">-฿{total_tax_deductions:,.2f}</span>
            </div>
            <hr style="margin: 6px 0; border-color: rgba(255,255,255,0.05);">
            <div style="display: flex; justify-content: space-between; font-size: 0.9rem; font-weight: bold;">
                <span style="color: #39E789;">เงินได้สุทธิที่ต้องคิดภาษี:</span>
                <span style="color: #39E789;">฿{taxable_inc:,.2f}</span>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 0.95rem; font-weight: bold; margin-top: 4px;">
                <span style="color: #EC4899;">ประมาณการภาษีเงินได้ที่ต้องจ่าย:</span>
                <span style="color: #EC4899;">฿{tax_bill:,.2f}</span>
            </div>
        </div>
        """
        st.markdown(" ".join([line.strip() for line in tax_summary_html.split("\n") if line.strip()]), unsafe_allow_html=True)

with tab1:
    tab1_container = st.container()

with tab2:
    st.markdown("### ⚙️ Financial Data Input Center")
    
    if not get_secret("GITHUB_TOKEN"):
        st.markdown("""
        <div style="background: rgba(245, 158, 11, 0.08); border: 1.2px solid rgba(245, 158, 11, 0.3); border-radius: 8px; padding: 1rem; margin-bottom: 1.5rem;">
            <span style="color: #F59E0B; font-weight: bold; font-family: monospace;">🔒 เปิดระบบบันทึกอัตโนมัติ (Auto-Save to GitHub)</span>
            <p style="font-size: 0.8rem; color: #94A3B8; margin-top: 4px; line-height: 1.5; margin-bottom: 0;">
                เพื่อใช้งานระบบบันทึกอัตโนมัติแบบเรียลไทม์ (Auto-Save) โดยไม่ต้องดาวน์โหลดไฟล์ ให้ทำตามนี้:<br>
                1. สร้างคีย์ Token บนเว็บ GitHub (เลือกสิทธิ์ repo เท่านั้น)<br>
                2. นำไปตั้งค่าที่หน้าควบคุม Streamlit Cloud Settings -> Secrets -> พิมพ์ <code>GITHUB_TOKEN = "รหัสคีย์ของคุณ"</code> และกด Save
            </p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background: rgba(57, 231, 137, 0.08); border: 1.2px solid rgba(57, 231, 137, 0.3); border-radius: 8px; padding: 0.75rem; margin-bottom: 1.5rem;">
            <span style="color: #39E789; font-weight: bold; font-family: monospace;">🔑 ระบบ AUTO-SAVE เปิดใช้งานแล้ว</span>
            <p style="font-size: 0.75rem; color: #94A3B8; margin-top: 2px; margin-bottom: 0;">ทุกการแก้ไขจะถูกบันทึกสำรองกลับเข้า GitHub ของคุณในเบื้องหลังโดยอัตโนมัติ</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("#### 💾 สำรองและกู้คืนข้อมูลแบบแมนนวล (Manual Backup & Restore)")
    col_bak1, col_bak2 = st.columns(2)
    with col_bak1:
        import json
        backup_data = {
            "monthly_records": st.session_state.monthly_records,
            "freelance_list": st.session_state.freelance_list,
            "liabilities_list": st.session_state.liabilities_list
        }
        backup_json = json.dumps(backup_data, ensure_ascii=False, indent=2)
        st.download_button(
            label="📥 ดาวน์โหลดไฟล์สำรองข้อมูล (Backup JSON)",
            data=backup_json,
            file_name="cosmic_wealth_backup.json",
            mime="application/json",
            use_container_width=True
        )
    with col_bak2:
        uploaded_file = st.file_uploader("นำเข้าไฟล์สำรองข้อมูล (Restore JSON)", type=["json"], label_visibility="collapsed")
        if uploaded_file is not None:
            try:
                loaded_data = json.load(uploaded_file)
                if "monthly_records" in loaded_data:
                    st.session_state.monthly_records = loaded_data["monthly_records"]
                if "freelance_list" in loaded_data:
                    st.session_state.freelance_list = loaded_data["freelance_list"]
                if "liabilities_list" in loaded_data:
                    st.session_state.liabilities_list = loaded_data["liabilities_list"]
                st.success("นำเข้าข้อมูลสำเร็จ!")
                st.rerun()
            except Exception as e:
                st.error(f"เกิดข้อผิดพลาดในการโหลดไฟล์: {e}")
                
    st.markdown("---")
    st.markdown("คลิกแก้ไขบนการ์ดด้านล่างนี้เพื่อเปิดหน้าต่าง Modal Popup ในการปรับปรุงรายละเอียด")
    
    col_ed1, col_ed2 = st.columns(2)
    
    with col_ed1:
        st.markdown("<h4 style='color: #39E789; font-family: monospace;'>💼 รายรับเสริม / งานฟรีแลนซ์</h4>", unsafe_allow_html=True)
        
        # Display current freelance jobs as cards with Edit/Delete options next to them
        if not st.session_state.freelance_list:
            st.markdown("<p style='color: #64748B; font-size: 0.85rem;'>ไม่มีรายรับเสริมในระบบขณะนี้</p>", unsafe_allow_html=True)
        else:
            for idx, job in enumerate(st.session_state.freelance_list):
                card_col, btn_col = st.columns([3.8, 1.2])
                with card_col:
                    card_html = f"""
                    <div class="pocket-card pocket-border-green" style="margin-bottom: 0.5rem; padding: 0.75rem;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <span style="font-family: 'JetBrains Mono', monospace; font-weight: bold; color: #39E789;">💼 {job['Job Name']}</span>
                                <div style="font-size: 0.75rem; color: #64748B;">ความเสี่ยงความผันผวน: {job['Volatility Risk (%)']:.0f}%</div>
                            </div>
                            <div class="pocket-amount amount-green" style="font-size: 1.1rem;">{job['Expected Amount (฿)']:,.0f} ฿</div>
                        </div>
                    </div>
                    """
                    st.markdown(card_html, unsafe_allow_html=True)
                with btn_col:
                    st.write("") # spacer
                    col_b1, col_b2 = st.columns(2)
                    with col_b1:
                        if st.button("📝", key=f"edit_free_{idx}", use_container_width=True, help="แก้ไขรายละเอียด"):
                            edit_freelance_dialog(idx, job)
                    with col_b2:
                        if st.button("🗑️", key=f"del_free_{idx}", use_container_width=True, help="ลบงานเสริม"):
                            st.session_state.freelance_list.pop(idx)
                            save_data_auto()
                            st.rerun()
                        
        # Add new job expander
        with st.expander("➕ เพิ่มงานเสริมใหม่ (Add Freelance Job)", expanded=False):
            new_job_name = st.text_input("ชื่องานเสริม/ฟรีแลนซ์", key="new_job_name")
            new_job_amt = st.number_input("รายรับคาดหวัง (฿)", min_value=0.0, value=2000.0, step=500.0, key="new_job_amt")
            new_job_risk = st.slider("ความเสี่ยงความผันผวน (%)", min_value=0, max_value=100, value=50, step=5, key="new_job_risk")
            if st.button("บันทึกงานเสริม", key="add_freelance_btn", use_container_width=True):
                if new_job_name.strip():
                    st.session_state.freelance_list.append({
                        "Job Name": new_job_name,
                        "Expected Amount (฿)": new_job_amt,
                        "Volatility Risk (%)": new_job_risk
                    })
                    save_data_auto()
                    st.rerun()
                else:
                    st.error("กรุณาระบุชื่อภารกิจ/งานฟรีแลนซ์")
        
    with col_ed2:
        st.markdown("<h4 style='color: #EF4444; font-family: monospace;'>💳 รายการหนี้สินและการผ่อนปกติ</h4>", unsafe_allow_html=True)
        
        # Display current liabilities as cards with Edit/Delete options next to them
        if not st.session_state.liabilities_list:
            st.markdown("<p style='color: #64748B; font-size: 0.85rem;'>ไม่มีรายการหนี้สินในระบบขณะนี้</p>", unsafe_allow_html=True)
        else:
            for idx, debt in enumerate(st.session_state.liabilities_list):
                card_col, btn_col = st.columns([3.8, 1.2])
                with card_col:
                    card_html = f"""
                    <div class="pocket-card pocket-border-pink" style="margin-bottom: 0.5rem; padding: 0.75rem;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <span style="font-family: 'JetBrains Mono', monospace; font-weight: bold; color: #D946EF;">💳 {debt['Debt Name']}</span>
                                <div style="font-size: 0.72rem; color: #94A3B8; line-height: 1.4; margin-top: 4px;">
                                    ดอกเบี้ย: {debt['Interest Rate (% p.a.)']:.1f}% p.a. | 
                                    ผ่อนปกติ: {debt['Normal Payment (฿)']:,.0f} ฿/เดือน<br>
                                    เริ่มผ่อน: เดือนที่ {debt['Start Month']} | 
                                    ลำดับการโปะ: {debt['Payoff Priority']}
                                </div>
                            </div>
                            <div class="pocket-amount amount-pink" style="font-size: 1.1rem;">{debt['Current Balance (฿)']:,.0f} ฿</div>
                        </div>
                    </div>
                    """
                    st.markdown(card_html, unsafe_allow_html=True)
                with btn_col:
                    st.write("") # spacer
                    col_b1, col_b2 = st.columns(2)
                    with col_b1:
                        if st.button("📝", key=f"edit_debt_{idx}", use_container_width=True, help="แก้ไขรายละเอียด"):
                            edit_debt_dialog(idx, debt)
                    with col_b2:
                        if st.button("🗑️", key=f"del_debt_{idx}", use_container_width=True, help="ลบรายการหนี้"):
                            st.session_state.liabilities_list.pop(idx)
                            save_data_auto()
                            st.rerun()
                        
        # Add new debt expander
        with st.expander("➕ เพิ่มรายการหนี้สินใหม่ (Add Liability)", expanded=False):
            new_debt_name = st.text_input("ชื่อหนี้สิน", key="new_debt_name")
            new_debt_bal = st.number_input("ยอดหนี้คงเหลือ (฿)", min_value=0.0, value=10000.0, step=500.0, key="new_debt_bal")
            new_debt_rate = st.number_input("อัตราดอกเบี้ยรายปี (%)", min_value=0.0, max_value=100.0, value=0.0, step=0.5, key="new_debt_rate")
            new_debt_pmt = st.number_input("ยอดจ่ายปกติรายเดือน (฿)", min_value=0.0, value=1000.0, step=100.0, key="new_debt_pmt")
            new_debt_start = st.number_input("เดือนที่เริ่มชำระ (Month 1-18)", min_value=1, max_value=18, value=1, step=1, key="new_debt_start")
            new_debt_priority = st.number_input("ลำดับความสำคัญในการชำระ (1 = โปะแรกสุด)", min_value=1, max_value=10, value=3, step=1, key="new_debt_priority")
            
            if st.button("บันทึกหนี้สิน", key="add_debt_btn", use_container_width=True):
                if new_debt_name.strip():
                    st.session_state.liabilities_list.append({
                        "Debt Name": new_debt_name,
                        "Current Balance (฿)": new_debt_bal,
                        "Interest Rate (% p.a.)": new_debt_rate,
                        "Normal Payment (฿)": new_debt_pmt,
                        "Start Month": new_debt_start,
                        "Payoff Priority": new_debt_priority
                    })
                    save_data_auto()
                    st.rerun()
                else:
                    st.error("กรุณาระบุชื่อบัญชี/รายการหนี้สิน")

    st.markdown("---")
    st.markdown("<h4 style='color: #39E789; font-family: monospace;'>📲 ตั้งค่าเลขพร้อมเพย์ & บัญชีรับโอน (Smart Recipient Settings)</h4>", unsafe_allow_html=True)
    st.markdown("<p style='font-size: 0.8rem; color: #94A3B8; margin-top: -6px;'>กำหนดเบอร์โทรศัพท์/เลขประจำตัวประชาชนสำหรับสร้าง PromptPay QR Code และปุ่มคัดลอกด่วนในแต่ละกระปุก</p>", unsafe_allow_html=True)
    
    rec_cols = st.columns(2)
    all_pockets = ["Fuel & Fortress", "Daily Ammo", "Emergency Parachute", "Happiness Tank"] + [d["Debt Name"] for d in st.session_state.liabilities_list]
    for idx, p_name in enumerate(all_pockets):
        c_idx = idx % 2
        with rec_cols[c_idx]:
            cur_target = st.session_state.recipient_info.get(p_name, {}).get("target", "0812345678")
            new_target = st.text_input(f"พร้อมเพย์ / เลขบัญชี: {p_name}", value=cur_target, key=f"rec_target_input_{p_name}")
            if new_target != cur_target:
                if p_name not in st.session_state.recipient_info:
                    st.session_state.recipient_info[p_name] = {"type": "พร้อมเพย์", "target": new_target}
                else:
                    st.session_state.recipient_info[p_name]["target"] = new_target
                save_data_auto()
                st.rerun()

with tab3:
    tab3_container = st.container()

with tab4:
    tab4_container = st.container()

# ==========================================
# ACTIVE TIMELINE SELECTOR (TOP CONTROL CENTER)
# ==========================================
st.markdown("### 📅 Active Simulation Timeline")
active_month_str = st.select_slider(
    "ลากแถบเพื่อตรวจเช็คเช็คลิสต์และคำสั่งจัดสรรกระเป๋าเงินรายเดือน",
    options=month_labels,
    value=month_labels[0]
)
active_month_idx = month_labels.index(active_month_str)

# ==========================================
# SIMULATION ENGINE WITH ROLLING FORECAST & 80/20 HAPPINESS SPLIT
# ==========================================
# Convert session state liabilities list to list of dicts for simulation
liabilities_list = []
for d in st.session_state.liabilities_list:
    name = str(d.get("Debt Name", "Unknown Debt"))
    bal = float(d.get("Current Balance (฿)", 0.0))
    rate = float(d.get("Interest Rate (% p.a.)", 0.0))
    pmt = float(d.get("Normal Payment (฿)", 0.0))
    start = int(d.get("Start Month", 1))
    priority = int(d.get("Payoff Priority", 99))
    
    liabilities_list.append({
        "Debt Name": name,
        "Current Balance (฿)": bal,
        "Interest Rate (% p.a.)": rate,
        "Normal Payment (฿)": pmt,
        "Start Month": start,
        "Payoff Priority": priority,
        "balance": bal
    })

# Run simulation loop (integrating persistent actual payment overrides)
simulationData = []
curves = {d['Debt Name']: [] for d in liabilities_list}
curves['Total Combined Debt'] = []
savings_curve = []
happiness_curve = []
savings_bal = 0.0
happiness_bal = 0.0

for idx in range(18):
    label = month_labels[idx]
    is_phase_c = idx >= 6
    is_phase_a = idx < 5  # Months 1-5 (Aug - Dec 26) Kbnk payoff phase
    
    record = st.session_state.monthly_records[label]
    
    # 1. Calculate freelance inflow from jobs (checking for user actual overrides)
    raw_supp_inflow = 0.0
    for job in st.session_state.freelance_list:
        job_name = job["Job Name"]
        default_job_val = float(job.get("Expected Amount (฿)", 0.0)) * (1.0 - float(job.get("Volatility Risk (%)", 0.0)) / 100.0)
        
        # Override freelance inflow value if edited by user
        if job_name in record["actual_payments"]:
            job_inflow = record["actual_payments"][job_name]
        else:
            job_inflow = default_job_val
        raw_supp_inflow += job_inflow
        
    supp_inflow = raw_supp_inflow * 0.50 if income_volatility else raw_supp_inflow
    
    # 80/20 Wealth vs. Happiness Split
    p5_share = supp_inflow * 0.80
    p6_share = supp_inflow * 0.20
    
    # 2. P.1 Fixed base (excl. car payment which is dynamic inside liabilities)
    p1_base = 5100.0
    if "Fuel & Fortress" in record["actual_payments"]:
        p1_base_val = record["actual_payments"]["Fuel & Fortress"]
    else:
        p1_base_val = p1_base
        
    # 3. P.2 Variable base (Daily Ammo)
    p2_default = 10500.0 if is_phase_a else 12000.0
    if "Daily Ammo" in record["actual_payments"]:
        p2_amount = record["actual_payments"]["Daily Ammo"]
    else:
        p2_amount = p2_default
        
    # 4. Accrue Interest first
    for d in liabilities_list:
        if d['balance'] > 0 and d.get('Interest Rate (% p.a.)', 0.0) > 0:
            interest = d['balance'] * ((d['Interest Rate (% p.a.)'] / 100) / 12)
            d['balance'] += interest
            
    # 5. Minimum / Actual Payments
    total_debt_payment_this_month = 0.0
    for d in liabilities_list:
        d['monthly_pay'] = 0.0
        if d['balance'] > 0 and (idx + 1) >= d.get('Start Month', 1):
            debt_name = d['Debt Name']
            
            # Check if user has overridden payment for this debt in this month
            if debt_name in record["actual_payments"]:
                pay = min(d['balance'], record["actual_payments"][debt_name])
            else:
                # Default planned payments
                if "Mom" in d['Debt Name'] and idx == 5:
                    pay = min(d['balance'], 1330.0) # Smoothed to normal payment (no lump sum!)
                elif "Car" in d['Debt Name'] and idx >= 6:
                    pay = min(d['balance'], 8570.0)
                else:
                    pay = min(d['balance'], float(d.get('Normal Payment (฿)', 0.0)))
                    
            d['balance'] -= pay
            d['monthly_pay'] = pay
            total_debt_payment_this_month += pay

    # 6. P.5 & P.6 Additions
    # Leftover regular cash flow + 80% freelance goes to Emergency Parachute P.5
    regular_leftover = monthly_income - p1_base_val - p2_amount - total_debt_payment_this_month
    p5_addition = regular_leftover + p5_share
    
    # Check if user has overridden the P.5 deposit amount itself
    if "Emergency Parachute" in record["actual_payments"]:
        p5_addition = record["actual_payments"]["Emergency Parachute"]
        
    savings_bal += p5_addition
    if savings_bal < 0:
        savings_bal = 0.0
        
    # P.6 Happiness Tank gets 20% freelance addition
    p6_addition = p6_share
    if "Happiness Tank" in record["actual_payments"]:
        p6_addition = record["actual_payments"]["Happiness Tank"]
        
    happiness_bal += p6_addition
    if happiness_bal < 0:
        happiness_bal = 0.0
        
    # Track curves data
    total_active_debt = 0.0
    for d in liabilities_list:
        curves[d['Debt Name']].append(d['balance'])
        total_active_debt += d['balance']
    curves['Total Combined Debt'].append(total_active_debt)
    savings_curve.append(savings_bal)
    happiness_curve.append(happiness_bal)
    
    # Extract specific values for timeline view
    p3_payment = 0.0
    kbnk_bal = 0.0
    p4_payment = 0.0
    uob_bal = 0.0
    car_bal = 0.0
    
    for d in liabilities_list:
        if d.get('Payoff Priority', 99) == 1:
            p3_payment = d['monthly_pay']
            kbnk_bal = d['balance']
        elif d.get('Payoff Priority', 99) == 2:
            p4_payment = d['monthly_pay']
            uob_bal = d['balance']
        elif "Car" in d['Debt Name'] or d.get('Payoff Priority', 99) == 3:
            car_bal = d['balance']
            
    # Compute active P1 fixed costs (base + car payment if active)
    car_payment_active = sum([d['monthly_pay'] for d in liabilities_list if "Car" in d['Debt Name']])
    p1_active = p1_base_val + (car_payment_active if car_payment_active > 0 else 4300.0 if not is_phase_c else 8570.0)
            
    simulationData.append({
        "label": label,
        "p1": p1_active,
        "p2": p2_amount,
        "p3_payment": p3_payment,
        "kbnk_balance": kbnk_bal,
        "p4_payment": p4_payment,
        "uob_balance": uob_bal,
        "p5_added": p5_addition,
        "savings_balance": savings_bal,
        "p6_added": p6_addition,
        "happiness_balance": happiness_bal,
        "car_balance": car_bal,
        "inflow": monthly_income + supp_inflow,
        "regular_leftover": regular_leftover,
        "supp_inflow": supp_inflow
    })

# Fetch active month data
active_data = simulationData[active_month_idx]

# ==========================================
# RENDER TAB 1: 5+1 CLOUD POCKETS DASHBOARD
# ==========================================
with tab1_container:
    # 1. Unified Monthly Action Command Card (Checklist Mockup Replica)
    st.markdown("### 📋 MONTHLY FINANCE CHECKLIST")
    
    # Build list of active tasks for this month dynamically
    active_tasks = []
    
    # Task 1: P.1 Fortress
    active_tasks.append({
        "id": "p1_fortress",
        "name": "Fuel & Fortress (Fixed Costs)",
        "desc": "โอนค่าเช่า/ประกัน/ค่าไฟฟ้า ประจำเดือนเข้ากระปุก Fixed Costs",
        "default_val": 9400.0 if active_month_idx < 6 else 13670.0,
        "pocket_name": "Fuel & Fortress",
        "badge_color": "#39E789"
    })
    # Task 2: P.2 Daily Ammo
    active_tasks.append({
        "id": "p2_ammo",
        "name": "Daily Ammo (Variable Spending)",
        "desc": "โอนงบใช้จ่ายส่วนตัวรายวัน (บีบกระสุน/ปกติ) เข้ากระปุก Ammo",
        "default_val": 10500.0 if active_month_idx < 5 else 12000.0,
        "pocket_name": "Daily Ammo",
        "badge_color": "#39E789"
    })
    # Tasks for debts
    for d in st.session_state.liabilities_list:
        debt_name = d["Debt Name"]
        if active_month_idx + 1 >= d.get("Start Month", 1):
            if "Mom" in debt_name and active_month_idx == 5:
                val = 1330.0
            elif "Car" in debt_name and active_month_idx >= 6:
                val = 8570.0
            else:
                val = float(d.get("Normal Payment (฿)", 0.0))
                
            active_tasks.append({
                "id": f"debt_{debt_name}",
                "name": f"Payoff {debt_name}",
                "desc": f"โอนยอดผ่อนชำระเพื่อลดเงินต้นบัญชี {debt_name}",
                "default_val": val,
                "pocket_name": debt_name,
                "badge_color": "#EF4444"
            })
    # Tasks for freelance
    for job in st.session_state.freelance_list:
        job_name = job["Job Name"]
        val = float(job.get("Expected Amount (฿)", 0.0)) * (1.0 - float(job.get("Volatility Risk (%)", 0.0)) / 100.0)
        active_tasks.append({
            "id": f"free_{job_name}",
            "name": f"Collect {job_name} (Freelance Inflow)",
            "desc": f"รายรับจากงานเสริมหลังหักล้างความผันผวนแล้ว",
            "default_val": val,
            "pocket_name": job_name,
            "badge_color": "#39E789"
        })
    # Task 5: P.5 Parachute
    active_tasks.append({
        "id": "p5_parachute",
        "name": "Emergency Parachute Deposit",
        "desc": "นำเงินสะสม 80% ของรายรับส่วนเกินเข้ากระปุกสำรอง P.5",
        "default_val": active_data["p5_added"],
        "pocket_name": "Emergency Parachute",
        "badge_color": "#39E789"
    })
    # Task 6: P.6 Happiness Tank
    active_tasks.append({
        "id": "p6_happiness",
        "name": "Happiness Tank Addition",
        "desc": "โอนยอดสะสม 20% ของรายได้เสริมเข้ากระปุกพาทัวร์/ของขวัญ",
        "default_val": active_data["p6_added"],
        "pocket_name": "Happiness Tank",
        "badge_color": "#EC4899"
    })

    # Retrieve current active month persistent status
    month_record = st.session_state.monthly_records[active_month_str]
    
    # ⚡ SMART ONE-TAP TRANSFER HUB (HYBRID OPTION A + C)
    with st.expander(f"⚡ SMART ONE-TAP TRANSFER HUB: {active_month_str.upper()}", expanded=True):
        st.markdown("<p style='font-size: 0.82rem; color: #94A3B8; margin-top: -6px; margin-bottom: 12px;'>สแกน QR Code หรือกดคัดลอกยอดเงินเพื่อโอนเข้าแต่ละกระปุกได้ทันทีใน 2 แตะ (ไม่ต้องคิดเลขและพิมพ์ยอดเอง)</p>", unsafe_allow_html=True)
        
        # Outflow transfer items for this month (debts + P.1 + P.2 + P.5 + P.6)
        transfer_items = [t for t in active_tasks if not t["id"].startswith("free_") and t["default_val"] > 0]
        
        if transfer_items:
            # Render items in 3-column rows
            num_cols = min(3, len(transfer_items))
            hub_cols = st.columns(num_cols)
            
            for idx, t in enumerate(transfer_items):
                col_idx = idx % num_cols
                with hub_cols[col_idx]:
                    pocket_name = t["pocket_name"]
                    rec_info = st.session_state.recipient_info.get(pocket_name, {"type": "พร้อมเพย์", "target": "0812345678"})
                    target_account = rec_info.get("target", "0812345678")
                    
                    current_val = month_record["actual_payments"].get(pocket_name, t["default_val"])
                    is_done = month_record["checklist"].get(t["id"], False)
                    
                    qr_img_url = generate_promptpay_qr_url(target_account, current_val)
                    
                    border_glow = "rgba(57, 231, 137, 0.5)" if is_done else "rgba(236, 72, 153, 0.45)" if "Happiness" in pocket_name else "rgba(57, 231, 137, 0.25)"
                    badge_html = "<span style='color: #39E789; font-size: 0.72rem; font-weight: bold; background: rgba(57,231,137,0.12); border: 1px solid #39E789; padding: 2px 8px; border-radius: 4px;'>✅ โอนแล้ว</span>" if is_done else "<span style='color: #F59E0B; font-size: 0.72rem; font-weight: bold; background: rgba(245,158,11,0.12); border: 1px solid #F59E0B; padding: 2px 8px; border-radius: 4px;'>⏳ รอโอน</span>"
                    
                    card_html = f"""
                    <div class="pocket-card" style="border-color: {border_glow}; background: rgba(19, 23, 31, 0.75); padding: 1rem; margin-bottom: 0.75rem; text-align: center;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                            <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; font-weight: bold; color: #F1F5F9;">{pocket_name}</span>
                            {badge_html}
                        </div>
                        <div style="font-family: 'JetBrains Mono', monospace; font-size: 1.35rem; font-weight: bold; color: #39E789; margin: 4px 0;">฿{current_val:,.2f}</div>
                        <div style="font-size: 0.72rem; color: #64748B; margin-bottom: 8px;">พร้อมเพย์: <span style="color: #94A3B8; font-family: monospace;">{target_account}</span></div>
                        <div style="background: white; border-radius: 8px; padding: 6px; display: inline-block; margin-bottom: 6px;">
                            <img src="{qr_img_url}" width="135" height="135" style="display: block;" />
                        </div>
                    </div>
                    """
                    st.markdown(" ".join([line.strip() for line in card_html.split("\n") if line.strip()]), unsafe_allow_html=True)
                    
                    # Quick Copy Display (Option C)
                    btn_c1, btn_c2 = st.columns(2)
                    with btn_c1:
                        st.code(f"{current_val:.2f}", language="text")
                    with btn_c2:
                        st.code(target_account, language="text")
                        
                    # Toggle transfer complete button
                    if st.button("✅ มาร์กว่าโอนแล้ว" if not is_done else "↩️ ยกเลิกการโอน", key=f"hub_pay_toggle_{t['id']}_{active_month_str}", use_container_width=True):
                        st.session_state.monthly_records[active_month_str]["checklist"][t["id"]] = not is_done
                        save_data_auto()
                        st.rerun()
                        
        st.markdown("<br>", unsafe_allow_html=True)

    col_chk_list, col_chk_radial = st.columns([7, 3])
    
    with col_chk_list:
        # Glassmorphic central card
        st.markdown(f"""<div class="pocket-card pocket-border-green" style="padding: 1.5rem; background: rgba(19, 23, 31, 0.7); margin-bottom: 1.25rem;">
<div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(255,255,255,0.05); padding-bottom: 0.5rem;">
<div style="font-family: 'JetBrains Mono', monospace; font-size: 1.15rem; font-weight: bold; color: #39E789;">MONTHLY FINANCE CHECKLIST</div>
<div style="font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; color: #64748B; background: rgba(255,255,255,0.02); padding: 3px 10px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.05);">{active_month_str.upper()}</div>
</div>
</div>""", unsafe_allow_html=True)
        
        # Render dynamic checklist rows using Streamlit widgets
        for t in active_tasks:
            row_c1, row_c2, row_c3, row_c4 = st.columns([0.4, 4.2, 1.8, 1.6])
            
            # Checkbox state
            is_done = month_record["checklist"].get(t["id"], False)
            
            with row_c1:
                st.write("") # spacer
                new_done = st.checkbox("", value=is_done, key=f"run_chk_{t['id']}_{active_month_str}", label_visibility="collapsed")
                if new_done != is_done:
                    st.session_state.monthly_records[active_month_str]["checklist"][t["id"]] = new_done
                    save_data_auto()
                    st.rerun()
                    
            with row_c2:
                text_color = "#39E789" if t["badge_color"] == "#39E789" else "#EC4899"
                st.markdown(f"""<div style="line-height: 1.2; margin-top: 4px;">
<span style="font-family: 'JetBrains Mono', monospace; font-weight: bold; font-size: 0.9rem; color: {text_color};">{t['name']}</span><br>
<span style="font-size: 0.72rem; color: #64748B;">{t['desc']}</span>
</div>""", unsafe_allow_html=True)
                
            with row_c3:
                # Number input to override the actual payment
                current_actual = month_record["actual_payments"].get(t["pocket_name"], t["default_val"])
                new_actual = st.number_input(
                    "฿",
                    min_value=0.0,
                    value=float(current_actual),
                    step=100.0,
                    key=f"run_amt_{t['id']}_{active_month_str}",
                    label_visibility="collapsed"
                )
                if new_actual != current_actual:
                    st.session_state.monthly_records[active_month_str]["actual_payments"][t["pocket_name"]] = new_actual
                    save_data_auto()
                    st.rerun()
                    
            with row_c4:
                st.write("") # spacer
                # Completed/Pending Status Badges
                if new_done:
                    st.markdown(f"""<div style="text-align: center; margin-top: 4px;">
<span style="background: rgba(57, 231, 137, 0.08); color: #39E789; border: 1.2px solid #39E789; border-radius: 4px; padding: 2px 8px; font-size: 0.72rem; font-family: monospace; font-weight: bold;">Completed</span>
</div>""", unsafe_allow_html=True)
                else:
                    st.markdown(f"""<div style="text-align: center; margin-top: 4px;">
<span style="background: rgba(245, 158, 11, 0.08); color: #F59E0B; border: 1.2px solid #F59E0B; border-radius: 4px; padding: 2px 8px; font-size: 0.72rem; font-family: monospace; font-weight: bold;">Pending</span>
</div>""", unsafe_allow_html=True)
            st.markdown("<hr style='margin: 4px 0; border-color: rgba(255,255,255,0.02);'>", unsafe_allow_html=True)

    with col_chk_radial:
        # Calculate completion stats
        total_tasks = len(active_tasks)
        completed_tasks = sum([1 for t in active_tasks if month_record["checklist"].get(t["id"], False)])
        completion_pct = (completed_tasks / total_tasks * 100.0) if total_tasks > 0 else 0.0
        
        # Calculate monthly savings rate
        net_inflow = active_data["inflow"]
        saved_amt = active_data["p5_added"] + active_data["p6_added"]
        savings_rate = (saved_amt / net_inflow * 100.0) if net_inflow > 0 else 0.0
        
        # Custom radial dials matching mockup
        dash_offset_tasks = 283 - (283 * completion_pct / 100)
        dash_offset_savings = 283 - (283 * savings_rate / 100)
        
        radial_html = f"""<div class="pocket-card pocket-border-green" style="padding: 1rem; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; background: rgba(19, 23, 31, 0.7);">
<div style="text-align: center; margin-bottom: 0.75rem;">
<svg width="105" height="105" viewBox="0 0 120 120">
<circle cx="60" cy="60" r="45" fill="none" stroke="#22262F" stroke-width="8"/>
<circle cx="60" cy="60" r="45" fill="none" stroke="#39E789" stroke-width="8" stroke-dasharray="283" stroke-dashoffset="{dash_offset_tasks}" transform="rotate(-90 60 60)"/>
<text x="60" y="55" text-anchor="middle" fill="#F1F5F9" font-size="14" font-weight="bold">{completion_pct:.1f}%</text>
<text x="60" y="75" text-anchor="middle" fill="#64748B" font-size="9">{completed_tasks}/{total_tasks} Done</text>
</svg>
<div style="font-size: 0.72rem; color: #39E789; font-family: monospace; margin-top: 4px; font-weight: bold; letter-spacing: 0.05em;">TASKS COMPLETED</div>
</div>
<div style="text-align: center; margin-top: 0.75rem;">
<svg width="105" height="105" viewBox="0 0 120 120">
<circle cx="60" cy="60" r="45" fill="none" stroke="#22262F" stroke-width="8"/>
<circle cx="60" cy="60" r="45" fill="none" stroke="#34D399" stroke-width="8" stroke-dasharray="283" stroke-dashoffset="{dash_offset_savings}" transform="rotate(-90 60 60)"/>
<text x="60" y="55" text-anchor="middle" fill="#F1F5F9" font-size="14" font-weight="bold">{savings_rate:.1f}%</text>
<text x="60" y="75" text-anchor="middle" fill="#64748B" font-size="9">฿{saved_amt:,.0f} Saved</text>
</svg>
<div style="font-size: 0.72rem; color: #34D399; font-family: monospace; margin-top: 4px; font-weight: bold; letter-spacing: 0.05em;">SAVINGS RATE</div>
</div>
</div>"""
        st.markdown(radial_html, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📱 MAKE by KBank Cloud Pocket Allocation")
    
    # Render the 6 Pockets (2x3 Grid)
    grid_c1, grid_c2 = st.columns(2)
    
    with grid_c1:
        # P.1 Fuel & Fortress
        p1_details = f"""
        <div class="pocket-card pocket-border-green">
            <div class="pocket-header">
                <div class="pocket-title-group">
                    <span class="pocket-badge-id badge-p1">P.1</span>
                    <div>
                        <div class="pocket-title">Fuel & Fortress</div>
                        <div class="pocket-subtitle">Fixed Costs · ค่าใช้จ่ายคงที่</div>
                    </div>
                </div>
                <div class="pocket-amount amount-green">{active_data['p1']:,.0f} ฿</div>
            </div>
            <div class="pocket-phase-tag phase-tag-green">{"ส.ค.-ธ.ค. 26 โอนคงที่ 9,400 ฿" if active_month_idx < 5 else "ม.ค. 27+ เฟสปกติ ค่างวดรถเต็มจำนวน 13,670 ฿"}</div>
            <ul class="pocket-body-list">
                <li>🏠 ค่าเช่า / ค่าส่วนกลาง (1,000 ฿)</li>
                <li>📱 โทรศัพท์ + Internet (1,200 ฿)</li>
                <li>🚗 ค่างวดรถยนต์ (ช่วงแรก 4,300 ฿ / เฟสปกติ 8,570 ฿)</li>
                <li>💡 ค่าไฟฟ้ารายเดือนประจำ (1,400 ฿)</li>
                <li>🛡️ เบี้ยประกันและการให้คุณแม่ประจำ (1,500 ฿)</li>
            </ul>
        </div>
        """
        st.markdown(p1_details, unsafe_allow_html=True)
        
        # P.3 Kbnk Boss Fight
        kbnk_start = sum([d['Current Balance (฿)'] for d in liabilities_list if d['Payoff Priority'] == 1])
        kbnk_start_val = kbnk_start if kbnk_start > 0 else 26000.0
        kbnk_def_pct = ((kbnk_start_val - active_data['kbnk_balance']) / kbnk_start_val * 100) if kbnk_start_val > 0 else 100.0
        
        p3_details = f"""
        <div class="pocket-card pocket-border-red">
            <div class="pocket-header">
                <div class="pocket-title-group">
                    <span class="pocket-badge-id badge-p3">P.3</span>
                    <div>
                        <div class="pocket-title">Kbnk Boss Fight</div>
                        <div class="pocket-subtitle">บัตรเครดิต 16% · ต้องล้างให้ตาย!</div>
                    </div>
                </div>
                <div class="pocket-amount amount-red">{active_data['p3_payment']:,.0f} ฿</div>
            </div>
            <div class="pocket-phase-tag phase-tag-green">เป้าหมาย: ส.ค.-ธ.ค. 2026 · ล้างหนี้เป้าหมายหลัก</div>
            <div class="hp-bar-container">
                <div class="hp-label-group">
                    <span>Boss HP - หนี้เป้าหมายหลัก</span>
                    <span>{kbnk_def_pct:.1f}% Defeated</span>
                </div>
                <div class="hp-bar-bg">
                    <div class="hp-bar-fill" style="width: {kbnk_def_pct}%;"></div>
                </div>
                <div class="hp-label-group" style="margin-top: 4px;">
                    <span>฿{kbnk_start_val:,.0f} Starting</span>
                    <span>฿{active_data['kbnk_balance']:,.0f} Remaining</span>
                </div>
            </div>
            <div class="pocket-footer-tip">
                🎯 {f"โอนผ่อนชำระเพื่อถล่มบอสหนี้ดอกเบี้ยสูง" if active_data['kbnk_balance'] > 0 else "เสร็จศึก! บอส Kbnk ถูกล้างราบคาบเรียบร้อย"}
            </div>
        </div>
        """
        st.markdown(p3_details, unsafe_allow_html=True)
        
        # P.5 Emergency Parachute (Radial)
        p5_percentage = min(100.0, (active_data['savings_balance'] / 45000 * 100))
        dash_offset_p5 = 283 - (283 * p5_percentage / 100)
        
        p5_details = f"""
        <div class="pocket-card pocket-border-green">
            <div class="parachute-layout">
                <div>
                    <div class="pocket-header">
                        <div class="pocket-title-group">
                            <span class="pocket-badge-id badge-p5">P.5</span>
                            <div>
                                <div class="pocket-title">Emergency Parachute</div>
                                <div class="pocket-subtitle">เงินสำรองฉุกเฉิน · สะสมความปลอดภัย</div>
                            </div>
                        </div>
                    </div>
                    <div class="pocket-phase-tag phase-tag-green">รับโอน 80% ของรายรับเสริม + ยอดออมประจำ</div>
                    <ul class="pocket-body-list">
                        <li>🎯 เป้าหมายสะสม: 45,000 ฿</li>
                        <li>💰 ยอดสะสมปัจจุบัน: ฿{active_data['savings_balance']:,.2f}</li>
                        <li>⚡ เติมเพิ่มเดือนนี้: ฿{active_data['p5_added']:,.2f}</li>
                    </ul>
                </div>
                <div style="text-align: center;">
                    <svg width="100" height="100" viewBox="0 0 120 120">
                        <circle cx="60" cy="60" r="45" fill="none" stroke="#22262F" stroke-width="8"/>
                        <circle cx="60" cy="60" r="45" fill="none" stroke="#39E789" stroke-width="8" stroke-dasharray="283" stroke-dashoffset="{dash_offset_p5}" transform="rotate(-90 60 60)"/>
                        <text x="60" y="55" text-anchor="middle" fill="#F1F5F9" font-size="14" font-weight="bold">{p5_percentage:.1f}%</text>
                        <text x="60" y="75" text-anchor="middle" fill="#64748B" font-size="9">/ 45,000 ฿</text>
                    </svg>
                    <div style="font-size: 0.65rem; color: #39E789; font-family: monospace; margin-top: 4px;">EMERGENCY FILL</div>
                </div>
            </div>
        </div>
        """
        st.markdown(p5_details, unsafe_allow_html=True)

    with grid_c2:
        # P.2 Daily Ammo
        p2_note = "ส.ค.-ธ.ค. 26: บีบกระสุน 10,500 ฿" if active_month_idx < 5 else "ม.ค. 27+ คืนงบปกติ 12,000 ฿ เพื่อความสุขกินใช้"
        p2_details = f"""
        <div class="pocket-card pocket-border-green">
            <div class="pocket-header">
                <div class="pocket-title-group">
                    <span class="pocket-badge-id badge-p2">P.2</span>
                    <div>
                        <div class="pocket-title">Daily Ammo</div>
                        <div class="pocket-subtitle">Variable Costs · รายจ่ายกินใช้รายวัน</div>
                    </div>
                </div>
                <div class="pocket-amount amount-green">{active_data['p2']:,.0f} ฿</div>
            </div>
            <div class="pocket-phase-tag phase-tag-green">{p2_note}</div>
            <ul class="pocket-body-list">
                <li>🍜 ค่าอาหารและเครื่องดื่มประจำวัน</li>
                <li>⛽ ค่าน้ำมันและค่าเดินทางการทำงาน</li>
                <li>🛍️ งบช้อปปิ้งจิปาถะรายวัน</li>
                <li>🎬 งบผ่อนคลายความเหนื่อยล้าประจำสัปดาห์</li>
            </ul>
        </div>
        """
        st.markdown(p2_details, unsafe_allow_html=True)
        
        # P.4 Mom's Angel Investor
        p4_amount_str = "พักยอด" if active_data['p4_payment'] == 0 else f"{active_data['p4_payment']:,.0f} ฿"
        mom_debt_start = sum([d['Current Balance (฿)'] for d in liabilities_list if d['Payoff Priority'] == 2])
        mom_debt_val = mom_debt_start if mom_debt_start > 0 else 18000.0
        
        p4_details = f"""
        <div class="pocket-card pocket-border-pink">
            <div class="pocket-header">
                <div class="pocket-title-group">
                    <span class="pocket-badge-id badge-p4">P.4</span>
                    <div>
                        <div class="pocket-title">Mom's Angel Investor</div>
                        <div class="pocket-subtitle">คืนเงินคุณแม่ · 0% ดอกเบี้ยแบบเกลี่ยยอด</div>
                    </div>
                </div>
                <div class="pocket-amount amount-pink">{p4_amount_str}</div>
            </div>
            <div class="pocket-phase-tag phase-tag-pink">สถานะหนี้ทั้งหมด: {mom_debt_val:,.0f} ฿</div>
            <ul class="pocket-body-list">
                <li>💤 ช่วงแรก (ส.ค.-ธ.ค. 26): พักชำระ 0 ฿ เพื่อถล่มบัตรเครดิตก่อน</li>
                <li>🗓️ ตั้งแต่ ม.ค. 27: ทยอยคืนแบบเกลี่ยยอดเฉลี่ย 1,330 ฿/เดือน</li>
                <li>🛡️ จุดแข็ง: ไม่มีจ่ายงวดใหญ่ก้อนเดียว ช่วยลดความเครียดการเงิน</li>
            </ul>
        </div>
        """
        st.markdown(p4_details, unsafe_allow_html=True)
        
        # P.6 Happiness Tank (Radial)
        p6_pct = min(100.0, (active_data['happiness_balance'] / 10000 * 100)) # 10k target milestone
        dash_offset_p6 = 283 - (283 * p6_pct / 100)
        
        p6_details = f"""
        <div class="pocket-card pocket-border-magenta">
            <div class="parachute-layout">
                <div>
                    <div class="pocket-header">
                        <div class="pocket-title-group">
                            <span class="pocket-badge-id badge-p6">P.6</span>
                            <div>
                                <div class="pocket-title">Happiness Tank</div>
                                <div class="pocket-subtitle">เติมสุขครอบครัว · ของขวัญคนสำคัญ</div>
                            </div>
                        </div>
                    </div>
                    <div class="pocket-phase-tag phase-tag-magenta">รับโอน 20% ของรายรับเสริมฟรีแลนซ์โดยตรง</div>
                    <ul class="pocket-body-list">
                        <li>🎁 งบอิสระสำหรับความสุข: จ่ายได้ห้ามรู้สึกผิด</li>
                        <li>💰 ยอดสะสมความสุขปัจจุบัน: ฿{active_data['happiness_balance']:,.2f}</li>
                        <li>⚡ เติมเพิ่มเดือนนี้: ฿{active_data['p6_added']:,.2f}</li>
                    </ul>
                </div>
                <div style="text-align: center;">
                    <svg width="100" height="100" viewBox="0 0 120 120">
                        <circle cx="60" cy="60" r="45" fill="none" stroke="#22262F" stroke-width="8"/>
                        <circle cx="60" cy="60" r="45" fill="none" stroke="#EC4899" stroke-width="8" stroke-dasharray="283" stroke-dashoffset="{dash_offset_p6}" transform="rotate(-90 60 60)"/>
                        <text x="60" y="60" text-anchor="middle" fill="#F1F5F9" font-size="12" font-weight="bold">฿{active_data['happiness_balance']:,.0f}</text>
                    </svg>
                    <div style="font-size: 0.65rem; color: #EC4899; font-family: monospace; margin-top: 4px;">JOY BALANCE</div>
                </div>
            </div>
        </div>
        """
        st.markdown(p6_details, unsafe_allow_html=True)

# ==========================================
# RENDER TAB 3: LIABILITIES & WEALTH CHARTS
# ==========================================
with tab3_container:
    st.subheader("💳 เส้นทางการชำระหนี้และการเติบโตพอร์ต")
    
    col_c1, col_c2 = st.columns(2)
    
    with col_c1:
        st.markdown("#### Liabilities Decay Chart (เส้นทางเคลียร์หนี้สะสม)")
        fig_debt_decay = go.Figure()
        
        age_line = [current_age + (idx/12) for idx in range(18)]
        
        # Color mapping for key charts
        color_map = {
            "Total Combined Debt": "#F97316",
            "P.3 Kbnk Boss Fight": "#EF4444",
            "P.4 Mom's Angel Investor": "#D946EF",
            "Car Loan": "#3B82F6"
        }
        
        for name in curves:
            color = color_map.get(name, None)
            is_total = name == "Total Combined Debt"
            line_style = dict(color=color, width=3, dash='dash') if is_total else dict(color=color, width=2)
            fig_debt_decay.add_trace(go.Scatter(x=age_line, y=curves[name], mode='lines', name=name, line=line_style))
        
        fig_debt_decay.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(family="JetBrains Mono, monospace", color="#F1F5F9"),
            xaxis=dict(title="Age (อายุ)", gridcolor="rgba(255,255,255,0.03)"),
            yaxis=dict(title="Remaining Balance (บาท)", gridcolor="rgba(255,255,255,0.03)"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_debt_decay, use_container_width=True)
        
    with col_c2:
        st.markdown("#### Emergency Fund & Happiness Growth (เงินสะสมตามแผน)")
        fig_sav_grow = go.Figure()
        
        fig_sav_grow.add_trace(go.Scatter(
            x=age_line, 
            y=savings_curve, 
            mode='lines', 
            name='P.5 Emergency Parachute', 
            line=dict(color='#39E789', width=3),
            fill='tozeroy',
            fillcolor='rgba(57, 231, 137, 0.05)'
        ))
        
        fig_sav_grow.add_trace(go.Scatter(
            x=age_line, 
            y=happiness_curve, 
            mode='lines', 
            name='P.6 Happiness Tank', 
            line=dict(color='#EC4899', width=2),
            fill='tozeroy',
            fillcolor='rgba(236, 72, 153, 0.03)'
        ))
        
        fig_sav_grow.add_trace(go.Scatter(
            x=age_line, 
            y=[45000]*18, 
            mode='lines', 
            name='Min Emergency Target (฿45K)', 
            line=dict(color='#EF4444', width=1, dash='dot')
        ))
        
        fig_sav_grow.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(family="JetBrains Mono, monospace", color="#F1F5F9"),
            xaxis=dict(title="Age (อายุ)", gridcolor="rgba(255,255,255,0.03)"),
            yaxis=dict(title="Accumulated Balance (บาท)", gridcolor="rgba(255,255,255,0.03)"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_sav_grow, use_container_width=True)

# ==========================================
# RENDER TAB 4: RETIREMENT MASTER PLAN
# ==========================================
with tab4_container:
    st.subheader("🌌 แผนเกษียณเป้าหมาย (Retirement Master Plan)")
    
    # Simulate forward to target retirement age
    years_to_retire = retire_age - current_age
    total_simulation_months = int(years_to_retire * 12)
    
    # Base retirement target corpus on Phase C baseline expenses (25,670 ฿/month)
    base_annual_expenses_retire = 25670.0 * 12
    projected_annual_expenses_retire = base_annual_expenses_retire * ((1 + inflation_rate) ** years_to_retire)
    required_corpus = projected_annual_expenses_retire / 0.04
    
    wealth_history = [0.0]
    ages_history = [current_age]
    
    # 1. First 18 months come directly from our detailed Cloud Pockets simulation (P.5 only, P.6 is spent)
    for m in range(1, min(18, total_simulation_months) + 1):
        wealth_history.append(simulationData[m - 1]["savings_balance"])
        ages_history.append(current_age + (m / 12))
        
    # 2. Months 19 onwards compound with the snowball effect (debts cleared)
    portfolio = simulationData[-1]["savings_balance"] if total_simulation_months >= 18 else 0.0
    for m in range(19, total_simulation_months + 1):
        year_idx = (m - 1) // 12
        # Inflate Phase C expenses (25,670 ฿)
        current_expenses_inflated = 25670.0 * ((1 + inflation_rate) ** year_idx)
        # 80% freelance is saved in compounding portfolio, 20% is consumed as happiness
        monthly_contribution = max(0.0, monthly_income + (supp_inflow * 0.80) - current_expenses_inflated)
        portfolio = (portfolio + monthly_contribution) * (1 + (inv_return_rate / 12))
        wealth_history.append(portfolio)
        ages_history.append(current_age + (m / 12))
        
    # Generate target corpus curve
    target_corpus_history = []
    for m in range(total_simulation_months + 1):
        y = m / 12
        inflated_target = (base_annual_expenses_retire * ((1 + inflation_rate) ** y)) / 0.04
        target_corpus_history.append(inflated_target)
        
    final_wealth = wealth_history[-1]
    is_success = final_wealth >= required_corpus
    wealth_gap = required_corpus - final_wealth
    
    col_ret1, col_ret2, col_ret3 = st.columns(3)
    with col_ret1:
        st.metric(label="Required Retirement Target", value=f"฿{required_corpus:,.2f}")
    with col_ret2:
        st.metric(label="Projected Portfolio Value", value=f"฿{final_wealth:,.2f}")
    with col_ret3:
        if is_success:
            st.metric(label="Verdict Status", value="SUCCESS", delta=f"฿{abs(wealth_gap):,.2f}")
        else:
            st.metric(label="Verdict Status", value="DEFICIT", delta=f"-฿{wealth_gap:,.2f}", delta_color="inverse")
            
    # Chart
    fig_master = go.Figure()
    fig_master.add_trace(go.Scatter(x=ages_history, y=wealth_history, mode='lines', name='Projected Portfolio Value', line=dict(color='#39E789', width=3), fill='tozeroy', fillcolor='rgba(57, 231, 137, 0.05)'))
    fig_master.add_trace(go.Scatter(x=ages_history, y=target_corpus_history, mode='lines', name='Target Corpus Line', line=dict(color='#EF4444', width=2, dash='dash')))
    
    fig_master.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="JetBrains Mono, monospace", color="#F1F5F9"),
        xaxis=dict(title="Age (อายุ)", gridcolor="rgba(255,255,255,0.03)"),
        yaxis=dict(title="Asset Value (บาท)", gridcolor="rgba(255,255,255,0.03)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
    )
    st.plotly_chart(fig_master, use_container_width=True)
