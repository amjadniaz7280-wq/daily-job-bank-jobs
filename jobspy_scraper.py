#!/usr/bin/env python3
"""
Daily Job Bank - Karachi job scraper (FREE, no API keys, no card).

Searches Karachi inventory / warehouse / supply-chain / MIS jobs on
Indeed, LinkedIn, Bayt and Glassdoor using JobSpy (MIT, free) and writes
the structured results to karachi_jobs.json (repo root).

Runs on GitHub Actions (free tier) every 6 hours. n8n reads the JSON from
the repo's raw URL - no server, no PC needed.

Each entry in karachi_jobs.json has EXACTLY these keys:
    title, company, url, location, description, date_posted
"""

import json
import os
import time

SEARCH_TERMS = [
    "inventory control",
    "warehouse supervisor",
    "store officer",
    "inventory officer",
    "supply chain",
    "MIS executive",
    "store keeper",
]

SITES = ["indeed", "linkedin", "bayt", "glassdoor"]

LOCATION = "Karachi, Pakistan"
RESULTS_PER_CALL = 10
HOURS_OLD = 168  # last 7 days

HERE = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(HERE, "karachi_jobs.json")

OUTPUT_KEYS = ["title", "company", "url", "location", "description", "date_posted"]


def clean_value(value):
    """Normalise one value for JSON: NaN/NaT/None -> None, dates -> ISO text."""
    if value is None:
        return None
    try:
        if value != value:
            return None
    except Exception:
        pass
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:
            return str(value)
    if isinstance(value, str):
        value = value.strip()
        return value if value else None
    return value


def normalize_row(row):
    """One raw JobSpy row (dict-like) -> exactly the six output keys."""
    return {
        "title": clean_value(row.get("title")),
        "company": clean_value(row.get("company")),
        "url": clean_value(row.get("job_url")),
        "location": clean_value(row.get("location")),
        "description": clean_value(row.get("description")),
        "date_posted": clean_value(row.get("date_posted")),
    }


def normalize_rows(rows):
    return [normalize_row(r) for r in rows]


def dedupe_jobs(jobs):
    """Dedupe by job URL (case-insensitive). Keeps the first copy."""
    seen = set()
    out = []
    for job in jobs:
        url = (job.get("url") or "").strip().lower()
        if not url:
            continue
        if url in seen:
            continue
        seen.add(url)
        out.append(job)
    return out


def write_jobs(jobs, path=OUTPUT_PATH):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(jobs, f, ensure_ascii=False, indent=2)
    return path


def scrape_all():
    from jobspy import scrape_jobs  # lazy import - module stays importable without it

    all_rows = []
    stats = {}
    for site in SITES:
        site_rows = []
        for term in SEARCH_TERMS:
            try:
                jobs_df = scrape_jobs(
                    site_name=site,
                    search_term=term,
                    location=LOCATION,
                    results_wanted=RESULTS_PER_CALL,
                    hours_old=HOURS_OLD,
                    country_indeed="Pakistan",
                )
                if jobs_df is not None and len(jobs_df) > 0:
                    site_rows.extend(jobs_df.to_dict("records"))
            except Exception as e:  # noqa: BLE001 - one term failing must not kill the run
                print(f"[{site}] '{term}' failed: {e}")
            time.sleep(2)
        stats[site] = len(site_rows)
        print(f"[{site}] {len(site_rows)} rows")
        all_rows.extend(site_rows)
    return all_rows, stats


def main():
    try:
        rows, stats = scrape_all()
        jobs = dedupe_jobs(normalize_rows(rows))
    except Exception as e:  # noqa: BLE001 - never crash the scheduled run
        print(f"Scrape failed entirely ({e}); writing empty array.")
        jobs = []
        stats = {}
    write_jobs(jobs)
    print(f"Wrote {len(jobs)} jobs to {OUTPUT_PATH} (per-site rows: {stats})")


if __name__ == "__main__":
    main()
