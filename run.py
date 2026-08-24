"""
run.py
-------
End-to-end pipeline: raw export -> clean -> score -> segment -> outputs.

Run:  python run.py
Outputs (data/):
  scored_leads.csv        full enriched dataset -> load into Power BI
  segment_summary.csv     segment sizes + conversion prob -> dashboard cards
  data_quality_report.csv before/after cleaning scorecard
"""

import os
import pandas as pd
from pipeline import clean_leads, add_scores, add_segments, segment_summary

RAW = "data/raw_leads.csv"


def main():
    if not os.path.exists(RAW):
        print("No raw data found — generating it first...")
        import generate_data
        generate_data.main()

    raw = pd.read_csv(RAW)
    print(f"Loaded {len(raw)} raw leads.\n")

    clean, scorecard = clean_leads(raw)
    print("Data quality (before -> after cleaning):")
    print(scorecard.to_string(index=False), "\n")

    scored, auc = add_scores(clean)
    print(f"Trained conversion model — cross-validated AUC: {auc}\n")

    segmented = add_segments(scored)
    summary = segment_summary(segmented)
    print("Segment breakdown:")
    print(summary.to_string(index=False), "\n")

    segmented.to_csv("data/scored_leads.csv", index=False)
    summary.to_csv("data/segment_summary.csv", index=False)
    scorecard.to_csv("data/data_quality_report.csv", index=False)
    print("Wrote: data/scored_leads.csv, data/segment_summary.csv, "
          "data/data_quality_report.csv")


if __name__ == "__main__":
    main()
