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
# Jooble keys are REGION-specific (official help, checked 2026-12-12):
# a key issued on jooble.org works only there (US listings), a pk.jooble.org
# key only on pk host. 403 = invalid/missing key OR wrong regional host.
# Probe pk first with query 1; on 403 try jooble.org once; whichever host
# returns 200 is used for remaining queries. Both 403 -> stop (key invalid/
# not activated/wrong copy), do not burn remaining queries.
HOSTS = ["https://pk.jooble.org/api/", "https://jooble.org/api/"]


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
    host = None  # decided by first successful query
    for kw in QUERIES:
        for base in ([host] if host else HOSTS):
            try:
                r = requests.post(
                    base + key,
                    json={"keywords": kw, "location": "Karachi"},
                    headers={"Content-Type": "application/json",
                             "Accept": "application/json",
                             "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0"},
                    timeout=30,
                )
                if r.status_code != 200:
                    print("jooble:", kw, base.split("/")[2], "HTTP", r.status_code,
                          r.text[:200].replace(key, "***"), flush=True)
                    continue
                host = base
                payload = r.json()
                raw_jobs = payload.get("jobs") if isinstance(payload, dict) else payload
                if not isinstance(raw_jobs, list):
                    print("jooble:", kw, "unexpected envelope", flush=True)
                    break
                for raw in raw_jobs:
                    job = _normalize(raw)
                    if job and job["url"] not in seen:
                        seen.add(job["url"])
                        jobs.append(job)
                break
            except Exception as e:
                print("jooble:", kw, base.split("/")[2], "FAIL-OPEN",
                      type(e).__name__, str(e)[:120], flush=True)
                continue
        if host is None:
            print("jooble: both hosts failed on first query, stopping "
                  "(key invalid/not activated/wrong region)", flush=True)
            break
    print("jooble: fetched", len(jobs))
    return jobs


if __name__ == "__main__":
    result = scrape()
    print("jooble total", len(result))
    sys.exit(0)
