import io
import os
import re
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Activity Funnel Report",
    page_icon="📊",
    layout="wide",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ── Brand Palette ──────────────────────────────────────────────── */
    :root {
        --pb-bet-green: #009A44;
        --pb-bright-green: #00FF66;
        --pb-dark-green: #003806;
        --pb-dark-grey: #111111;
        --pb-bet-yellow: #FAE100;
        --pb-bet-orange: #FF9300;
        --pb-white: #FFFFFF;
        --glass-bg: linear-gradient(145deg, rgba(255,255,255,0.18) 0%, rgba(255,255,255,0.04) 100%);
        --glass-tint: rgba(0, 56, 6, 0.38);
        --glass-border: rgba(255,255,255,0.24);
        --glass-highlight: rgba(255,255,255,0.45);
        --glass-shadow: 0 26px 50px -20px rgba(0, 20, 2, 0.70);
        --glass-blur: blur(22px) saturate(150%);
        --radius-lg: 28px;
        --radius-md: 20px;
    }

    /* ── Typography ─────────────────────────────────────────────────── */
    @font-face { font-family:'Proxima Nova'; src:url('/app/static/fonts/ProximaNova-light.woff2') format('woff2'); font-weight:300; font-display:swap; }
    @font-face { font-family:'Proxima Nova'; src:url('/app/static/fonts/ProximaNova-regular.woff2') format('woff2'); font-weight:400; font-display:swap; }
    @font-face { font-family:'Proxima Nova'; src:url('/app/static/fonts/ProximaNova-medium.woff2') format('woff2'); font-weight:500; font-display:swap; }
    @font-face { font-family:'Proxima Nova'; src:url('/app/static/fonts/ProximaNova-semibold.woff2') format('woff2'); font-weight:600; font-display:swap; }
    @font-face { font-family:'Proxima Nova'; src:url('/app/static/fonts/ProximaNova-bold.woff2') format('woff2'); font-weight:700; font-display:swap; }

    html, body, [class*="css"] {
        font-family: 'Proxima Nova', 'Segoe UI', system-ui, -apple-system, sans-serif;
    }

    /* ── Layered gradient backdrop ──────────────────────────────────── */
    .stApp {
        background:
            radial-gradient(ellipse 80% 60% at 20% 10%, rgba(0,154,68,0.30) 0%, transparent 70%),
            radial-gradient(ellipse 60% 80% at 80% 20%, rgba(0,255,102,0.16) 0%, transparent 60%),
            radial-gradient(ellipse 90% 50% at 50% 90%, rgba(0,154,68,0.25) 0%, transparent 70%),
            radial-gradient(ellipse 40% 40% at 70% 60%, rgba(0,255,102,0.12) 0%, transparent 50%),
            radial-gradient(ellipse 50% 70% at 10% 70%, rgba(0,56,6,0.50) 0%, transparent 60%),
            radial-gradient(ellipse 100% 100% at 50% 50%, rgba(0,56,6,0.95) 0%, transparent 100%),
            linear-gradient(180deg, #003806 0%, #001a03 100%);
        background-attachment: fixed;
        color: var(--pb-white);
    }

    /* ── Glass surface mixin ────────────────────────────────────────── */
    .glass-surface,
    [data-testid="metric-container"],
    .funnel-card,
    [data-testid="stExpander"] details {
        background: var(--glass-tint);
        background-image: var(--glass-bg);
        border: 1px solid var(--glass-border);
        border-radius: var(--radius-lg);
        box-shadow: var(--glass-shadow), inset 0 1px 0 0 var(--glass-highlight);
        -webkit-backdrop-filter: var(--glass-blur);
        backdrop-filter: var(--glass-blur);
    }

    /* ── KPI metric containers ─────────────────────────────────────── */
    [data-testid="metric-container"] {
        padding: 20px 24px;
        border-radius: var(--radius-md);
        transition: transform .2s ease, box-shadow .2s ease;
    }
    [data-testid="metric-container"]:hover {
        transform: translateY(-3px);
        box-shadow: var(--glass-shadow), inset 0 1px 0 0 var(--glass-highlight), 0 8px 32px rgba(0,20,2,0.5);
    }
    [data-testid="metric-container"] label { color: rgba(255,255,255,0.65); font-size: 12px; letter-spacing: .08em; text-transform: uppercase; font-weight: 500; }
    [data-testid="metric-container"] [data-testid="stMetricValue"] { font-size: 2rem; color: var(--pb-white); font-weight: 400; }
    [data-testid="metric-container"] [data-testid="stMetricDelta"] { font-size: 12px; color: rgba(255,255,255,0.55); }

    /* ── Funnel card & bars ─────────────────────────────────────────── */
    .funnel-card { padding: 28px; margin-bottom: 24px; }
    .funnel-step { display: flex; align-items: center; margin-bottom: 10px; gap: 16px; }
    .funnel-bar-bg { flex: 1; background: rgba(255,255,255,0.08); border-radius: 6px; height: 32px; position: relative; overflow: hidden; }
    .funnel-bar-fill { height: 100%; border-radius: 6px; transition: width .6s ease; }
    .funnel-label { font-size: 12px; color: rgba(255,255,255,0.65); min-width: 120px; font-weight: 500; letter-spacing: .02em; }
    .funnel-count { font-size: 13px; color: var(--pb-white); min-width: 60px; text-align: right; font-weight: 500; }
    .funnel-pct  { font-size: 11px; color: rgba(255,255,255,0.50); min-width: 48px; text-align: right; }
    .drop-arrow  { font-size: 11px; color: var(--pb-bet-orange); padding-left: 136px; margin-bottom: 6px; font-weight: 500; }

    /* ── Sidebar — dark glass ──────────────────────────────────────── */
    [data-testid="stSidebar"] {
        background: rgba(0,56,6,0.55) !important;
        -webkit-backdrop-filter: blur(30px) saturate(140%);
        backdrop-filter: blur(30px) saturate(140%);
        border-right: 1px solid var(--glass-border);
    }
    [data-testid="stSidebar"] > div:first-child { background: transparent !important; }
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stMultiSelect label,
    [data-testid="stSidebar"] .stDateInput label { color: rgba(255,255,255,0.60); font-size: 12px; letter-spacing: .04em; text-transform: uppercase; }

    /* ── Tabs — pill segmented control ─────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        background: var(--glass-tint);
        background-image: var(--glass-bg);
        border: 1px solid var(--glass-border);
        border-radius: 999px;
        padding: 4px; gap: 4px;
        -webkit-backdrop-filter: var(--glass-blur);
        backdrop-filter: var(--glass-blur);
    }
    .stTabs [data-baseweb="tab-list"] button[role="tab"] {
        border-radius: 999px !important; border: none !important;
        color: rgba(255,255,255,0.65); font-size: 13px; font-weight: 500;
        letter-spacing: .04em; padding: 8px 20px; background: transparent;
        transition: all .2s ease;
    }
    .stTabs [data-baseweb="tab-list"] button[role="tab"][aria-selected="true"] {
        background: var(--pb-bet-yellow) !important;
        color: var(--pb-dark-grey) !important;
        font-weight: 600;
    }
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"] { display: none !important; }

    .section-header { font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: rgba(255,255,255,0.50); font-weight: 600; margin: 32px 0 16px; }

    hr { border-color: rgba(255,255,255,0.12); }

    /* ── Tables / Dataframes ───────────────────────────────────────── */
    [data-testid="stDataFrame"] { border: 1px solid var(--glass-border); border-radius: 16px; overflow: hidden; }

    /* ── Inputs — glass style ──────────────────────────────────────── */
    .stTextInput input,
    .stSelectbox > div > div,
    .stMultiSelect > div > div,
    .stDateInput > div > div {
        background: rgba(255,255,255,0.10) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: 14px !important;
        color: var(--pb-white) !important;
    }

    /* ── Buttons — yellow pill ─────────────────────────────────────── */
    .stDownloadButton button {
        background: var(--pb-bet-yellow); color: var(--pb-dark-grey);
        border: none; border-radius: 999px; font-size: 13px; font-weight: 600;
        padding: 10px 24px; box-shadow: 0 8px 24px -8px rgba(0,20,2,0.5);
        transition: all .2s ease;
    }
    .stDownloadButton button:hover {
        background: #ffe94d; transform: translateY(-2px);
        box-shadow: 0 12px 32px -8px rgba(0,20,2,0.6);
    }

    /* ── Plotly chart wrappers ─────────────────────────────────────── */
    [data-testid="stPlotlyChart"] > div {
        background: var(--glass-tint); background-image: var(--glass-bg);
        border: 1px solid var(--glass-border); border-radius: 24px;
        box-shadow: var(--glass-shadow), inset 0 1px 0 0 var(--glass-highlight);
        -webkit-backdrop-filter: var(--glass-blur); backdrop-filter: var(--glass-blur);
        padding: 8px;
    }

    /* ── Alerts ─────────────────────────────────────────────────────── */
    [data-testid="stAlert"] { border-radius: 18px; }

    #MainMenu, footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Helpers ────────────────────────────────────────────────────────────────

def read_csv_file(path):
    """
    Parse activity log CSVs. Logical columns are Date, Message, Admin, but the
    Message contains unquoted commas (e.g. "... for User:(123), was changed to
    Approved by x"), so csv.reader splits it across several physical columns.
    Some exports also add a stray trailing comma and leave the Admin column
    blank (the actor only appears inside the message as "... by <name>.").
    We rebuild the full Message and recover the actor so status text is never
    truncated.
    """
    import csv
    encodings = ["utf-8", "utf-8-sig", "cp1252", "latin-1"]
    raw = None
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc, newline="") as f:
                raw = f.read()
            break
        except Exception:
            continue
    if raw is None:
        return pd.DataFrame()

    reader = csv.reader(io.StringIO(raw))
    rows = []
    for i, row in enumerate(reader):
        if i == 0:
            continue
        row = [c.strip() for c in row]
        # Drop trailing empty columns (stray trailing comma in the export).
        while row and row[-1] == "":
            row.pop()
        if len(row) < 2:
            continue
        date = row[0]
        parts = row[1:]
        # Treat the final column as Admin only when it is a bare token (a
        # username). If it still looks like message text — it has spaces or the
        # "changed to" phrase — then the Message was split and there is no
        # separate Admin column, so keep every part as the Message.
        if len(parts) >= 2 and parts[-1] and " " not in parts[-1] and "changed to" not in parts[-1].lower():
            admin = parts[-1]
            message = ",".join(parts[:-1]).strip()
        else:
            admin = ""
            message = ",".join(parts).strip()
        # When the Admin column is blank, recover the actor from "... by <name>."
        if not admin:
            m = re.search(r"\bby\s+([A-Za-z0-9._-]+)\.?\s*$", message)
            if m:
                admin = m.group(1)
        rows.append({"Date": date, "Message": message, "Admin": admin})
    return pd.DataFrame(rows)


