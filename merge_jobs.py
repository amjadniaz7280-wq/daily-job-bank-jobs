"""Fail-open merge: JobSpy karachi_jobs.json + Mustakbil + ATS + Rozee API
+ Jooble API (+iwork4sindh if unblocked). API sources skip silently when
their env keys (ROZEE_API_KEY / JOOBLE_API_KEY) are missing.
Dedupe by normalized URL (tracking stripped) / LinkedIn job ID. Never empties file."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def norm_key(url):
    s = str(url or "").strip().lower()
    m = re.search(r"linkedin\.com/jobs/view/(?:[^/?#]*-)?(\d{6,})", s)
    if m:
        return "linkedin:" + m.group(1)
    base, _, qs = s.partition("?")
    drop = re.compile(r"^(position|refid|trackingid|trk|pagenum|ref|source|src|fbclid|gclid)$|^utm_")
    keep = sorted(p for p in qs.split("&") if p and not drop.match(p.split("=")[0]))
    return base.rstrip("/") + ("?" + "&".join(keep) if keep else "")

def load(path):
    try:
        d = json.load(open(path))
        return d if isinstance(d, list) else []
    except Exception:
        return []

def main():
    existing = load("karachi_jobs.json")
    seen = {norm_key(j.get("url")) for j in existing}
    added = 0
    for name, mod in [("mustakbil", "mustakbil_scraper"), ("ats", "ats_monitor"), ("rozee", "rozee_api"), ("jooble", "jooble_api"), ("iwork4sindh", "iwork4sindh_scraper")]:
        try:
            jobs = __import__(mod).scrape()
        except Exception as e:
            print(name, "FAIL-OPEN", e); continue
        for j in jobs:
            k = norm_key(j.get("url"))
            if k and k not in seen:
                seen.add(k); existing.append(j); added += 1
        print(name, "fetched", len(jobs))
    if existing:
        json.dump(existing, open("karachi_jobs.json", "w"), indent=1)
    print("merged total", len(existing), "added", added)

if __name__ == "__main__":
    main()
