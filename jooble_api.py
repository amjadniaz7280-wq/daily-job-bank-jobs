"""Jooble Pakistan jobs (fail-open).

Key from env JOOBLE_API_KEY (GitHub Secret). Missing key -> empty list,
exit 0. Never raises: any error returns what was collected so far.
Output schema matches karachi_jobs.json:
{title, company, url, location, description, date_posted}
"""
import os
import sys

QUERIES = [
    "supply chain manager",
    "warehouse manager",
    "inventory manager",
    "head of supply chain",
]
ENDPOINT = "https://pk.jooble.org/api/"


def _normalize(j):
    if not isinstance(j, dict):
        return None
    title = str(j.get("title") or "").strip()
    url = str(j.get("link") or j.get("url") or "").strip()
    if not title or not url:
        return None
    return {
        "title": title,
        "company": str(j.get("company") or "").strip(),
        "url": url,
        "location": str(j.get("location") or "Karachi").strip() or "Karachi",
        "description": str(j.get("snippet") or j.get("description") or "").strip(),
        "date_posted": str(j.get("updated") or j.get("date_posted") or ""),
    }


def scrape():
    key = os.environ.get("JOOBLE_API_KEY", "").strip()
    if not key:
        print("jooble: JOOBLE_API_KEY not set, skipping (fail-open)")
        return []
    try:
        import requests
    except Exception as e:
        print("jooble: requests unavailable, skipping", e)
        return []
    jobs, seen = [], set()
    for kw in QUERIES:
        try:
            r = requests.post(
                ENDPOINT + key,
                json={"keywords": kw, "location": "Karachi"},
                headers={"Content-Type": "application/json"},
                timeout=30,
            )
            if r.status_code != 200:
                print("jooble:", kw, "HTTP", r.status_code)
                continue
            payload = r.json()
            raw_jobs = payload.get("jobs") if isinstance(payload, dict) else payload
            if not isinstance(raw_jobs, list):
                print("jooble:", kw, "unexpected envelope")
                continue
            for raw in raw_jobs:
                job = _normalize(raw)
                if job and job["url"] not in seen:
                    seen.add(job["url"])
                    jobs.append(job)
        except Exception as e:
            print("jooble:", kw, "FAIL-OPEN", e)
            continue
    print("jooble: fetched", len(jobs))
    return jobs


if __name__ == "__main__":
    result = scrape()
    print("jooble total", len(result))
    sys.exit(0)