def extract_user_id(value):
    if pd.isna(value):
        return None
    match = re.search(r"\((\d+)\)", str(value))
    return match.group(1) if match else None


def extract_user_ref(value):
    if pd.isna(value):
        return None
    match = re.search(r"User:([^(]+)", str(value))
    return match.group(1).strip() if match else None


def extract_status_to(message):
    if pd.isna(message):
        return None
    match = re.search(r"changed to\s+([A-Za-z]+)", str(message), flags=re.I)
    return match.group(1).strip() if match else None


def classify_event(row):
    actor = str(row.get("Admin", "")).strip().lower()
    status_to = str(row.get("StatusTo", "")).lower()

    if actor in ("", "nan"):
        source = "Unknown"
    elif actor == "system":
        source = "System"
    else:
        source = "Agent"

    if "approved" in status_to:
        event_type = "Approved"
    elif "pending" in status_to:
        event_type = "Pending"
    elif "review" in status_to:
        event_type = "Awaiting Review"
    elif "reject" in status_to or "declin" in status_to:
        event_type = "Rejected"
    elif "withdraw" in status_to or "cancel" in status_to:
        event_type = "Withdrawn"
    else:
        event_type = "Other"

    return pd.Series({"ActionSource": source, "EventType": event_type})


@st.cache_data
def process_files(files):
    frames = []
    for file in files:
        path = str(file)
        df = read_csv_file(path)
        df["SourceFile"] = os.path.basename(path)
        frames.append(df)

    if not frames:
        return pd.DataFrame()

    df = pd.concat(frames, ignore_index=True)

    # Step 1: drop exact duplicate rows from the source logs
    df = df.drop_duplicates()

    date_col = next((c for c in ["Date", "Timestamp", "Created", "CreatedDate", "ActivityDate"] if c in df.columns), None)
    if date_col:
        df["RawDate"] = df[date_col]
        def _parse_date(val):
            if pd.isna(val) or str(val).strip() == "":
                return pd.NaT
            s = str(val).strip()
            fmt = "%m/%d/%Y %H:%M:%S" if s.count(":") == 2 else "%m/%d/%Y %H:%M"
            try:
                return pd.to_datetime(s, format=fmt)
            except Exception:
                return pd.NaT
        df["EventDateTime"] = df[date_col].apply(_parse_date)
        df["EventDate"] = df["EventDateTime"].dt.date
        df["EventWeek"] = df["EventDateTime"].dt.to_period("W").apply(lambda p: p.start_time.date() if pd.notna(p) else None)
        df["EventMonth"] = df["EventDateTime"].dt.to_period("M").apply(lambda p: p.start_time.date() if pd.notna(p) else None)
    else:
        df["RawDate"] = df["EventDateTime"] = pd.NaT
        df["EventDate"] = df["EventWeek"] = df["EventMonth"] = None

    if "Message" in df.columns:
        df["UserID"] = df["Message"].apply(extract_user_id)
        df["UserRef"] = df["Message"].apply(extract_user_ref)
        df["StatusTo"] = df["Message"].apply(extract_status_to)
    else:
        df["UserID"] = df["UserRef"] = df["StatusTo"] = None

    if "Admin" not in df.columns:
        df["Admin"] = "Unknown"

    classified = df.apply(classify_event, axis=1)
    df = pd.concat([df, classified], axis=1)

    df["IsSystemUpdate"] = df["ActionSource"].eq("System")
    df["IsManualAction"] = df["ActionSource"].eq("Agent")
    df["IsApproval"] = df["EventType"].eq("Approved")
    df["IsRejected"] = df["EventType"].eq("Rejected")
    df["IsPending"] = df["EventType"].eq("Pending")
    df["IsWithdrawn"] = df["EventType"].eq("Withdrawn")

    # Exclude system-generated and unknown-source rows — agent actions only
    df = df[df["ActionSource"].eq("Agent")].copy()

    # Step 2: keep only the last (most recent) event per user per status
    df = (
        df.sort_values("EventDateTime", na_position="last")
        .drop_duplicates(subset=["UserID", "EventType"], keep="last")
        .reset_index(drop=True)
    )

    # Step 3: if a user has a terminal outcome (Approved/Rejected/Withdrawn),
    # remove their Pending row — it is transitional, not a final state
    terminal_user_ids = set(
        df.loc[df["EventType"].isin(["Approved", "Rejected", "Withdrawn"]), "UserID"].dropna()
    )
    df = (
        df[~((df["EventType"] == "Pending") & (df["UserID"].isin(terminal_user_ids)))]
        .sort_values("EventDateTime", na_position="last")
        .reset_index(drop=True)
    )

    return df


