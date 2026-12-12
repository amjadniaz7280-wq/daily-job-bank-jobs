"""Jooble Pakistan jobs via API.SH (primary) + direct Jooble (fallback).

Primary (2026-12-12): API.SH Jooble endpoint, same API.SH key as Rozee
(env ROZEE_API_KEY, header x-api-key):
  GET https://api.api.sh/jooble/v1/search?q=<kw>&country=pk&location=Karachi
Direct Jooble keys are region-specific and the issued key 403s on both
pk.jooble.org and jooble.org (runs #21/#22), so direct POST is only a
fallback when API.SH yields nothing AND env JOOBLE_API_KEY is set.
Fail-open: missing keys / any error -> empty list, exit 0, never raises.
Output schema matches karachi_jobs.json:
{title, company, url, location, description, date_posted}
"""
import datetime as _dt
import os
import re
import sys

# 2 queries, parallel, 90s timeout each (wall ~90s, inside merge 120s
# per-source budget) - same pattern/credit math as rozee_api.py.
QUERIES = [
    "supply chain manager",
    "warehouse manager",
]
TIMEOUT_S = 90
APISH_ENDPOINT = "https://api.api.sh/jooble/v1/search"
# Direct fallback hosts (region-specific keys; probe pk first).
HOSTS = ["https://pk.jooble.org/api/", "https://jooble.org/api/"]

# --- Quality filter: same as mustakbil_scraper (SK is 10+ yrs senior) ---
_JUNIOR = re.compile(r"\b(intern|internship|trainee|graduate|fresher|entry[- ]level)\b", re.I)
_LOW = re.compile(r"\b(supervisor|assistant|officer)\b", re.I)
_SENIOR = re.compile(r"\b(head|manager|senior|lead|chief|director|gm|general manager)\b", re.I)


def _quality_ok(title, date_posted=""):
    t = title or ""
    if _JUNIOR.search(t):
        return False
    if _LOW.search(t) and not _SENIOR.search(t):
        return False
    d = str(date_posted or "")[:10]
    try:
        posted = _dt.date.fromisoformat(d)
        if (_dt.date.today() - posted).days > 14:
            return False
    except Exception:
        pass
    return True


def _jobs_from(payload):
    """Accept list, {jobs:[...]}, {data:[...]}, {results:[...]},
    {items:[...]} (and one level of nesting inside a dict value)."""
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
    if not title or not url:
        return None
    company = j.get("company") or j.get("company_name") or ""
    if isinstance(company, dict):
        company = company.get("name") or ""
    location = j.get("location") or j.get("city") or "Karachi"
    if isinstance(location, dict):
        location = location.get("name") or "Karachi"
    date_posted = (j.get("posted_at") or j.get("date_posted")
                   or j.get("posted_date") or j.get("updated")
                   or j.get("date") or j.get("published_at") or "")
    return {
        "title": title,
        "company": str(company).strip(),
        "url": url,
        "location": str(location).strip() or "Karachi",
        "description": str(j.get("description") or j.get("snippet") or "").strip(),
        "date_posted": str(date_posted),
    }


def _filter(jobs, source):
    kept, dropped = [], []
    for j in jobs:
        (kept if _quality_ok(j["title"], j["date_posted"]) else dropped).append(j)
    print("jooble[%s]: pre-filter" % source, len(jobs), "kept", len(kept),
          "dropped", [(j["title"], j["date_posted"][:10]) for j in dropped],
          flush=True)
    return kept


def _scrape_apish(requests, key):
    def _one(kw):
        """One query, retry once ONLY on fast 5xx (retrying a 90s timeout
        would blow the 120s merge budget and burn another credit)."""
        for attempt in (1, 2):
            try:
                r = requests.get(
                    APISH_ENDPOINT,
                    params={"q": kw, "country": "pk", "location": "Karachi"},
                    headers={"x-api-key": key, "Accept": "application/json"},
                    timeout=TIMEOUT_S,
                )
                if r.status_code >= 500 and attempt == 1:
                    print("jooble[apish]:", kw, "HTTP", r.status_code,
                          "retrying once", flush=True)
                    continue
                if r.status_code != 200:
                    print("jooble[apish]:", kw, "HTTP", r.status_code,
                          r.text[:200], flush=True)
                    return []
                return [j for j in (_normalize(x) for x in _jobs_from(r.json())) if j]
            except Exception as e:
                print("jooble[apish]:", kw, "FAIL-OPEN",
                      type(e).__name__, str(e)[:120], flush=True)
                return []
        return []

    jobs, seen = [], set()
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=len(QUERIES)) as ex:
        for batch in ex.map(_one, QUERIES):
            for job in batch:
                if job["url"] not in seen:
                    seen.add(job["url"])
                    jobs.append(job)
    return _filter(jobs, "apish")


def _scrape_direct(requests, key):
    """Legacy direct Jooble POST; probe pk host, then jooble.org."""
    jobs, seen = [], set()
    host = None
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
                    print("jooble[direct]:", kw, base.split("/")[2], "HTTP",
                          r.status_code, r.text[:200].replace(key, "***"),
                          flush=True)
                    continue
                host = base
                for raw in _jobs_from(r.json()):
                    job = _normalize(raw)
                    if job and job["url"] not in seen:
                        seen.add(job["url"])
                        jobs.append(job)
                break
            except Exception as e:
                print("jooble[direct]:", kw, base.split("/")[2], "FAIL-OPEN",
                      type(e).__name__, str(e)[:120], flush=True)
                continue
        if host is None:
            print("jooble[direct]: both hosts failed on first query, stopping "
                  "(key invalid/not activated/wrong region)", flush=True)
            break
    return _filter(jobs, "direct")


def scrape():
    try:
        import requests
    except Exception as e:
        print("jooble: requests unavailable, skipping", e)
        return []
    apish_key = os.environ.get("ROZEE_API_KEY", "").strip()
    if apish_key:
        jobs = _scrape_apish(requests, apish_key)
        if jobs:
            print("jooble: fetched", len(jobs), "via apish")
            return jobs
        print("jooble: apish yielded 0, trying direct fallback", flush=True)
    else:
        print("jooble: ROZEE_API_KEY not set, apish route skipped (fail-open)")
    direct_key = os.environ.get("JOOBLE_API_KEY", "").strip()
    if not direct_key:
        print("jooble: JOOBLE_API_KEY not set, direct fallback skipped (fail-open)")
        print("jooble: fetched 0")
        return []
    jobs = _scrape_direct(requests, direct_key)
    print("jooble: fetched", len(jobs), "via direct")
    return jobs


if __name__ == "__main__":
    result = scrape()
    print("jooble total", len(result))
    sys.exit(0)
