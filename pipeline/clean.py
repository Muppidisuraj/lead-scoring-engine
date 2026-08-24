"""
clean.py
---------
Cleans and deduplicates a raw CRM export, and returns a data-quality scorecard
(before vs. after) so the impact is measurable — not just "I cleaned the data."

This is the module that turns "98% CRM data accuracy" from a resume claim into
something a hiring manager can watch happen.
"""

import re
import numpy as np
import pandas as pd

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

COUNTRY_MAP = {
    "us": "United States", "usa": "United States", "u.s.": "United States",
    "united states": "United States",
}

CRITICAL_FIELDS = ["email", "company", "job_title"]


def _valid_email(value):
    if pd.isna(value):
        return False
    return bool(EMAIL_RE.match(str(value).strip()))


def data_quality_report(df, label):
    """Return a one-row dict summarizing the health of a dataframe."""
    total = len(df)
    valid_email = df["email"].apply(_valid_email).sum()
    completeness = 1 - df[CRITICAL_FIELDS].isna().mean().mean()
    dup_rate = df["email"].apply(
        lambda e: str(e).strip().lower() if pd.notna(e) else e
    ).duplicated().mean()
    return {
        "stage": label,
        "rows": total,
        "valid_email_pct": round(100 * valid_email / total, 1),
        "field_completeness_pct": round(100 * completeness, 1),
        "duplicate_pct": round(100 * dup_rate, 1),
    }


def clean_leads(raw: pd.DataFrame):
    """Clean, standardize, and dedupe. Returns (clean_df, scorecard_df)."""
    before = data_quality_report(raw, "raw")
    df = raw.copy()

    # --- Standardize text fields --------------------------------------------
    df["email"] = df["email"].astype("string").str.strip().str.lower()
    df["company"] = df["company"].astype("string").str.strip().str.title()
    df["first_name"] = df["first_name"].astype("string").str.strip().str.title()
    df["last_name"] = df["last_name"].astype("string").str.strip().str.title()

    # --- Normalize country to a single canonical value ----------------------
    df["country"] = (
        df["country"].astype("string").str.strip().str.lower()
        .map(COUNTRY_MAP).fillna(df["country"])
    )

    # --- Flag and drop invalid emails ---------------------------------------
    df["email_valid"] = df["email"].apply(_valid_email)
    df = df[df["email_valid"]].copy()

    # --- Drop rows missing any critical field -------------------------------
    df = df.dropna(subset=CRITICAL_FIELDS)

    # --- Parse dates --------------------------------------------------------
    for col in ["created_date", "last_activity_date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    df = df.dropna(subset=["created_date", "last_activity_date"])

    # --- Deduplicate on email, keeping the most recently active record ------
    df = (
        df.sort_values("last_activity_date")
        .drop_duplicates(subset="email", keep="last")
        .reset_index(drop=True)
    )

    df = df.drop(columns=["email_valid"])
    after = data_quality_report(df, "cleaned")

    scorecard = pd.DataFrame([before, after])
    return df, scorecard


if __name__ == "__main__":
    raw = pd.read_csv("data/raw_leads.csv")
    clean, card = clean_leads(raw)
    print(card.to_string(index=False))