def build_funnel(df):
    if df.empty:
        return {}

    entered = df["UserID"].dropna().nunique()

    pending_users = set(df.loc[df["IsPending"], "UserID"].dropna().unique())
    pending_n = len(pending_users)

    terminal_events = df[df["EventType"].isin(["Approved", "Rejected", "Withdrawn"])]
    approved_user_ids = set(terminal_events.loc[terminal_events["IsApproval"], "UserID"].dropna().unique())
    rejected_user_ids = set(terminal_events.loc[terminal_events["IsRejected"], "UserID"].dropna().unique())
    withdrawn_user_ids = set(terminal_events.loc[terminal_events["IsWithdrawn"], "UserID"].dropna().unique())

    terminal_ids = approved_user_ids | rejected_user_ids | withdrawn_user_ids
    reviewed_ids = pending_users & terminal_ids
    reviewed_n = len(reviewed_ids)

    approved_n = len(approved_user_ids)
    rejected_n = len(rejected_user_ids)
    withdrawn_n = len(withdrawn_user_ids)
    awaiting_n = len(pending_users - terminal_ids)

    return {
        "entered": entered,
        "pending": pending_n,
        "reviewed": reviewed_n,
        "approved": approved_n,
        "rejected": rejected_n,
        "withdrawn": withdrawn_n,
        "awaiting": awaiting_n,
    }


