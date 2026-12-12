"""Mustakbil Karachi scraper. robots.txt: Allow / for * (checked 2026-12-12).
Fail-open: returns [] on any error. Schema matches karachi_jobs.json."""
import re, time, requests
from bs4 import BeautifulSoup

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
PAGES = ["https://www.mustakbil.com/jobs/pakistan/karachi/supply-chain",
         "https://www.mustakbil.com/jobs/pakistan/karachi"]
RELEVANT = re.compile(r"inventory|warehouse|stock|store|supply chain|logistic|material|dispatch|distribution|scm|mis|procurement|import", re.I)
JUNIOR = re.compile(r"\b(intern|trainee|fresher|graduate|entry[- ]level)\b", re.I)
# --- Quality filter (2026-12-12): SK is 10+ yrs senior ---
import datetime as _dt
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


def scrape(max_detail=15):
    jobs, seen = [], set()
    for page in PAGES:
        try:
            r = requests.get(page, headers=H, timeout=25)
            if r.status_code != 200:
                continue
        except Exception:
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            m = re.search(r"/jobs/job/(\d+)", a["href"])
            title = a.get_text(" ", strip=True)
            if not m or not title or title == "View job" or m.group(1) in seen:
                continue
            if not RELEVANT.search(title) or JUNIOR.search(title):
                continue
            seen.add(m.group(1))
            jobs.append({"title": title, "company": "", "url": "https://www.mustakbil.com" + a["href"].split("?")[0],
                         "location": "Karachi, Pakistan", "description": "", "date_posted": ""})
        time.sleep(2)
    # enrich first N with company/description from detail page (JSON-LD if present)
    for j in jobs[:max_detail]:
        try:
            r = requests.get(j["url"], headers=H, timeout=25)
            if r.status_code != 200:
                continue
            s = BeautifulSoup(r.text, "html.parser")
            import json
            for tag in s.find_all("script", type="application/ld+json"):
                try:
                    d = json.loads(tag.string or "{}")
                except Exception:
                    continue
                if isinstance(d, dict) and d.get("@type") == "JobPosting":
                    j["company"] = (d.get("hiringOrganization") or {}).get("name", "") or j["company"]
                    j["description"] = BeautifulSoup(d.get("description", ""), "html.parser").get_text(" ", strip=True)[:4000]
                    j["date_posted"] = str(d.get("datePosted", ""))[:10]
            if not j["company"]:
                t = s.title.get_text(strip=True) if s.title else ""
                j["company"] = t
            time.sleep(1)
        except Exception:
            continue
    kept, dropped = [], []
    for j in jobs:
        (kept if _quality_ok(j["title"], j["date_posted"]) else dropped).append(j)
    print("mustakbil: pre-filter", len(jobs), "kept", len(kept),
          "dropped", [(j["title"], j["date_posted"]) for j in dropped], flush=True)
    return kept

if __name__ == "__main__":
    import json
    out = scrape()
    print(json.dumps(out, indent=1)[:4000])
    print("TOTAL", len(out))
    json.dump(out, open("mustakbil_jobs.json", "w"), indent=1)
