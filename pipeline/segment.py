"""
segment.py
-----------
Turns scores into segments a sales team can act on:

- tier: Hot / Warm / Cool / Cold  (based on overall lead_score)
- priority_grade: a fit x engagement matrix (A1..C3), the classic marketing-ops
  routing grid. High fit + high engagement (A1) goes to sales now; high fit +
  low engagement (A3) goes to nurture; low fit + high engagement (C1) is a
  marketing-qualified-but-not-ideal lead worth a lighter touch.
"""

import pandas as pd


def tier_from_score(score):
    # Thresholds calibrated to the score distribution: Hot ~= top 10%,
    # Warm ~= next 20%, Cool ~= middle, Cold = bottom.
    if score >= 50:
        return "Hot"
    if score >= 38:
        return "Warm"
    if score >= 25:
        return "Cool"
    return "Cold"


def _bucket(value, thresholds, labels):
    for t, label in zip(thresholds, labels):
        if value >= t:
            return label
    return labels[-1]


def add_segments(df: pd.DataFrame):
    df = df.copy()
    df["tier"] = df["lead_score"].apply(tier_from_score)

    # Fit band: A (>=35), B (>=20), C (<20) out of 50
    df["fit_band"] = df["fit_score"].apply(
        lambda v: _bucket(v, [35, 20, 0], ["A", "B", "C"])
    )
    # Engagement band: 1 (>=10), 2 (>=5), 3 (<5). Calibrated to the real spread
    # (engagement scores concentrate low once recency decay is applied).
    df["engagement_band"] = df["engagement_score"].apply(
        lambda v: _bucket(v, [10, 5, 0], ["1", "2", "3"])
    )
    df["priority_grade"] = df["fit_band"] + df["engagement_band"]

    # A simple recommended action per grade — the "so what" for sales/marketing.
    action = {
        "A1": "Route to sales now", "A2": "Route to sales now", "B1": "Route to sales now",
        "A3": "Fast-track nurture", "B2": "Fast-track nurture", "C1": "Fast-track nurture",
        "B3": "Standard nurture", "C2": "Standard nurture",
        "C3": "Low-touch / recycle",
    }
    df["recommended_action"] = df["priority_grade"].map(action).fillna("Standard nurture")
    return df


def segment_summary(df: pd.DataFrame):
    """Segment sizes + average conversion probability, for the dashboard."""
    summary = (
        df.groupby(["priority_grade", "recommended_action"])
        .agg(leads=("lead_id", "count"),
             avg_score=("lead_score", "mean"),
             avg_conv_prob=("conversion_probability", "mean"))
        .round(2)
        .reset_index()
        .sort_values("avg_conv_prob", ascending=False)
    )
    return summary


if __name__ == "__main__":
    from clean import clean_leads
    from score import add_scores
    raw = pd.read_csv("data/raw_leads.csv")
    clean, _ = clean_leads(raw)
    scored, _ = add_scores(clean)
    seg = add_segments(scored)
    print(segment_summary(seg).to_string(index=False))