def latest_user_summary(df):
    if df.empty:
        return pd.DataFrame()

    working = df.sort_values(["UserID", "EventDateTime"], na_position="last")
    grouped = (
        working.groupby("UserID", dropna=False)
        .agg(
            UserRef=("UserRef", "last"),
            FirstEvent=("EventDateTime", "min"),
            LastEvent=("EventDateTime", "max"),
            TotalEvents=("UserID", "size"),
            SystemUpdates=("IsSystemUpdate", "sum"),
            ManualActions=("IsManualAction", "sum"),
            LatestStatus=("StatusTo", "last"),
            LatestEventType=("EventType", "last"),
            LastActor=("Admin", "last"),
        )
        .reset_index()
    )
    grouped["Stage"] = grouped.apply(_assign_stage, axis=1)
    return grouped


def _assign_stage(row):
    et = str(row.get("LatestEventType", "")).lower()
    if "approved" in et:
        return "✅ Approved"
    if "reject" in et or "declin" in et:
        return "❌ Rejected"
    if "withdraw" in et or "cancel" in et:
        return "↩️ Withdrawn"
    if row.get("ManualActions", 0) > 0:
        return "👤 Agent Actioned"
    return "⏳ Pending"


def to_excel_bytes(sheets):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for name, data in sheets.items():
            data.to_excel(writer, sheet_name=name[:31], index=False)
    return output.getvalue()


