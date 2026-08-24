# Lead Scoring & Segmentation Engine

An end-to-end marketing-ops pipeline that takes a raw CRM export, cleans and
deduplicates it, scores every lead on fit and engagement, predicts conversion
probability with a machine-learning model, and segments contacts into a routing
grid sales and marketing can act on.

Built to demonstrate the core work of a CRM Analyst / Marketing Operations role:
data hygiene, lead scoring, segmentation, and reporting — using Python, SQL-style
data logic, scikit-learn, and Power BI (or the included Streamlit dashboard).

---

## What it does

1. **Cleans & deduplicates** a messy CRM export — standardizes casing and
   whitespace, normalizes country values, validates emails, drops records
   missing critical fields, and dedupes on email (keeping the most recently
   active record). Reports a **before → after data-quality scorecard**.
2. **Scores** each lead two ways:
   - a transparent, rule-based **Fit + Engagement score (0–100)** that anyone in
     sales can understand and trust, and
   - an ML **conversion probability** from a logistic-regression model trained on
     historical outcomes.
3. **Segments** leads into a **fit × engagement priority grid** (A1–C3) plus
   Hot / Warm / Cool / Cold tiers, each with a recommended action
   (route to sales / nurture / recycle).
4. **Outputs** clean CSVs ready for Power BI, and ships an interactive
   Streamlit dashboard.

## Project structure

```
lead-scoring-engine/
├── generate_data.py      # synthetic messy CRM export (swap for a real one anytime)
├── run.py                # end-to-end pipeline -> writes outputs to data/
├── app.py                # Streamlit dashboard
├── pipeline/
│   ├── clean.py          # cleaning, dedup, data-quality scorecard
│   ├── score.py          # rule-based scoring + ML conversion probability
│   └── segment.py        # tiers + fit x engagement priority grid
├── data/                 # generated CSVs (raw + scored + summaries)
└── requirements.txt
```

## Quickstart

```bash
pip install -r requirements.txt
python generate_data.py     # create the sample raw export
python run.py               # clean -> score -> segment -> write outputs
streamlit run app.py        # (optional) interactive dashboard
```

`run.py` prints the data-quality scorecard, the model AUC, and the segment
breakdown, and writes three files to `data/`:

- `scored_leads.csv` — the full enriched dataset (load this into Power BI)
- `segment_summary.csv` — segment sizes + average conversion probability
- `data_quality_report.csv` — the before/after cleaning scorecard

## Using your own data

Replace `generate_data.py`'s output with a real CRM export saved as
`data/raw_leads.csv`, keeping these columns: `lead_id, first_name, last_name,
email, company, job_title, industry, company_size, country, source,
created_date, last_activity_date, page_views, emails_opened, form_submissions,
demo_requested, converted`. Adjust the scoring weights in `pipeline/score.py`
to match your ideal-customer profile.

## Wiring it to Power BI

1. Run `python run.py` to produce `data/scored_leads.csv`.
2. In Power BI Desktop: **Get Data → Text/CSV →** `scored_leads.csv`.
3. Suggested visuals:
   - **Card:** count of Hot leads and total pipeline value
   - **Matrix:** `fit_band` (rows) × `engagement_band` (cols), values = lead count
   - **Bar:** leads by `source` colored by `tier`
   - **Scatter:** `fit_score` vs `engagement_score`, size = `conversion_probability`
   - **Table:** top leads by `lead_score` with `recommended_action`
4. Point the source at the CSV folder so a refresh re-pulls after each pipeline run.

---

## Resume entry

> **Lead Scoring & Segmentation Engine** — Python, scikit-learn, SQL, Power BI
> Built an end-to-end pipeline that cleans and deduplicates raw CRM exports
> (raising field completeness and eliminating duplicate records), scores leads on
> firmographic fit and behavioral engagement, predicts conversion likelihood with
> a logistic-regression model, and segments contacts into a fit × engagement
> routing grid — surfacing high-intent leads for prioritized outreach and
> automating manual list preparation.

Keep the resume version metric-light since the sample data is synthetic; let it
read as a capability demonstration.

## Talking points for interviews

- **Why two scores?** The rule-based score is *explainable* — sales won't route
  on a black box. The model score adds *lift* by learning from real outcomes.
  Shipping both is a deliberate marketing-ops tradeoff between trust and accuracy.
- **Data hygiene first.** Scoring dirty data just launders bad inputs. The
  before/after scorecard makes the cleaning impact measurable, not assumed.
- **Recency decay.** A lead who was hot three months ago isn't hot now — the
  engagement score decays with time since last activity, so routing reflects
  current intent.
- **The priority grid maps to action.** A1 (high fit, high engagement) goes to
  sales today; A3 (high fit, cold) goes to nurture, not the trash; C1 (great
  engagement, poor fit) gets a light touch. Every segment has a "so what."
