"""
app.py — Streamlit dashboard for the Lead Scoring & Segmentation Engine.

Run:  streamlit run app.py
(Runs the pipeline on first load, then lets you explore segments interactively.)
"""

import os
import pandas as pd
import streamlit as st

from pipeline import clean_leads, add_scores, add_segments, segment_summary

st.set_page_config(page_title="Lead Scoring & Segmentation Engine", layout="wide")


@st.cache_data
def load_pipeline():
    if not os.path.exists("data/raw_leads.csv"):
        import generate_data
        generate_data.main()
    raw = pd.read_csv("data/raw_leads.csv")
    clean, scorecard = clean_leads(raw)
    scored, auc = add_scores(clean)
    segmented = add_segments(scored)
    return raw, scorecard, scored, segmented, auc


raw, scorecard, scored, segmented, auc = load_pipeline()

st.title("Lead Scoring & Segmentation Engine")
st.caption("Raw CRM export → cleaned & deduplicated → scored → segmented for routing.")

# --- Data quality scorecard -------------------------------------------------
st.subheader("1 · Data quality (before → after cleaning)")
before, after = scorecard.iloc[0], scorecard.iloc[1]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Rows", int(after["rows"]), int(after["rows"] - before["rows"]))
c2.metric("Valid emails", f"{after['valid_email_pct']}%",
          f"{after['valid_email_pct'] - before['valid_email_pct']:.1f}")
c3.metric("Field completeness", f"{after['field_completeness_pct']}%",
          f"{after['field_completeness_pct'] - before['field_completeness_pct']:.1f}")
c4.metric("Duplicate rate", f"{after['duplicate_pct']}%",
          f"{after['duplicate_pct'] - before['duplicate_pct']:.1f}", delta_color="inverse")

# --- Segment overview -------------------------------------------------------
st.subheader("2 · Segments (fit × engagement priority grid)")
summary = segment_summary(segmented)
left, right = st.columns([1, 1])
with left:
    st.dataframe(summary, use_container_width=True, hide_index=True)
with right:
    grid = segmented.pivot_table(
        index="fit_band", columns="engagement_band",
        values="lead_id", aggfunc="count", fill_value=0
    ).sort_index()
    st.write("Lead counts by fit band (rows) × engagement band (cols)")
    st.dataframe(grid.style.background_gradient(cmap="Greens"),
                 use_container_width=True)

st.caption(f"Conversion model cross-validated AUC: {auc}")

# --- Explore leads ----------------------------------------------------------
st.subheader("3 · Explore scored leads")
tiers = st.multiselect("Filter by tier", options=["Hot", "Warm", "Cool", "Cold"],
                       default=["Hot", "Warm"])
view = segmented[segmented["tier"].isin(tiers)] if tiers else segmented
st.dataframe(
    view[["email", "company", "job_title", "industry", "source",
          "fit_score", "engagement_score", "lead_score",
          "conversion_probability", "priority_grade", "recommended_action"]]
    .sort_values("lead_score", ascending=False),
    use_container_width=True, hide_index=True,
)