def pct(num, denom):
    return num / denom if denom else 0


# ── Funnel stage config ────────────────────────────────────────────────────

FUNNEL_COLORS = {
    "entered":   "#009A44",   # pb-bet-green
    "reviewed":  "#00FF66",   # pb-bright-green
    "approved":  "#FAE100",   # pb-bet-yellow
    "rejected":  "#f87171",   # keep red for rejected
    "withdrawn": "#FF9300",   # pb-bet-orange
    "pending":   "rgba(255,255,255,0.35)",  # muted glass white
}

FUNNEL_STAGES = [
    ("entered",   "All Users Entered"),
    ("reviewed",  "Agent Reviewed"),
    ("approved",  "Approved"),
    ("rejected",  "Rejected"),
    ("withdrawn", "Withdrawn"),
    ("pending",   "Pending (no outcome yet)"),
]


def render_funnel_html(funnel: dict) -> str:
    top = max(funnel.get("entered", 1), 1)
    rows = []
    prev_key = None

    for key, label in FUNNEL_STAGES:
        val = funnel.get(key, 0)
        bar_pct = pct(val, top) * 100
        pct_str = f"{bar_pct:.1f}%"
        color = FUNNEL_COLORS.get(key, "#5c8df6")

        if prev_key and key not in ("rejected", "withdrawn", "pending"):
            prev_val = funnel.get(prev_key, 0)
            drop = prev_val - val
            drop_pct = pct(drop, prev_val) * 100 if prev_val else 0
            if drop > 0:
                rows.append(f'<div class="drop-arrow">▼ {drop:,} dropped ({drop_pct:.1f}%)</div>')

        rows.append(f"""
        <div class="funnel-step">
            <div class="funnel-label">{label}</div>
            <div class="funnel-bar-bg">
                <div class="funnel-bar-fill" style="width:{bar_pct:.1f}%;background:{color};opacity:.85;"></div>
            </div>
            <div class="funnel-count">{val:,}</div>
            <div class="funnel-pct">{pct_str}</div>
        </div>""")

        if key not in ("rejected", "withdrawn", "pending"):
            prev_key = key

    return f'<div class="funnel-card">{"".join(rows)}</div>'


# ── Main ───────────────────────────────────────────────────────────────────

st.markdown('<h2 style="font-family:Proxima Nova,Segoe UI,system-ui,sans-serif;font-size:22px;color:#FFFFFF;margin-bottom:4px;font-weight:600;">Activity Funnel Report</h2>', unsafe_allow_html=True)
st.markdown('<p style="color:rgba(255,255,255,0.50);font-size:13px;margin-bottom:0;">Agent activity pipeline — reads activity log CSVs from the <code style="color:#00FF66;">data/</code> folder.</p>', unsafe_allow_html=True)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

if not os.path.isdir(DATA_DIR):
    st.error(f"Data directory not found: `{DATA_DIR}`. Create a `data/` folder next to `app.py` and place your CSV files there.")
    st.stop()

csv_files = sorted([
    os.path.join(DATA_DIR, f)
    for f in os.listdir(DATA_DIR)
    if f.lower().endswith(".csv")
])

if not csv_files:
    st.info(f"No CSV files found in `{DATA_DIR}`. Add activity log CSVs there and refresh.")
    st.stop()

df = process_files(tuple(csv_files))

if df.empty:
    st.error("No usable rows found in the data folder.")
    st.stop()

