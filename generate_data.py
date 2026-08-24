"""
generate_data.py
------------------
Creates a synthetic CRM lead export that looks like a real one straight out of
HubSpot/Zoho: realistic firmographic + engagement fields, plus deliberate mess
(duplicates, missing values, inconsistent formatting) so the cleaning module has
something real to fix.

Run:  python generate_data.py
Out:  data/raw_leads.csv
"""

import random
import numpy as np
import pandas as pd
from faker import Faker

fake = Faker()
Faker.seed(42)
random.seed(42)
np.random.seed(42)

N_LEADS = 2000

INDUSTRIES = ["SaaS", "Manufacturing", "Healthcare", "Finance", "Retail",
              "Education", "Logistics", "Real Estate", "Nonprofit"]
# Industries we consider a strong fit for our (imaginary) product:
TARGET_INDUSTRIES = {"SaaS", "Finance", "Healthcare"}

SOURCES = ["Organic Search", "Paid Search", "LinkedIn", "Email",
           "Webinar", "Referral", "Trade Show", "Cold Outbound"]

SENIOR_TITLES = ["VP of Marketing", "Director of Demand Gen", "CMO",
                 "Head of Growth", "Marketing Operations Manager"]
MID_TITLES = ["Marketing Manager", "CRM Analyst", "Campaign Manager",
              "Marketing Analyst"]
JUNIOR_TITLES = ["Marketing Coordinator", "Marketing Associate", "Intern"]

# Different spellings for the same country -> gives the cleaner real work to do.
COUNTRY_VARIANTS = ["US", "USA", "U.S.", "United States", "united states"]


def make_lead(i):
    industry = random.choice(INDUSTRIES)
    tier = random.choices(["senior", "mid", "junior"], weights=[0.2, 0.5, 0.3])[0]
    title = random.choice(
        {"senior": SENIOR_TITLES, "mid": MID_TITLES, "junior": JUNIOR_TITLES}[tier]
    )
    company_size = random.choice([10, 50, 200, 500, 1000, 5000])
    first = fake.first_name()
    last = fake.last_name()
    company = fake.company()
    # base email, sometimes with random casing/whitespace mess added later
    email = f"{first}.{last}@{company.split()[0].lower()}.com"

    created = fake.date_between(start_date="-180d", end_date="-30d")
    last_activity = fake.date_between(start_date=created, end_date="today")

    # Engagement — correlated a bit with seniority/fit so scoring has signal.
    base = {"senior": 3, "mid": 2, "junior": 1}[tier]
    page_views = max(0, int(np.random.poisson(base * 3)))
    emails_opened = max(0, int(np.random.poisson(base * 2)))
    form_submissions = max(0, int(np.random.poisson(base * 0.6)))
    demo_requested = random.random() < (0.05 * base)

    # A hidden "true" conversion, driven by fit + engagement, for the ML model
    # to learn. This mimics your historical "won" flag in a real CRM.
    fit = (title in SENIOR_TITLES) + (industry in TARGET_INDUSTRIES) + (company_size >= 500)
    engage = page_views + 2 * emails_opened + 4 * form_submissions + 8 * demo_requested
    prob = 1 / (1 + np.exp(-(0.4 * fit + 0.05 * engage - 3)))
    converted = int(random.random() < prob)

    return {
        "lead_id": i,
        "first_name": first,
        "last_name": last,
        "email": email,
        "company": company,
        "job_title": title,
        "industry": industry,
        "company_size": company_size,
        "country": random.choice(COUNTRY_VARIANTS),
        "source": random.choice(SOURCES),
        "created_date": created,
        "last_activity_date": last_activity,
        "page_views": page_views,
        "emails_opened": emails_opened,
        "form_submissions": form_submissions,
        "demo_requested": demo_requested,
        "converted": converted,
    }


def inject_mess(df):
    """Add the real-world grime a clean generator wouldn't: dupes, blanks,
    inconsistent casing/whitespace, and a few malformed emails."""
    # 1. Inconsistent email casing / stray whitespace on ~15% of rows
    mask = df.sample(frac=0.15, random_state=1).index
    df.loc[mask, "email"] = df.loc[mask, "email"].str.upper().apply(lambda e: f"  {e} ")

    # 2. Inconsistent company casing / whitespace
    mask = df.sample(frac=0.15, random_state=2).index
    df.loc[mask, "company"] = df.loc[mask, "company"].str.lower()

    # 3. Missing emails (~4%) and missing companies (~3%)
    df.loc[df.sample(frac=0.04, random_state=3).index, "email"] = np.nan
    df.loc[df.sample(frac=0.03, random_state=4).index, "company"] = np.nan

    # 4. A handful of malformed emails
    bad = df.sample(frac=0.02, random_state=5).index
    df.loc[bad, "email"] = df.loc[bad, "first_name"].str.lower() + "@@bad_email"

    # 5. Duplicate ~8% of leads (same person entered twice, different casing/id)
    dupes = df.sample(frac=0.08, random_state=6).copy()
    dupes["lead_id"] = range(len(df) + 1, len(df) + 1 + len(dupes))
    dupes["email"] = dupes["email"].astype(str).str.upper()
    df = pd.concat([df, dupes], ignore_index=True)

    return df


def main():
    rows = [make_lead(i) for i in range(1, N_LEADS + 1)]
    df = pd.DataFrame(rows)
    df = inject_mess(df)
    df = df.sample(frac=1, random_state=7).reset_index(drop=True)  # shuffle
    df.to_csv("data/raw_leads.csv", index=False)
    print(f"Wrote data/raw_leads.csv  ({len(df)} rows, {df['email'].isna().sum()} missing emails)")


if __name__ == "__main__":
    main()
