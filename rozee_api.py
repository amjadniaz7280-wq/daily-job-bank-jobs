"""Rozee.pk jobs via API.SH (fail-open).

Key from env ROZEE_API_KEY (GitHub Secret). Missing key -> empty list,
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
ENDPOINT = "https://api.api.sh/rozee/v1/search"


def _jobs_from(payload):
    """Exact envelope unknown: accept list, {jobs:[...]}, {data:[...]},
    {results:[...]} (and one level of nesting inside data)."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("jobs", "data", "results", "items"):
            val = payload.get(key)
            if isinstance(val, list):
                return val
            if isinstance(val, dict):
                inner = _jobs_from(val)
                if inner:
                    return inner
    return []


def _normalize(j):
    if not isinstance(j, dict):
        return None
    title = str(j.get("title") or "").strip()
    url = str(j.get("url") or j.get("link") or j.get("apply_url") or "").strip()
    if not url and j.get("id"):
        url = "https://www.rozee.pk/job/%s" % j["id"]
    if not title or not url:
        return None
    company = j.get("company") or j.get("company_name") or ""
    if isinstance(company, dict):
        company = company.get("name") or ""
    city = j.get("city") or j.get("location") or "Karachi"
    if isinstance(city, dict):
        city = city.get("name") or "Karachi"
    return {
        "title": title,
        "company": str(company).strip(),
        "url": url,
        "location": str(city).strip() or "Karachi",
        "description": str(j.get("description") or j.get("snippet") or "").strip(),
        "date_posted": str(j.get("posted_at") or j.get("date_posted") or j.get("posted_date") or ""),
    }


def scrape():
    key = os.environ.get("ROZEE_API_KEY", "").strip()
    if not key:
        print("rozee: ROZEE_API_KEY not set, skipping (fail-open)")
        return []
    try:
        import requests
    except Exception as e:
        print("rozee: requests unavailable, skipping", e)
        return []
    jobs, seen = [], set()
    for kw in QUERIES:
        try:
            r = requests.get(
                ENDPOINT,
                params={"q": kw, "city": "karachi"},
                headers={"x-api-key": key, "Accept": "application/json"},
                timeout=30,
            )
            if r.status_code != 200:
                print("rozee:", kw, "HTTP", r.status_code)
                continue
            for raw in _jobs_from(r.json()):
                job = _normalize(raw)
                if job and job["url"] not in seen:
                    seen.add(job["url"])
                    jobs.append(job)
        except Exception as e:
            print("rozee:", kw, "FAIL-OPEN", e)
            continue
    print("rozee: fetched", len(jobs))
    return jobs


if __name__ == "__main__":
    result = scrape()
    print("rozee total", len(result))
    sys.exit(0)
