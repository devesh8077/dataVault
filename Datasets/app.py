"""
dataVault (Cloud-Ready + Auto-Setup + Bronze & Silver Full Tabs + Dataset Clear + Quality + Gold Download + History)
CSV files -> Bronze (raw) -> Silver (clean) -> Gold (final)
DESIGN UPDATE: Velocity-style neon dark UI (only theme / CSS / hero changed, all logic untouched)
"""
import io
import os
from datetime import datetime

import pandas as pd
import psycopg2
import streamlit as st

st.set_page_config(
    page_title="dataVault | Modern Data Warehouse",
    page_icon="🗄️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------
# 1. SETTINGS: database details & backup folder
# ---------------------------------------------------------------
DB = dict(host="localhost", dbname="datavault", user="postgres", password="admin", port="5432")

HISTORY_DIR = "upload_history"
os.makedirs(HISTORY_DIR, exist_ok=True)

FILES = {
    "cust_info.csv": "crm_cust_info",
    "prd_info.csv": "crm_prd_info",
    "sales_details.csv": "crm_sales_details",
    "cust_az12.csv": "erp_cust_az12",
    "loc_a101.csv": "erp_loc_a101",
    "px_cat_g1v2.csv": "erp_px_cat_g1v2",
}

DATASET_LABELS = {
    "CRM Customers": "crm_cust_info",
    "CRM Products": "crm_prd_info",
    "CRM Sales": "crm_sales_details",
    "ERP Demographics": "erp_cust_az12",
    "ERP Locations": "erp_loc_a101",
    "ERP Categories": "erp_px_cat_g1v2",
}

# ---------------------------------------------------------------
# 2. THEMES
# ---------------------------------------------------------------
T = {
    "bg": "#0A0A0A", "surface": "#161616", "sidebar": "#0D0D0D",
    "border": "#262626", "border_strong": "#3A3A3A",
    "text": "#FFFFFF", "muted": "#9A9A9A",
    "primary": "#C6FF00", "primary-text": "#C6FF00", "primary-soft": "#1C2400",
    "cta": "#C6FF00", "cta-hover": "#DFFF5C", "cta-text": "#0A0A0A",
    "shadow": "0 0 0 1px rgba(198,255,0,.06), 0 8px 24px rgba(0,0,0,.45)",
    "ok": "#C6FF00", "ok-bg": "rgba(198,255,0,.10)",
}
IS_NEON = True

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,400;0,500;0,600;0,700;0,800;0,900;1,800;1,900&display=swap');
:root {{
  --bg:{T.get('bg', '#0A0A0A')}; --surface:{T.get('surface', '#161616')}; --sidebar:{T.get('sidebar', '#0D0D0D')};
  --border:{T.get('border', '#262626')}; --border_strong:{T.get('border_strong', '#3A3A3A')};
  --text:{T.get('text', '#FFFFFF')}; --muted:{T.get('muted', '#9A9A9A')};
  --primary:{T.get('primary', '#C6FF00')};
  --primary-text:{T.get('primary-text') or T.get('primary_text') or '#C6FF00'};
  --primary-soft:{T.get('primary-soft') or T.get('primary_soft') or '#1C2400'};
  --cta:{T.get('cta', '#C6FF00')};
  --cta-hover:{T.get('cta-hover') or T.get('cta_hover') or '#DFFF5C'};
  --cta-text:{T.get('cta-text') or T.get('cta_text') or '#0A0A0A'};
  --shadow:{T.get('shadow', '0 1px 3px rgba(0,0,0,.4)')};
  --ok:{T.get('ok', '#C6FF00')};
  --ok-bg:{T.get('ok-bg') or T.get('ok_bg') or 'rgba(198,255,0,.10)'};
  --hero-bg:{'#0F0F0F' if IS_NEON else T.get('primary', '#1D4ED8')};
  --hero-accent:{'#C6FF00' if IS_NEON else '#FFFFFF'};
  --hero-fg:#FFFFFF;
  --hero-muted:rgba(255,255,255,.72);
}}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<style>
html, body, .stApp { font-family:'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif; }
.stApp { background:var(--bg); color:var(--text); }
.block-container { padding-top:1.4rem; max-width:1400px; }
#MainMenu, footer { visibility:hidden; }
header[data-testid="stHeader"] { background:transparent; }
hr { border-color:var(--border) !important; }

h1, h2, h3, h4, h5, h6,
.stApp [data-testid="stMarkdown"] p, .stApp [data-testid="stMarkdown"] li,
.stApp [data-testid="stWidgetLabel"] p { color:var(--text); }
h2, h3 { font-weight:800 !important; letter-spacing:-0.02em; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color:var(--muted) !important; }

section[data-testid="stSidebar"] { background:var(--sidebar); border-right:1px solid var(--border); }

/* ---------- TOP BRAND BAR ---------- */
.topbar { display:flex; align-items:center; justify-content:space-between; padding:6px 4px 18px 4px;
  border-bottom:1px solid var(--border); margin-bottom:26px; }
.brand { font-size:1.7rem; font-weight:900; font-style:italic; letter-spacing:-0.03em; color:var(--text); margin:0; }
.brand span { color:var(--hero-accent-top, var(--primary-text)); }
.topbar-badge { background:var(--cta); color:var(--cta-text); font-weight:800; font-size:.82rem;
  padding:10px 18px; border-radius:8px; letter-spacing:.02em; box-shadow:0 0 22px rgba(198,255,0,.28); }

/* ---------- HERO ---------- */
.hero { background:var(--hero-bg); border:1px solid var(--border); border-radius:20px; padding:44px 44px 36px 44px;
  margin-bottom:28px; box-shadow:var(--shadow); position:relative; overflow:hidden; }
.hero::before { content:""; position:absolute; top:-120px; right:-80px; width:520px; height:520px; border-radius:50%;
  background:radial-gradient(circle, rgba(198,255,0,.14) 0%, rgba(198,255,0,0) 65%); pointer-events:none; }
.hero-grid { display:grid; grid-template-columns:1.15fr 1fr; gap:36px; align-items:center; position:relative; z-index:1; }
.hero p.hero-title { font-size:4rem; line-height:.98; font-weight:900; margin:0; color:var(--hero-fg) !important;
  letter-spacing:-0.035em; text-transform:uppercase; }
.hero p.hero-title em { font-style:normal; color:var(--hero-accent) !important; display:block; }
.hero p.hero-sub { font-size:1.12rem; line-height:1.55; margin:20px 0 0 0; color:var(--hero-muted) !important; max-width:520px; }
.hero-chips { display:flex; flex-wrap:wrap; gap:12px; margin-top:26px; }
.chip { display:flex; align-items:center; gap:12px; background:rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.14);
  border-radius:12px; padding:12px 16px; }
.chip-ring { width:40px; height:40px; border-radius:50%; border:3px solid var(--hero-accent); display:flex; align-items:center;
  justify-content:center; font-weight:800; font-size:.9rem; color:#FFFFFF; flex-shrink:0; }
.chip b { display:block; color:#FFFFFF; font-size:.92rem; font-weight:700; line-height:1.2; }
.chip small { color:rgba(255,255,255,.6); font-size:.78rem; }

/* right side: stacked "phone" panels */
.hero-right { display:flex; gap:16px; justify-content:center; align-items:flex-start; }
.phone { background:#1A1A1A; border:5px solid #2B2B2B; border-radius:30px; padding:18px 16px; width:230px;
  box-shadow:0 20px 40px rgba(0,0,0,.5); }
.phone.offset { margin-top:36px; }
.phone-head { display:flex; align-items:center; gap:10px; margin-bottom:14px; }
.phone-icon { width:34px; height:34px; border-radius:50%; background:rgba(198,255,0,.16); color:#C6FF00;
  display:flex; align-items:center; justify-content:center; font-size:1rem; }
.phone-head b { color:#FFFFFF; font-size:.98rem; font-weight:800; line-height:1.15; }
.big-num { text-align:center; font-size:3.3rem; font-weight:900; color:#C6FF00; line-height:1; margin:6px 0 2px 0;
  text-shadow:0 0 22px rgba(198,255,0,.45); }
.big-lbl { text-align:center; color:#9A9A9A; font-size:.78rem; font-weight:700; letter-spacing:.12em; margin-bottom:14px; }
.bars { display:flex; align-items:flex-end; gap:4px; height:78px; }
.bars i { flex:1; background:#C6FF00; border-radius:2px; display:block; }
.layer-row { display:flex; align-items:center; gap:12px; background:#101010; border:1px solid #2A2A2A; border-radius:14px;
  padding:12px 12px; margin-bottom:10px; }
.layer-row.hl { background:#232B08; border-color:rgba(198,255,0,.45); }
.layer-dot { width:32px; height:32px; border-radius:50%; background:#C6FF00; color:#0A0A0A; font-weight:900; display:flex;
  align-items:center; justify-content:center; font-size:.9rem; flex-shrink:0; }
.layer-row b { color:#FFFFFF; font-size:.92rem; display:block; line-height:1.2; }
.layer-row small { color:#9A9A9A; font-size:.74rem; }
.layer-row.hl b { color:#C6FF00; }

/* ---------- SECTION HEADING ---------- */
.section-head { text-align:center; margin:6px 0 20px 0; }
.section-head p { font-size:2rem; font-weight:900; color:var(--text) !important; margin:0; text-transform:uppercase;
  letter-spacing:-0.02em; }
.section-head p em { font-style:normal; color:var(--primary-text) !important; }

/* ---------- METRICS ---------- */
div[data-testid="stMetric"] { background:var(--surface); border:1px solid var(--border); border-radius:14px;
  padding:16px 20px; box-shadow:var(--shadow); }
div[data-testid="stMetric"] label, div[data-testid="stMetricLabel"] p { color:var(--muted) !important; font-weight:500 !important; }
div[data-testid="stMetricValue"] { color:var(--primary-text) !important; font-weight:800 !important; font-size:1.8rem !important; }

/* ---------- BUTTONS ---------- */
button[kind="primary"], button[data-testid="stBaseButton-primary"] {
  background:var(--cta) !important; border:1px solid var(--cta) !important; border-radius:10px !important;
  font-weight:800 !important; box-shadow:0 0 20px rgba(198,255,0,.18) !important; text-transform:uppercase; letter-spacing:.02em; }
button[kind="primary"] p, button[data-testid="stBaseButton-primary"] p { color:var(--cta-text) !important; font-weight:800 !important; }
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover {
  background:var(--cta-hover) !important; border-color:var(--cta-hover) !important; transform:translateY(-1px); }

button[kind="secondary"], button[data-testid="stBaseButton-secondary"] {
  background:var(--surface) !important; border:1px solid var(--border_strong) !important;
  border-radius:10px !important; font-weight:700 !important; }
button[kind="secondary"] p, button[data-testid="stBaseButton-secondary"] p { color:var(--primary-text) !important; }
button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover { border-color:var(--primary-text) !important; }
button:focus-visible { outline:2px solid var(--primary-text) !important; outline-offset:2px; }

/* ---------- TABS (nav bar; works with new + old Streamlit tab markup) ---------- */
[data-testid="stTabs"] [role="tablist"], .stTabs [data-baseweb="tab-list"] {
  gap:14px !important; background:var(--surface) !important; border:1px solid var(--border) !important;
  padding:10px !important; border-radius:16px !important; margin-bottom:18px !important;
  box-shadow:var(--shadow); overflow-x:auto !important; }
[data-testid="stTabs"] [role="tablist"]::after { display:none !important; }
[data-testid="stTabs"] .react-aria-SelectionIndicator,
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display:none !important; }

[data-testid="stTab"], [data-testid="stTabs"] [role="tab"] {
  flex:1 1 0; min-width:max-content; display:flex !important; align-items:center !important; justify-content:center !important;
  text-align:center; white-space:nowrap !important; height:auto !important; padding:16px 22px !important;
  border-radius:12px !important; background:transparent !important; border:1px solid transparent !important;
  color:#FFFFFF !important; font-family:'Inter', system-ui, sans-serif !important;
  font-size:1.12rem !important; font-weight:700 !important; letter-spacing:0; line-height:1.2 !important;
  outline:none !important; box-shadow:none !important; transition:background .15s, border-color .15s, color .15s; }
[data-testid="stTab"] *, [data-testid="stTabs"] [role="tab"] * {
  color:inherit !important; font-size:inherit !important; font-weight:inherit !important;
  font-family:inherit !important; margin:0 !important; line-height:inherit !important; }

[data-testid="stTab"][data-hovered], [data-testid="stTab"]:hover, [data-testid="stTabs"] [role="tab"]:hover {
  background:var(--primary-soft) !important; border-color:var(--primary-text) !important; color:var(--primary-text) !important; }
[data-testid="stTab"][data-focus-visible], [data-testid="stTab"]:focus { outline:none !important; box-shadow:none !important; }

[data-testid="stTab"][data-selected], [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
  background:var(--cta) !important; border-color:var(--cta) !important; color:var(--cta-text) !important;
  font-weight:800 !important; box-shadow:0 0 22px rgba(198,255,0,.35) !important; }
[data-testid="stTabPanel"], .stTabs [data-baseweb="tab-panel"] { padding-top:18px !important; }

/* ---------- TOOLBAR ROW (status + refresh) ---------- */
.status-wrap { display:flex; justify-content:flex-end; align-items:center; min-height:42px; }

/* ---------- SIDEBAR REMOVED: full-width page ---------- */
section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"],
[data-testid="stSidebarNav"] { display:none !important; }

/* ---------- INPUTS ---------- */
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div, .stDateInput input, .stTextInput input {
  background:var(--surface) !important; border-color:var(--border) !important; border-radius:10px !important; }
div[data-baseweb="select"] *, .stDateInput input, .stTextInput input { color:var(--text); }
div[data-baseweb="popover"] ul, div[data-baseweb="popover"] > div { background:var(--surface) !important; }
li[role="option"] { color:var(--text) !important; }
li[role="option"]:hover, li[aria-selected="true"] { background:var(--primary-soft) !important; }

div[data-testid="stFileUploaderDropzone"] { background:var(--surface) !important; border:1.5px dashed var(--border_strong);
  border-radius:16px; padding:28px; }
div[data-testid="stFileUploaderDropzone"]:hover { border-color:var(--primary-text); }
div[data-testid="stFileUploaderDropzone"] span, div[data-testid="stFileUploaderDropzone"] small { color:var(--muted) !important; }
div[data-testid="stFileUploaderFile"], div[data-testid="stFileUploaderFile"] * { color:var(--text) !important; }

div[data-testid="stVerticalBlockBorderWrapper"] { background:var(--surface); border-color:var(--border) !important; border-radius:14px; }
div[data-testid="stDataFrame"] { border:1px solid var(--border); border-radius:12px; overflow:hidden; }
div[data-testid="stAlert"], div[data-testid="stAlert"] p { color:var(--text) !important; }

.status-pill { display:inline-block; padding:5px 12px; border-radius:999px; background:var(--ok-bg);
  border:1px solid var(--ok); color:var(--ok); font-size:0.82rem; font-weight:700; }

div[data-baseweb="select"] > div:focus-within, div[data-baseweb="input"] > div:focus-within {
  border-color:var(--primary-text) !important; box-shadow:0 0 0 1px var(--primary-text) !important; }

/* ---------- FORCE DARK + LIME (replaces config.toml) ---------- */
:root, html, body { color-scheme:dark; }
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stBottom"] { background:var(--bg) !important; }
[data-testid="stToolbar"], [data-testid="stDecoration"] { background:transparent !important; }
[data-testid="stSpinner"] i, .stSpinner > div { border-top-color:var(--primary-text) !important; }
[data-baseweb="checkbox"] > div:first-child, [data-baseweb="radio"] > div:first-child { border-color:var(--primary-text) !important; }
a, a:visited { color:var(--primary-text) !important; }
::selection { background:var(--primary-text); color:#0A0A0A; }
div[data-testid="stToast"] { background:var(--surface) !important; border:1px solid var(--primary-text); }

/* ---------- RESPONSIVE ---------- */
@media (max-width: 980px) {
  .hero { padding:28px 22px; }
  .hero-grid { grid-template-columns:1fr; }
  .hero p.hero-title { font-size:2.6rem; }
  .hero-right { justify-content:flex-start; overflow-x:auto; }
  .phone { width:210px; flex-shrink:0; }
  .topbar-badge { display:none; }
  [data-testid="stTab"] { min-width:max-content; padding:12px 14px !important; font-size:1rem !important; }
}
@media (prefers-reduced-motion: reduce) { * { transition:none !important; } }
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------
# 3. DATABASE HELPERS & AUTO-SETUP
# ---------------------------------------------------------------
def connect():
    try:
        if "DATABASE_URL" in st.secrets:
            return psycopg2.connect(st.secrets["DATABASE_URL"])
    except Exception:
        pass
    return psycopg2.connect(**DB)


@st.cache_resource
def init_db():
    """Creates Bronze, Silver, Gold schemas, tables, procedure & views safely if they don't exist."""
    setup_sql = """
    CREATE SCHEMA IF NOT EXISTS bronze;
    CREATE SCHEMA IF NOT EXISTS silver;
    CREATE SCHEMA IF NOT EXISTS gold;

    CREATE TABLE IF NOT EXISTS bronze.crm_cust_info (
        cst_id INT, cst_key VARCHAR(50), cst_firstname VARCHAR(50),
        cst_lastname VARCHAR(50), cst_marital_status VARCHAR(50),
        cst_gndr VARCHAR(50), cst_create_date DATE
    );
    CREATE TABLE IF NOT EXISTS bronze.crm_prd_info (
        prd_id INT, prd_key VARCHAR(50), prd_nm VARCHAR(100),
        prd_cost INT, prd_line VARCHAR(50),
        prd_start_dt TIMESTAMP, prd_end_dt TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS bronze.crm_sales_details (
        sls_ord_num VARCHAR(50), sls_prd_key VARCHAR(50), sls_cust_id INT,
        sls_order_dt INT, sls_ship_dt INT, sls_due_dt INT,
        sls_sales INT, sls_quantity INT, sls_price INT
    );
    CREATE TABLE IF NOT EXISTS bronze.erp_cust_az12 (
        cid VARCHAR(50), bdate DATE, gen VARCHAR(50)
    );
    CREATE TABLE IF NOT EXISTS bronze.erp_loc_a101 (
        cid VARCHAR(50), cntry VARCHAR(50)
    );
    CREATE TABLE IF NOT EXISTS bronze.erp_px_cat_g1v2 (
        id VARCHAR(50), cat VARCHAR(50), subcat VARCHAR(50), maintenance VARCHAR(50)
    );
    CREATE TABLE IF NOT EXISTS bronze.upload_history (
        upload_id SERIAL PRIMARY KEY, file_name VARCHAR(255), target_table VARCHAR(100),
        rows_loaded INT, saved_file_path TEXT, status VARCHAR(100),
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS silver.crm_cust_info (
        cst_id INT, cst_key VARCHAR(50), cst_firstname VARCHAR(50),
        cst_lastname VARCHAR(50), cst_marital_status VARCHAR(50),
        cst_gndr VARCHAR(50), cst_create_date DATE,
        dwh_create_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS silver.crm_prd_info (
        prd_id INT, cat_id VARCHAR(50), prd_key VARCHAR(50), prd_nm VARCHAR(100),
        prd_cost INT, prd_line VARCHAR(50), prd_start_dt DATE, prd_end_dt DATE,
        dwh_create_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS silver.crm_sales_details (
        sls_ord_num VARCHAR(50), sls_prd_key VARCHAR(50), sls_cust_id INT,
        sls_order_dt DATE, sls_ship_dt DATE, sls_due_dt DATE,
        sls_sales INT, sls_quantity INT, sls_price INT,
        dwh_create_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS silver.erp_cust_az12 (
        cid VARCHAR(50), bdate DATE, gen VARCHAR(50),
        dwh_create_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS silver.erp_loc_a101 (
        cid VARCHAR(50), cntry VARCHAR(50),
        dwh_create_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS silver.erp_px_cat_g1v2 (
        id VARCHAR(50), cat VARCHAR(50), subcat VARCHAR(50), maintenance VARCHAR(50),
        dwh_create_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE OR REPLACE PROCEDURE silver.load_silver()
    LANGUAGE plpgsql
    AS $$
    BEGIN
        TRUNCATE TABLE silver.crm_cust_info;
        INSERT INTO silver.crm_cust_info (
            cst_id, cst_key, cst_firstname, cst_lastname,
            cst_marital_status, cst_gndr, cst_create_date
        )
        SELECT
            cst_id, cst_key, TRIM(cst_firstname), TRIM(cst_lastname),
            CASE WHEN UPPER(TRIM(cst_marital_status)) = 'S' THEN 'Single'
                 WHEN UPPER(TRIM(cst_marital_status)) = 'M' THEN 'Married'
                 ELSE 'n/a' END,
            CASE WHEN UPPER(TRIM(cst_gndr)) = 'F' THEN 'Female'
                 WHEN UPPER(TRIM(cst_gndr)) = 'M' THEN 'Male'
                 ELSE 'n/a' END,
            cst_create_date
        FROM (
            SELECT *, ROW_NUMBER() OVER (PARTITION BY cst_id ORDER BY cst_create_date DESC) AS flag_last
            FROM bronze.crm_cust_info WHERE cst_id IS NOT NULL
        ) t WHERE flag_last = 1;

        TRUNCATE TABLE silver.crm_prd_info;
        INSERT INTO silver.crm_prd_info (
            prd_id, cat_id, prd_key, prd_nm, prd_cost, prd_line, prd_start_dt, prd_end_dt
        )
        SELECT
            prd_id,
            REPLACE(SUBSTRING(prd_key FROM 1 FOR 5), '-', '_'),
            SUBSTRING(prd_key FROM 7),
            prd_nm, COALESCE(prd_cost, 0),
            CASE UPPER(TRIM(prd_line))
                WHEN 'M' THEN 'Mountain' WHEN 'R' THEN 'Road'
                WHEN 'S' THEN 'Other Sales' WHEN 'T' THEN 'Touring'
                ELSE 'n/a' END,
            prd_start_dt::DATE,
            (LEAD(prd_start_dt) OVER (PARTITION BY prd_key ORDER BY prd_start_dt) - INTERVAL '1 day')::DATE
        FROM bronze.crm_prd_info;

        TRUNCATE TABLE silver.crm_sales_details;
        INSERT INTO silver.crm_sales_details (
            sls_ord_num, sls_prd_key, sls_cust_id,
            sls_order_dt, sls_ship_dt, sls_due_dt,
            sls_sales, sls_quantity, sls_price
        )
        SELECT
            sls_ord_num, sls_prd_key, sls_cust_id,
            CASE WHEN sls_order_dt = 0 OR LENGTH(sls_order_dt::TEXT) != 8 THEN NULL ELSE TO_DATE(sls_order_dt::TEXT, 'YYYYMMDD') END,
            CASE WHEN sls_ship_dt = 0 OR LENGTH(sls_ship_dt::TEXT) != 8 THEN NULL ELSE TO_DATE(sls_ship_dt::TEXT, 'YYYYMMDD') END,
            CASE WHEN sls_due_dt = 0 OR LENGTH(sls_due_dt::TEXT) != 8 THEN NULL ELSE TO_DATE(sls_due_dt::TEXT, 'YYYYMMDD') END,
            CASE WHEN sls_sales IS NULL OR sls_sales <= 0 OR sls_sales != sls_quantity * ABS(sls_price) THEN sls_quantity * ABS(sls_price) ELSE sls_sales END,
            sls_quantity,
            CASE WHEN sls_price IS NULL OR sls_price <= 0 THEN sls_sales / NULLIF(sls_quantity, 0) ELSE sls_price END
        FROM bronze.crm_sales_details;

        TRUNCATE TABLE silver.erp_cust_az12;
        INSERT INTO silver.erp_cust_az12 (cid, bdate, gen)
        SELECT
            CASE WHEN cid LIKE 'NAS%' THEN SUBSTRING(cid FROM 4) ELSE cid END,
            CASE WHEN bdate > CURRENT_DATE THEN NULL ELSE bdate END,
            CASE WHEN UPPER(TRIM(gen)) IN ('F', 'FEMALE') THEN 'Female'
                 WHEN UPPER(TRIM(gen)) IN ('M', 'MALE') THEN 'Male'
                 ELSE 'n/a' END
        FROM bronze.erp_cust_az12;

        TRUNCATE TABLE silver.erp_loc_a101;
        INSERT INTO silver.erp_loc_a101 (cid, cntry)
        SELECT
            REPLACE(cid, '-', ''),
            CASE WHEN TRIM(cntry) = 'DE' THEN 'Germany'
                 WHEN TRIM(cntry) IN ('US', 'USA') THEN 'United States'
                 WHEN TRIM(cntry) = '' OR cntry IS NULL THEN 'n/a'
                 ELSE TRIM(cntry) END
        FROM bronze.erp_loc_a101;

        TRUNCATE TABLE silver.erp_px_cat_g1v2;
        INSERT INTO silver.erp_px_cat_g1v2 (id, cat, subcat, maintenance)
        SELECT id, cat, subcat, maintenance FROM bronze.erp_px_cat_g1v2;
    END;
    $$;

    CREATE OR REPLACE VIEW gold.dim_customers AS
    SELECT
        ROW_NUMBER() OVER (ORDER BY ci.cst_id) AS customer_key,
        ci.cst_id AS customer_id, ci.cst_key AS customer_number,
        ci.cst_firstname AS first_name, ci.cst_lastname AS last_name,
        la.cntry AS country, ci.cst_marital_status AS marital_status,
        CASE WHEN ci.cst_gndr != 'n/a' THEN ci.cst_gndr ELSE COALESCE(ca.gen, 'n/a') END AS gender,
        ca.bdate AS birthdate, ci.cst_create_date AS create_date
    FROM silver.crm_cust_info ci
    LEFT JOIN silver.erp_cust_az12 ca ON ci.cst_key = ca.cid
    LEFT JOIN silver.erp_loc_a101  la ON ci.cst_key = la.cid;

    CREATE OR REPLACE VIEW gold.dim_products AS
    SELECT
        ROW_NUMBER() OVER (ORDER BY pn.prd_start_dt, pn.prd_key) AS product_key,
        pn.prd_id AS product_id, pn.prd_key AS product_number, pn.prd_nm AS product_name,
        pn.cat_id AS category_id, pc.cat AS category, pc.subcat AS subcategory,
        pc.maintenance AS maintenance, pn.prd_cost AS cost,
        pn.prd_line AS product_line, pn.prd_start_dt AS start_date
    FROM silver.crm_prd_info pn
    LEFT JOIN silver.erp_px_cat_g1v2 pc ON pn.cat_id = pc.id
    WHERE pn.prd_end_dt IS NULL;

    CREATE OR REPLACE VIEW gold.fact_sales AS
    SELECT
        sd.sls_ord_num AS order_number, pr.product_key AS product_key, cu.customer_key AS customer_key,
        sd.sls_order_dt AS order_date, sd.sls_ship_dt AS shipping_date, sd.sls_due_dt AS due_date,
        sd.sls_sales AS sales_amount, sd.sls_quantity AS quantity, sd.sls_price AS price
    FROM silver.crm_sales_details sd
    LEFT JOIN gold.dim_products  pr ON sd.sls_prd_key = pr.product_number
    LEFT JOIN gold.dim_customers cu ON sd.sls_cust_id = cu.customer_id;
    """
    conn = connect()
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(setup_sql)
    finally:
        conn.close()
    return True


@st.cache_data(ttl=60)
def read(query):
    conn = connect()
    try:
        return pd.read_sql(query, conn)
    finally:
        conn.close()


def load_csv(file, table):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_path = os.path.abspath(os.path.join(HISTORY_DIR, f"{timestamp}_{file.name}"))

    raw_bytes = file.getvalue()
    with open(saved_path, "wb") as f:
        f.write(raw_bytes)

    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute(f"TRUNCATE TABLE bronze.{table};")
            text = raw_bytes.decode("utf-8-sig", errors="replace")
            cur.copy_expert(f"COPY bronze.{table} FROM STDIN WITH (FORMAT csv, HEADER true)", io.StringIO(text))
            cur.execute(f"SELECT COUNT(*) FROM bronze.{table};")
            rows = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO bronze.upload_history (file_name, target_table, rows_loaded, saved_file_path, status) "
                "VALUES (%s, %s, %s, %s, %s);",
                (file.name, f"bronze.{table}", rows, saved_path, "Success"),
            )
        conn.commit()
        return rows, saved_path
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def run_silver():
    conn = connect()
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute("CALL silver.load_silver();")
    finally:
        conn.close()
    st.cache_data.clear()


def clear_dataset(table_name):
    conn = connect()
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(f"TRUNCATE TABLE bronze.{table_name};")
            cur.execute(f"TRUNCATE TABLE silver.{table_name};")
    finally:
        conn.close()
    st.cache_data.clear()


# ---------------------------------------------------------------
# 4. TABS
# ---------------------------------------------------------------
def upload_tab():
    st.subheader("Upload your CSV files")
    st.caption("Drop one or all six files. Names must be: " + ", ".join(FILES))

    files = st.file_uploader("CSV files", type=["csv"], accept_multiple_files=True, label_visibility="collapsed")

    if files and st.button("Load files and clean data", type="primary", use_container_width=True):
        loaded = 0
        for f in files:
            table = FILES.get(f.name.lower())
            if not table:
                st.warning(f"Skipped {f.name}: name not recognised.")
                continue
            try:
                rows, path = load_csv(f, table)
                st.success(f"{f.name} loaded into bronze.{table} ({rows:,} rows). Backup saved.")
                loaded += 1
            except Exception as e:
                st.error(f"{f.name} failed: {e}")
        if loaded:
            with st.spinner("Cleaning data (Silver and Gold)..."):
                try:
                    run_silver()
                    st.toast("Silver and Gold layers updated", icon="✅")
                    st.success("Done. Silver and Gold are up to date.")
                except Exception as e:
                    st.error(f"Cleaning failed: {e}")

    st.divider()
    st.subheader("Delete dataset data (keeps backups)")
    st.caption("Removes rows from Bronze & Silver for the selected dataset. Backup CSVs remain saved.")

    try:
        uploaded_labels = []
        for label, tbl in DATASET_LABELS.items():
            b_cnt = read(f"SELECT COUNT(*) AS cnt FROM bronze.{tbl};")["cnt"].iloc[0]
            s_cnt = read(f"SELECT COUNT(*) AS cnt FROM silver.{tbl};")["cnt"].iloc[0]
            if b_cnt > 0 or s_cnt > 0:
                uploaded_labels.append(label)

        if not uploaded_labels:
            st.info("No uploaded datasets available to delete.")
            return

        del_col1, del_col2 = st.columns([3, 1])
        selected_del_label = del_col1.selectbox(
            "Choose dataset to clear",
            uploaded_labels,
            key="upload_clear_select",
            label_visibility="collapsed",
        )
        if del_col2.button("Delete data", key="upload_clear_btn", type="secondary", use_container_width=True):
            try:
                clear_dataset(DATASET_LABELS[selected_del_label])
                st.success(f"{selected_del_label} cleared from Bronze & Silver. Backup kept.")
                st.rerun()
            except Exception as e:
                st.error(f"Could not clear dataset: {e}")
    except Exception as e:
        st.warning(f"Could not check uploaded datasets: {e}")


def bronze_tab():
    st.subheader("Bronze layer (raw uploaded data)")
    st.caption("Full raw datasets currently loaded in Bronze. Only uploaded datasets appear here.")
    try:
        active = []
        for label, tbl in DATASET_LABELS.items():
            cnt = read(f"SELECT COUNT(*) AS cnt FROM bronze.{tbl};")["cnt"].iloc[0]
            if cnt > 0:
                active.append((f"{label} ({cnt:,} rows)", tbl))

        if not active:
            st.info("No Bronze datasets uploaded yet.")
            return

        labels = [x[0] for x in active]
        mapping = dict(active)
        chosen_label = st.selectbox("Select uploaded Bronze dataset", labels, key="bronze_dataset_select")
        tbl = mapping[chosen_label]

        df = read(f"SELECT * FROM bronze.{tbl};")
        st.write(f"**{len(df):,}** rows, **{len(df.columns)}** columns")
        st.dataframe(df, use_container_width=True, hide_index=True)
    except Exception as e:
        st.warning(f"Could not load Bronze layer: {e}")


def silver_tab():
    st.subheader("Silver layer (cleaned data)")
    st.caption("Full cleaned datasets in Silver for uploaded sources. Only active datasets appear here.")
    try:
        active = []
        for label, tbl in DATASET_LABELS.items():
            cnt = read(f"SELECT COUNT(*) AS cnt FROM silver.{tbl};")["cnt"].iloc[0]
            if cnt > 0:
                active.append((f"{label} ({cnt:,} rows)", tbl))

        if not active:
            st.info("No Silver datasets available yet.")
            return

        labels = [x[0] for x in active]
        mapping = dict(active)
        chosen_label = st.selectbox("Select uploaded Silver dataset", labels, key="silver_dataset_select")
        tbl = mapping[chosen_label]

        df = read(f"SELECT * FROM silver.{tbl};")
        if "dwh_create_date" in df.columns:
            df = df.drop(columns=["dwh_create_date"])
        st.write(f"**{len(df):,}** rows, **{len(df.columns)}** columns")
        st.dataframe(df, use_container_width=True, hide_index=True)
    except Exception as e:
        st.warning(f"Could not load Silver layer: {e}")


def quality_tab():
    st.subheader("Data quality: Bronze (raw) vs Silver (cleaned)")
    st.caption("Proof of deduplication, whitespace trimming, standardization, and sales fixes.")
    try:
        audit = read("""
            SELECT * FROM (
                SELECT 'CRM Customers' AS dataset, 'crm_cust_info' AS table_name,
                       (SELECT COUNT(*) FROM bronze.crm_cust_info) AS bronze_rows,
                       (SELECT COUNT(*) FROM silver.crm_cust_info) AS silver_rows
                UNION ALL
                SELECT 'CRM Products', 'crm_prd_info',
                       (SELECT COUNT(*) FROM bronze.crm_prd_info),
                       (SELECT COUNT(*) FROM silver.crm_prd_info)
                UNION ALL
                SELECT 'CRM Sales', 'crm_sales_details',
                       (SELECT COUNT(*) FROM bronze.crm_sales_details),
                       (SELECT COUNT(*) FROM silver.crm_sales_details)
                UNION ALL
                SELECT 'ERP Demographics', 'erp_cust_az12',
                       (SELECT COUNT(*) FROM bronze.erp_cust_az12),
                       (SELECT COUNT(*) FROM silver.erp_cust_az12)
                UNION ALL
                SELECT 'ERP Locations', 'erp_loc_a101',
                       (SELECT COUNT(*) FROM bronze.erp_loc_a101),
                       (SELECT COUNT(*) FROM silver.erp_loc_a101)
                UNION ALL
                SELECT 'ERP Categories', 'erp_px_cat_g1v2',
                       (SELECT COUNT(*) FROM bronze.erp_px_cat_g1v2),
                       (SELECT COUNT(*) FROM silver.erp_px_cat_g1v2)
            ) sub
            WHERE bronze_rows > 0 OR silver_rows > 0;
        """)

        if audit.empty:
            st.info("No datasets uploaded yet. Upload CSV files in the Upload tab to inspect data quality.")
            return

        st.dataframe(audit.drop(columns=["table_name"]), use_container_width=True, hide_index=True)
    except Exception as e:
        st.warning(f"Could not load quality audit: {e}")


def download_tab():
    st.subheader("Download final (Gold) data")
    st.caption("Clean, business-ready data. Open the CSV in Excel, Power BI, or ML models.")
    try:
        tables = read("SELECT table_name FROM information_schema.tables WHERE table_schema = 'gold' ORDER BY 1;")
        all_names = tables["table_name"].tolist()
    except Exception as e:
        st.error(f"Could not read the Gold layer: {e}")
        return

    active_names = []
    for t in all_names:
        cnt = read(f'SELECT COUNT(*) AS cnt FROM gold."{t}";')["cnt"].iloc[0]
        if cnt > 0:
            active_names.append(t)

    if not active_names:
        st.info("No Gold data available yet. Upload your CSV files in the Upload tab first.")
        return

    name = st.selectbox("Choose a Gold table", active_names, key="gold_table_select")
    data = read(f'SELECT * FROM gold."{name}";')
    st.write(f"**{len(data):,}** rows, **{len(data.columns)}** columns")
    st.dataframe(data.head(100), use_container_width=True, hide_index=True)
    st.download_button(
        "Download as CSV",
        data.to_csv(index=False).encode("utf-8-sig"),
        f"gold_{name}.csv",
        "text/csv",
        key="gold_csv_download",
        type="primary",
    )


def history_tab():
    st.subheader("Upload history (audit log and backups)")
    st.caption("View past uploads and download saved CSV backups.")
    try:
        history = read(
            "SELECT upload_id, file_name, target_table, rows_loaded, status, uploaded_at, saved_file_path "
            "FROM bronze.upload_history ORDER BY uploaded_at DESC LIMIT 20;"
        )
        if history.empty:
            st.info("No uploads yet.")
            return

        st.dataframe(
            history.drop(columns=["upload_id"]),
            use_container_width=True,
            hide_index=True,
        )

        available = history[
            history["saved_file_path"].fillna("").apply(lambda p: bool(p) and os.path.exists(p))
        ]
        if not available.empty:
            st.markdown("#### Download a backup file")
            options = {
                f"#{row['upload_id']} | {row['file_name']} ({row['uploaded_at']})": row
                for _, row in available.iterrows()
            }
            c1, c2 = st.columns([3, 1])
            selected_label = c1.selectbox(
                "Select backup to download",
                list(options.keys()),
                key="history_backup_select",
                label_visibility="collapsed",
            )
            selected_row = options[selected_label]
            with open(selected_row["saved_file_path"], "rb") as f:
                backup_bytes = f.read()

            c2.download_button(
                "Download backup CSV",
                data=backup_bytes,
                file_name=os.path.basename(selected_row["saved_file_path"]),
                mime="text/csv",
                key="history_backup_download",
                type="primary",
                use_container_width=True,
            )
        else:
            st.caption("No local backup files found on disk for these entries.")
    except Exception as e:
        st.warning(f"Could not read history: {e}")


# ---------------------------------------------------------------
# 5. RUN THE APP
# ---------------------------------------------------------------
try:
    init_db()
except Exception as e:
    st.error(f"Cannot connect to PostgreSQL. Check the DB settings or Secrets.\n\n{e}")
    st.stop()

# ---- TOP BRAND BAR ----
st.markdown(
    """
<div class="topbar">
<p class="brand">DATA<span>VAULT</span></p>
<div class="topbar-badge">MEDALLION WAREHOUSE</div>
</div>
""",
    unsafe_allow_html=True,
)

# ---- HERO ----
st.markdown(
    """
<div class="hero">
<div class="hero-grid">
<div>
<p class="hero-title">Raw data in.<em>Gold out.</em></p>
<p class="hero-sub">dataVault turns messy CSV files into clean, business-ready tables. Medallion warehouse with Bronze, Silver and Gold layers, live ingestion, audit history and data quality checks.</p>
<div class="hero-chips">
<div class="chip"><div class="chip-ring">6</div><div><b>Source files</b><small>CRM + ERP CSVs</small></div></div>
<div class="chip"><div class="chip-ring">3</div><div><b>Data layers</b><small>Bronze, Silver, Gold</small></div></div>
<div class="chip"><div class="chip-ring">✓</div><div><b>Audit trail</b><small>Every upload backed up</small></div></div>
</div>
</div>
<div class="hero-right">
<div class="phone">
<div class="phone-head"><div class="phone-icon">⚡</div><b>Pipeline<br>Status</b></div>
<div class="big-num">3</div>
<div class="big-lbl">LAYERS LIVE</div>
<div class="bars"><i style="height:30%"></i><i style="height:45%"></i><i style="height:38%"></i><i style="height:60%"></i><i style="height:52%"></i><i style="height:75%"></i><i style="height:68%"></i><i style="height:90%"></i><i style="height:80%"></i><i style="height:100%"></i><i style="height:70%"></i><i style="height:55%"></i></div>
</div>
<div class="phone offset">
<div class="phone-head"><div class="phone-icon">🏆</div><b>Medallion<br>Layers</b></div>
<div class="layer-row"><div class="layer-dot">B</div><div><b>Bronze</b><small>Raw uploads</small></div></div>
<div class="layer-row"><div class="layer-dot">S</div><div><b>Silver</b><small>Cleaned data</small></div></div>
<div class="layer-row hl"><div class="layer-dot">G</div><div><b>Gold</b><small>Final, download ready</small></div></div>
</div>
</div>
</div>
</div>
""",
    unsafe_allow_html=True,
)

# ---- STATUS + REFRESH (centered) ----
_c1, _c2, _c3, _c4 = st.columns([3, 2, 2, 3])
with _c2:
    st.markdown('<div class="status-wrap"><span class="status-pill">● PostgreSQL connected</span></div>', unsafe_allow_html=True)
with _c3:
    if st.button("Refresh data", key="main_refresh_btn", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ---- SECTION HEADING ----
st.markdown(
    """
<div class="section-head"><p>One pipeline. <em>Six steps.</em></p></div>
""",
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    ["Upload", "Bronze", "Silver", "Data Quality", "Download", "History"]
)
with tab1:
    upload_tab()
with tab2:
    bronze_tab()
with tab3:
    silver_tab()
with tab4:
    quality_tab()
with tab5:
    download_tab()
with tab6:
    history_tab() 