import io
import re

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Funding Request Cleaner",
    page_icon="📄",
    layout="wide",
)

TARGET_COLUMNS = [
    "CIO Name", "CIO Category", "Email", "Contact Name", "Supplier Number",
    "Activity FDM Worktag", "Primary Reviewer", "Secondary Reviewer",
    "Primary Done? (type Y/N)", "Secondary Done? (type Y/N)",
    "Needs Email? (type Y/N)", "Needs Hearing? (type Y/N)",
    "Allocation Entered + Request Returned (type Y/N)",
    "Scotty + Minseo Approved (type Y/N)", "Comments",
    "Amount Requested", "Amount Approved", "Amount Allocated",
    "Approval Rate", "Allocation Rate", "Amount Entered into Presence",
]

CURRENCY_COLS = [
    "Amount Requested",
    "Amount Approved",
    "Amount Allocated",
    "Amount Entered into Presence",
]

PERCENTAGE_COLS = ["Approval Rate", "Allocation Rate"]


def inject_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@400;500;600;700&display=swap');

        /* =========================
           GLOBAL FONT (PIXELIFY ONLY)
           EXCLUDE UPLOADER
        ========================== */
        html, body, .stApp,
        .stApp *:not([data-testid="stFileUploader"] * ) {
            font-family: "Pixelify Sans", cursive !important;
            color: #000000 !important;
        }

        .stApp {
            background: #ffffff;
        }

        h1, h2, h3, h4, h5, h6 {
            font-family: "Pixelify Sans", cursive !important;
            color: #000000 !important;
        }

        /* =========================
           FILE UPLOADER (DEFAULT FONT ONLY)
        ========================== */
        section[data-testid="stFileUploader"] {
            background: #ffffff !important;
            border: 2px dashed #d1d5db !important;
            border-radius: 10px;
            font-family: "IBM Plex Sans", sans-serif !important;
            color: #000000 !important;
        }

        section[data-testid="stFileUploader"] * {
            font-family: "IBM Plex Sans", sans-serif !important;
            color: #000000 !important;
        }

        /* =========================
           CARDS
        ========================== */
        .app-card {
            border: 1px solid #e5e7eb;
            border-radius: 12px;
            background: #ffffff;
            padding: 1rem 1.1rem;
        }

        /* =========================
           METRICS
        ========================== */
        div[data-testid="stMetric"] {
            border: 1px solid #e5e7eb;
            border-radius: 12px;
            background: #ffffff;
            padding: 0.8rem 1rem;
        }

        /* =========================
           DATAFRAME
        ========================== */
        div[data-testid="stDataFrame"] {
            border: 1px solid #e5e7eb;
            border-radius: 12px;
            overflow: hidden;
        }

        /* =========================
           BUTTONS
        ========================== */
        .stDownloadButton button,
        .stButton button {
            border-radius: 10px;
            border: 1px solid #d1d5db;
            background: #ffffff;
            color: #000000 !important;
            font-family: "Pixelify Sans", cursive !important;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


def clean_currency(x):
    if pd.isna(x):
        return np.nan
    if isinstance(x, (int, float)):
        return float(x)

    text = str(x).strip()
    negative = text.startswith("(") and text.endswith(")")
    cleaned = re.sub(r"[^\d.]", "", text)
    if not cleaned:
        return np.nan

    value = float(cleaned)
    return -value if negative else value


def clean_percentage(x):
    if pd.isna(x):
        return np.nan
    if isinstance(x, (int, float)):
        value = float(x)
        return value / 100 if value > 1 else value

    cleaned = re.sub(r"[^\d.]", "", str(x))
    if not cleaned:
        return np.nan

    value = float(cleaned)
    return value / 100 if value > 1 else value


def clean_boolean_text(x):
    if pd.isna(x):
        return np.nan
    text = str(x).strip().upper()
    if text in ["Y", "YES", "TRUE", "T", "1"]:
        return "Y"
    if text in ["N", "NO", "FALSE", "F", "0"]:
        return "N"
    return text


def find_header_row(df_raw):
    for idx, row in df_raw.iterrows():
        values = " | ".join(row.astype(str).tolist())
        if "CIO Name" in values or "CIO Category" in values:
            return idx
    return None


def load_csv(uploaded_file):
    raw_bytes = uploaded_file.getvalue()

    df_raw = pd.read_csv(io.BytesIO(raw_bytes), header=None)
    header_row_index = find_header_row(df_raw)

    if header_row_index is None:
        raise ValueError(
            "Could not find the header row. Update TARGET_COLUMNS or upload the correct file."
        )

    df_full = pd.read_csv(io.BytesIO(raw_bytes), header=header_row_index)
    df_full.columns = df_full.columns.astype(str).str.strip()

    missing_columns = []
    for col in TARGET_COLUMNS:
        if col not in df_full.columns:
            df_full[col] = np.nan
            missing_columns.append(col)

    df = df_full[TARGET_COLUMNS].copy()
    return df, header_row_index, missing_columns


def clean_dataframe(df):
    initial_rows = len(df)
    df = df.drop_duplicates().copy()
    dropped_dupes = initial_rows - len(df)

    for col in CURRENCY_COLS:
        df[col] = df[col].apply(clean_currency)

    for col in PERCENTAGE_COLS:
        df[col] = df[col].apply(clean_percentage)

    yn_cols = [col for col in df.columns if "(type Y/N)" in col]
    for col in yn_cols:
        df[col] = df[col].apply(clean_boolean_text)

    df["CIO Name"] = df["CIO Name"].apply(
        lambda x: str(x).strip() if pd.notna(x) else np.nan
    )
    df["Email"] = df["Email"].apply(
        lambda x: str(x).strip().lower() if pd.notna(x) else np.nan
    )
    df["Comments"] = df["Comments"].apply(
        lambda x: str(x).strip() if pd.notna(x) else np.nan
    )

    df = df.dropna(subset=["CIO Name", "Amount Requested"], how="all").copy()
    df = df[~df["CIO Name"].astype(str).str.strip().str.lower().eq("total")].copy()

    return df, dropped_dupes


def audit_dataframe(df):
    issues = []

    for index, row in df.iterrows():
        cio_name = row["CIO Name"] if pd.notna(row["CIO Name"]) else f"Row {index + 2}"
        row_issues = []

        missing_requested = pd.isna(row["Amount Requested"])
        missing_allocated = pd.isna(row["Amount Allocated"])
        missing_email = pd.isna(row["Email"]) or str(row["Email"]).strip() == ""

        if missing_requested or missing_allocated:
            row_issues.append(
                {
                    "Issue Type": "Missing Critical Amount",
                    "Severity": "Error",
                    "Message": "Missing 'Amount Requested' or 'Amount Allocated'.",
                }
            )
        else:
            req_amt = float(row["Amount Requested"])
            alloc_amt = float(row["Amount Allocated"])

            if alloc_amt < req_amt:
                no_comment = pd.isna(row["Comments"]) or str(row["Comments"]).strip() == ""
                if no_comment:
                    difference = req_amt - alloc_amt
                    row_issues.append(
                        {
                            "Issue Type": "Missing Reduction Justification",
                            "Severity": "Error",
                            "Message": f"Funding reduced by ${difference:,.2f}, no reason/comment provided.",
                        }
                    )

        if missing_email:
            row_issues.append(
                {
                    "Issue Type": "Missing Contact Info",
                    "Severity": "Warning",
                    "Message": "Missing contact info.",
                }
            )

        for issue in row_issues:
            issues.append(
                {
                    "Source Row": int(index) + 2,
                    "CIO Name": cio_name,
                    **issue,
                }
            )

    issues_df = pd.DataFrame(issues)

    if not issues_df.empty:
        severity_order = pd.CategoricalDtype(["Error", "Warning"], ordered=True)
        issues_df["Severity"] = issues_df["Severity"].astype(severity_order)
        issues_df = issues_df.sort_values(
            by=["Severity", "Issue Type", "CIO Name", "Source Row"]
        ).reset_index(drop=True)

    return issues_df


def format_for_display(df):
    display_df = df.copy()

    for col in CURRENCY_COLS:
        if col in display_df.columns:
            display_df[col] = display_df[col].apply(
                lambda x: "" if pd.isna(x) else f"${x:,.2f}"
            )

    for col in PERCENTAGE_COLS:
        if col in display_df.columns:
            display_df[col] = display_df[col].apply(
                lambda x: "" if pd.isna(x) else f"{x:.1%}"
            )

    return display_df


inject_css()

st.title("Data Cleaning DS Appropriations")


uploaded_file = st.file_uploader("Upload funding request CSV", type=["csv"])

if uploaded_file is None:
    st.info("Upload a CSV file to begin.")
    st.stop()

try:
    df_raw, header_row_index, missing_columns = load_csv(uploaded_file)
except Exception as exc:
    st.error(str(exc))
    st.stop()

df_clean, dropped_dupes = clean_dataframe(df_raw)
issues_df = audit_dataframe(df_clean)
display_df = format_for_display(df_clean)

critical_missing_count = 0
missing_justification_count = 0
missing_contact_count = 0

if not issues_df.empty:
    critical_missing_count = (issues_df["Issue Type"] == "Missing Critical Amount").sum()
    missing_justification_count = (
        issues_df["Issue Type"] == "Missing Reduction Justification"
    ).sum()
    missing_contact_count = (issues_df["Issue Type"] == "Missing Contact Info").sum()

summary_cols = st.columns(4)
summary_cols[0].metric("Rows Loaded", f"{len(df_clean):,}")
summary_cols[1].metric("Duplicates Removed", f"{dropped_dupes:,}")
summary_cols[2].metric("Audit Issues", f"{len(issues_df):,}")
summary_cols[3].metric("Missing Amounts", f"{critical_missing_count:,}")

st.markdown("### File Summary")
st.markdown(
    f"""
    <div class="app-card">
        <div><strong>Detected header row:</strong> {header_row_index + 1}</div>
        <div><strong>Missing target columns added as blank:</strong> {len(missing_columns)}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if missing_columns:
    st.warning("Some expected columns were not found and were added as blank columns.")
    st.write(missing_columns)
else:
    st.markdown('<div class="ok">All target columns were found.</div>', unsafe_allow_html=True)

st.markdown("### Audit Summary")
status_cols = st.columns(3)
with status_cols[0]:
    st.markdown(
        f'<div class="bad">Missing critical amounts: {critical_missing_count}</div>',
        unsafe_allow_html=True,
    )
with status_cols[1]:
    st.markdown(
        f'<div class="bad">Missing reduction justifications: {missing_justification_count}</div>',
        unsafe_allow_html=True,
    )
with status_cols[2]:
    st.markdown(
        f'<div class="warn">Missing contact info: {missing_contact_count}</div>',
        unsafe_allow_html=True,
    )

tab1, tab2, tab3 = st.tabs(["Audit Issues", "Cleaned Data", "Download"])

with tab1:
    if issues_df.empty:
        st.markdown('<div class="ok">No missing data or logical errors found.</div>', unsafe_allow_html=True)
    else:
        st.dataframe(issues_df.astype(str), use_container_width=True, hide_index=True)

with tab2:
    st.dataframe(display_df, use_container_width=True, hide_index=True)

with tab3:
    cleaned_csv = df_clean.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download cleaned CSV",
        data=cleaned_csv,
        file_name="Cleaned_CIO_Funding_Data.csv",
        mime="text/csv",
    )