# ── Sidebar filters ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div style="font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:rgba(255,255,255,0.50);margin-bottom:16px;font-weight:600;">Filters</div>', unsafe_allow_html=True)

    if df["EventDate"].notna().any():
        min_date = df["EventDate"].dropna().min()
        max_date = df["EventDate"].dropna().max()
        date_range = st.date_input("Date range", value=(min_date, max_date))
    else:
        date_range = None

    granularity = st.selectbox("Time granularity", ["Day", "Week", "Month"], index=0)

    agents = sorted([x for x in df["Admin"].dropna().unique() if str(x).lower() not in ("system", "nan", "")])
    selected_agents = st.multiselect("Agents", agents)

    event_types = sorted(df["EventType"].dropna().unique())
    selected_event_types = st.multiselect("Event types", event_types)

# ── Apply filters ──────────────────────────────────────────────────────────
filtered = df.copy()

if date_range and isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
    filtered = filtered[
        (pd.to_datetime(filtered["EventDate"], errors="coerce") >= pd.to_datetime(start)) &
        (pd.to_datetime(filtered["EventDate"], errors="coerce") <= pd.to_datetime(end))
    ]

if selected_agents:
    filtered = filtered[filtered["Admin"].isin(selected_agents)]
if selected_event_types:
    filtered = filtered[filtered["EventType"].isin(selected_event_types)]

filtered_summary = latest_user_summary(filtered)
funnel = build_funnel(filtered)

# ── KPI row ────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

entered        = funnel.get("entered", 0)
pending        = funnel.get("pending", 0)
reviewed       = funnel.get("reviewed", 0)
approved       = funnel.get("approved", 0)
rejected       = funnel.get("rejected", 0)
withdrawn      = funnel.get("withdrawn", 0)
awaiting       = funnel.get("awaiting", 0)
agent_reviewed = approved + rejected

with col1:
    st.metric("Total Users", f"{entered:,}")
with col2:
    st.metric("Agent Reviewed", f"{agent_reviewed:,}", f"{pct(agent_reviewed, entered):.0%} of total")
with col3:
    st.metric("Approved", f"{approved:,}", f"{pct(approved, agent_reviewed):.0%} of reviewed")
with col4:
    st.metric("Rejected", f"{rejected:,}", f"{pct(rejected, agent_reviewed):.0%} of reviewed")

st.markdown("---")

# ── Tabs ───────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📐 Funnel", "📈 Volume Over Time", "👤 Agent Activity", "🔍 User Lookup"])

with tab1:
    entered_n   = funnel.get("entered", 0)
    pending_n   = funnel.get("pending", 0)
    reviewed_n  = funnel.get("reviewed", 0)
    approved_n  = funnel.get("approved", 0)
    rejected_n  = funnel.get("rejected", 0)
    withdrawn_n = funnel.get("withdrawn", 0)
    awaiting_n  = funnel.get("awaiting", 0)

    node_labels = ["Entered", "Reviewed", "Approved", "Rejected", "Withdrawn", "Pending"]
    node_colors = ["#009A44", "#00FF66", "#FAE100", "#f87171", "#FF9300", "rgba(255,255,255,0.35)"]

    sources_s = [0, 1, 1, 1, 0]
    targets_s = [1, 2, 3, 4, 5]
    values_s  = [
        max(agent_reviewed, 0),
        max(approved_n, 0),
        max(rejected_n, 0),
        max(withdrawn_n, 0),
        max(pending_n, 0),
    ]
    link_colors = ["rgba(0,255,102,.30)",
                   "rgba(250,225,0,.30)", "rgba(248,113,113,.30)",
                   "rgba(255,147,0,.30)", "rgba(255,255,255,.15)"]

    fig_sankey = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(pad=18, thickness=18, label=node_labels, color=node_colors,
                  line=dict(color="rgba(255,255,255,0.24)", width=1)),
        link=dict(source=sources_s, target=targets_s, value=values_s, color=link_colors),
    ))
    fig_sankey.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Proxima Nova, Segoe UI, system-ui, sans-serif", color="rgba(255,255,255,0.80)", size=11),
        margin=dict(l=10, r=10, t=30, b=10), height=400,
        title=dict(text="Flow Diagram", font=dict(color="rgba(255,255,255,0.50)", size=11), x=0),
    )
    st.plotly_chart(fig_sankey, width="stretch")

    st.markdown('<div class="section-header">Stage Distribution</div>', unsafe_allow_html=True)
    if not filtered_summary.empty:
        stage_dist = (
            filtered_summary.groupby("Stage").size()
            .reset_index(name="Users").sort_values("Users", ascending=False)
        )
        stage_dist["Share %"] = (stage_dist["Users"] / stage_dist["Users"].sum() * 100).round(1).astype(str) + "%"
        st.dataframe(stage_dist, width="stretch", hide_index=True)

    st.markdown('<div class="section-header">Conversion Rates</div>', unsafe_allow_html=True)
    conv_data = {
        "Metric": [
            "Total → Agent Reviewed",
            "Reviewed → Approved",
            "Reviewed → Rejected",
            "Reviewed → Withdrawn",
        ],
        "Rate": [
            f"{pct(agent_reviewed, entered_n):.1%}",
            f"{pct(approved_n, agent_reviewed):.1%}",
            f"{pct(rejected_n, agent_reviewed):.1%}",
            f"{pct(withdrawn_n, agent_reviewed):.1%}",
        ],
        "Numerator":   [agent_reviewed, approved_n, rejected_n, withdrawn_n],
        "Denominator": [entered_n, agent_reviewed, agent_reviewed, agent_reviewed],
    }
    st.dataframe(pd.DataFrame(conv_data), width="stretch", hide_index=True)


