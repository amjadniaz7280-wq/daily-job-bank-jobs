"""ATS public JSON monitor — portal-only leads, NEVER auto-email.
SmartRecruiters + Greenhouse public endpoints (no key). Workday included
fail-open (timed out from VM 2026-12-12; may work from Actions).
Filter: Pakistan/Karachi location + supply-chain family titles."""
import re, requests

H = {"User-Agent": "Mozilla/5.0 Chrome/124.0", "Accept": "application/json"}
RELEVANT = re.compile(r"inventory|warehouse|supply chain|logistic|distribution|procurement|material|dispatch|stock|store|scm|operations manager", re.I)
PK = re.compile(r"karachi|pakistan", re.I)

def _keep(title, loc):
    return bool(RELEVANT.search(title or "") and PK.search(loc or ""))

def smartrecruiters(company):
    out, offset = [], 0
    while offset < 500:
        r = requests.get(f"https://api.smartrecruiters.com/v1/companies/{company}/postings",
                         params={"limit": 100, "offset": offset, "country": "pk"}, headers=H, timeout=25)
        if r.status_code != 200:
            break
        d = r.json(); content = d.get("content") or []
        for j in content:
            loc = (j.get("location") or {}).get("fullLocation", "")
            if _keep(j.get("name"), loc) or (j.get("location") or {}).get("country") == "pk" and RELEVANT.search(j.get("name") or ""):
                out.append({"title": j.get("name", ""), "company": company,
                            "url": f"https://jobs.smartrecruiters.com/{company}/{j.get('id','')}",
                            "location": loc, "description": "PORTAL-ONLY (ATS)", "date_posted": str(j.get("releasedDate", ""))[:10]})
        if len(content) < 100:
            break
        offset += 100
    return out

def greenhouse(board):
    r = requests.get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs", headers=H, timeout=25)
    if r.status_code != 200:
        return []
    out = []
    for j in r.json().get("jobs") or []:
        loc = (j.get("location") or {}).get("name", "")
        if _keep(j.get("title"), loc):
            out.append({"title": j.get("title", ""), "company": board, "url": j.get("absolute_url", ""),
                        "location": loc, "description": "PORTAL-ONLY (ATS)", "date_posted": str(j.get("updated_at", ""))[:10]})
    return out

def workday(host, tenant, site):
    r = requests.post(f"https://{host}/wday/cxs/{tenant}/{site}/jobs", headers={**H, "Content-Type": "application/json"},
                      json={"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "Karachi supply chain"}, timeout=25)
    if r.status_code != 200:
        return []
    out = []
    for j in r.json().get("jobPostings") or []:
        if _keep(j.get("title"), j.get("locationsText", "")):
            out.append({"title": j.get("title", ""), "company": tenant,
                        "url": f"https://{host}/{site}{j.get('externalPath','')}",
                        "location": j.get("locationsText", ""), "description": "PORTAL-ONLY (ATS)", "date_posted": ""})
    return out

SOURCES = [("SR DeliveryHero", lambda: smartrecruiters("DeliveryHero")),
           ("SR METROMAKRO", lambda: smartrecruiters("METROMAKRO")),
           ("SR AveryDennison", lambda: smartrecruiters("AveryDennison")),
           ("GH careem", lambda: greenhouse("careem")),
           ("GH florafoodgroup", lambda: greenhouse("florafoodgroup")),
           ("WD Unilever", lambda: workday("unilever.wd3.myworkdayjobs.com", "unilever", "Unilever_Experienced_Professionals")),
           ("WD Maersk", lambda: workday("maersk.wd3.myworkdayjobs.com", "maersk", "Maersk_Careers"))]

def scrape():
    all_jobs = []
    for name, fn in SOURCES:
        try:
            got = fn(); print(name, "OK matches", len(got)); all_jobs += got
        except Exception as e:
            print(name, "FAIL-OPEN", type(e).__name__, str(e)[:100])
    return all_jobs

if __name__ == "__main__":
    import json
    out = scrape()
    print(json.dumps(out, indent=1)[:4000]); print("TOTAL", len(out))
    json.dump(out, open("ats_jobs.json", "w"), indent=1)
