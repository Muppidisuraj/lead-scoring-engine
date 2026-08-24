"""
score.py
---------
Two scores per lead:

1. A transparent, rule-based score (Fit + Engagement, 0-100) — the kind marketing
   ops can explain to sales in one sentence. Nobody trusts a black box for routing.
2. An ML conversion probability (logistic regression) — the "which of these are
   actually likely to close" signal, learned from historical outcomes.

Keeping both is deliberate: the rules give explainability, the model gives lift.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import cross_val_score

SENIOR_TITLES = {"VP of Marketing", "Director of Demand Gen", "CMO",
                 "Head of Growth", "Marketing Operations Manager"}
MID_TITLES = {"Marketing Manager", "CRM Analyst", "Campaign Manager",
              "Marketing Analyst"}
TARGET_INDUSTRIES = {"SaaS", "Finance", "Healthcare"}


def fit_score(row):
    """Firmographic fit, 0-50. Are they the right kind of buyer?"""
    s = 0
    if row["job_title"] in SENIOR_TITLES:
        s += 25
    elif row["job_title"] in MID_TITLES:
        s += 15
    else:
        s += 5
    if row["industry"] in TARGET_INDUSTRIES:
        s += 15
    if row["company_size"] >= 500:
        s += 10
    elif row["company_size"] >= 200:
        s += 5
    return s


def engagement_score(row, max_recency_days=90):
    """Behavioral engagement, 0-50. How interested are they, and how recently?"""
    s = 0
    s += min(row["page_views"], 20) * 0.5          # up to 10
    s += min(row["emails_opened"], 20) * 0.75       # up to 15
    s += min(row["form_submissions"], 5) * 3        # up to 15
    if row["demo_requested"]:
        s += 10
    # Recency decay — a hot lead from 3 months ago is not a hot lead.
    days_since = (pd.Timestamp.today() - row["last_activity_date"]).days
    recency_factor = max(0, 1 - days_since / max_recency_days)
    return round(min(s, 50) * (0.5 + 0.5 * recency_factor), 1)


def add_scores(df: pd.DataFrame):
    df = df.copy()
    df["fit_score"] = df.apply(fit_score, axis=1)
    df["engagement_score"] = df.apply(engagement_score, axis=1)
    df["lead_score"] = (df["fit_score"] + df["engagement_score"]).round(1)

    # --- ML conversion probability ------------------------------------------
    features = ["fit_score", "engagement_score", "company_size",
                "page_views", "emails_opened", "form_submissions"]
    X = df[features]
    y = df["converted"]

    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    # Quick sanity check on model quality — printed for the portfolio write-up.
    auc = cross_val_score(model, X, y, cv=5, scoring="roc_auc").mean()
    model.fit(X, y)
    df["conversion_probability"] = model.predict_proba(X)[:, 1].round(3)

    return df, round(auc, 3)


if __name__ == "__main__":
    from clean import clean_leads
    raw = pd.read_csv("data/raw_leads.csv")
    clean, _ = clean_leads(raw)
    scored, auc = add_scores(clean)
    print(f"Model AUC: {auc}")
    print(scored[["email", "fit_score", "engagement_score",
                  "lead_score", "conversion_probability"]].head())