with tab2:
    gran_col = {"Day": "EventDate", "Week": "EventWeek", "Month": "EventMonth"}[granularity]
    daily = (
        filtered.groupby([gran_col, "EventType"], dropna=False)
        .size().reset_index(name="Count")
    )

    if not daily.empty and daily[gran_col].notna().any():
        fig_vol = px.bar(
            daily, x=gran_col, y="Count", color="EventType", barmode="group",
            labels={gran_col: granularity, "Count": "Users"},
            color_discrete_map={
                "Approved": "#FAE100", "Rejected": "#f87171",
                "Pending": "rgba(255,255,255,0.35)", "Withdrawn": "#FF9300", "Other": "rgba(255,255,255,0.20)"
            },
        )
        fig_vol.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Proxima Nova, Segoe UI, system-ui, sans-serif", color="rgba(255,255,255,0.80)", size=11),
            legend=dict(font=dict(color="rgba(255,255,255,0.65)"), bgcolor="rgba(0,0,0,0)"),
            xaxis=dict(gridcolor="rgba(255,255,255,0.14)", tickfont=dict(color="rgba(255,255,255,0.30)")),
            yaxis=dict(gridcolor="rgba(255,255,255,0.14)", tickfont=dict(color="rgba(255,255,255,0.30)")),
            height=420, legend_title_text="",
        )
        st.plotly_chart(fig_vol, width="stretch")

        approved_daily = (
            filtered[filtered["IsApproval"]].groupby(gran_col, dropna=False)
            .size().reset_index(name="Approvals")
            .dropna(subset=[gran_col]).sort_values(gran_col)
        )
        if not approved_daily.empty:
            approved_daily["Cumulative Approvals"] = approved_daily["Approvals"].cumsum()
            fig_cum = px.area(
                approved_daily, x=gran_col, y="Cumulative Approvals",
                labels={gran_col: granularity},
                color_discrete_sequence=["#00FF66"],
                title="Cumulative Approvals Over Time",
            )
            fig_cum.update_traces(line_color="#00FF66", fillcolor="rgba(0,255,102,.15)")
            fig_cum.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Proxima Nova, Segoe UI, system-ui, sans-serif", color="rgba(255,255,255,0.80)", size=11),
                xaxis=dict(gridcolor="rgba(255,255,255,0.14)", tickfont=dict(color="rgba(255,255,255,0.30)")),
                yaxis=dict(gridcolor="rgba(255,255,255,0.14)", tickfont=dict(color="rgba(255,255,255,0.30)")),
                height=320, title_font_color="rgba(255,255,255,0.50)", title_font_size=11,
            )
            st.plotly_chart(fig_cum, width="stretch")
    else:
        st.warning("No valid dates found for time-series charting.")


with tab3:
    left_a, right_a = st.columns(2)

    with left_a:
        st.markdown('<div class="section-header">Agent Leaderboard</div>', unsafe_allow_html=True)
        agent_table = (
            filtered.groupby("Admin")
            .agg(
                TotalActions=("Admin", "size"),
                UniqueUsers=("UserID", "nunique"),
                Approvals=("IsApproval", "sum"),
                Rejections=("IsRejected", "sum"),
            )
            .reset_index().sort_values("TotalActions", ascending=False)
        )
        if not agent_table.empty:
            agent_table["Approval Rate"] = (agent_table["Approvals"] / agent_table["TotalActions"]).map("{:.0%}".format)
        st.dataframe(agent_table, width="stretch", hide_index=True)

    with right_a:
        st.markdown('<div class="section-header">Outcome Distribution</div>', unsafe_allow_html=True)
        outcome = filtered.groupby("EventType").size().reset_index(name="Count")
        if not outcome.empty:
            fig2 = px.bar(
                outcome, x="EventType", y="Count",
                color="EventType",
                color_discrete_map={
                    "Approved": "#FAE100", "Rejected": "#f87171",
                    "Pending": "rgba(255,255,255,0.35)", "Withdrawn": "#FF9300", "Other": "rgba(255,255,255,0.20)"
                },
            )
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Proxima Nova, Segoe UI, system-ui, sans-serif", color="rgba(255,255,255,0.80)", size=11),
                showlegend=False,
                xaxis=dict(gridcolor="rgba(255,255,255,0.14)", tickfont=dict(color="rgba(255,255,255,0.30)")),
                yaxis=dict(gridcolor="rgba(255,255,255,0.14)", tickfont=dict(color="rgba(255,255,255,0.30)")),
                height=360,
            )
            st.plotly_chart(fig2, width="stretch")

    st.markdown('<div class="section-header">Full Cross-Reference</div>', unsafe_allow_html=True)
    st.dataframe(filtered_summary, width="stretch", hide_index=True)


with tab4:
    search_user = st.text_input("Search by User ID or reference", placeholder="e.g. 12345 or john.doe")
    if search_user:
        user_history = filtered[
            filtered["UserID"].astype(str).str.contains(search_user, case=False, na=False) |
            filtered["UserRef"].astype(str).str.contains(search_user, case=False, na=False)
        ].sort_values("EventDateTime")

        if user_history.empty:
            st.info("No matching users found.")
        else:
            uid  = user_history["UserID"].iloc[0]
            uref = user_history["UserRef"].iloc[0]
            # Pull stage from summary — correctly aggregated across all events
            user_summary_row = filtered_summary[filtered_summary["UserID"] == uid]
            ustage = user_summary_row["Stage"].iloc[0] if not user_summary_row.empty else "—"

            m1, m2, m3 = st.columns(3)
            m1.metric("User ID", uid or "—")
            m2.metric("Reference", uref if uref and str(uref) not in ("nan", "None", "") else "—")
            m3.metric("Current Stage", ustage)

            st.markdown('<div class="section-header">Event Timeline</div>', unsafe_allow_html=True)
            timeline_rows = []
            for _, row in user_history.iterrows():
                timeline_rows.append({
                    "Date/Time": row.get("EventDateTime", ""),
                    "Actor":     row.get("Admin", ""),
                    "Event":     row.get("EventType", ""),
                    "Status":    row.get("StatusTo", ""),
                    "File":      row.get("SourceFile", ""),
                })
            st.dataframe(pd.DataFrame(timeline_rows), width="stretch", hide_index=True)


# ── Export ─────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="section-header">Export</div>', unsafe_allow_html=True)

funnel_df = pd.DataFrame([
    {"Stage": label, "Users": funnel.get(key, 0), "% of Total": f"{pct(funnel.get(key,0), entered):.1%}"}
    for key, label in FUNNEL_STAGES
])

excel_bytes = to_excel_bytes({
    "Funnel Summary": funnel_df,
    "Conversion Rates": pd.DataFrame({
        "Metric": ["Total → Reviewed", "Reviewed → Approved", "Reviewed → Rejected", "Reviewed → Withdrawn"],
        "Rate": [
            f"{pct(agent_reviewed, entered):.1%}",
            f"{pct(approved, agent_reviewed):.1%}",
            f"{pct(rejected, agent_reviewed):.1%}",
            f"{pct(withdrawn, agent_reviewed):.1%}",
        ],
    }),
    "Filtered Logs": filtered.drop(columns=["EventWeek", "EventMonth"], errors="ignore"),
    "Cross Reference": filtered_summary,
    "Agent Activity": agent_table if "agent_table" in locals() else pd.DataFrame(),
})

col_dl1, col_dl2 = st.columns([1, 4])
with col_dl1:
    st.download_button(
        label="⬇ Download Excel Report",
        data=excel_bytes,
        file_name=f"funnel_report_{datetime.today().strftime('%Y%m%d')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
