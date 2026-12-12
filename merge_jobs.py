"""Fail-open merge: JobSpy karachi_jobs.json + Mustakbil + ATS + Rozee API
+ Jooble API (+iwork4sindh if unblocked). API sources skip silently when
their env keys (ROZEE_API_KEY / JOOBLE_API_KEY) are missing.
Dedupe by normalized URL (tracking stripped) / LinkedIn job ID. Never empties file."""
import json, os, re, signal, sys, time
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

class _SourceTimeout(Exception):
    pass

def _alarm(signum, frame):
    raise _SourceTimeout()

def run_source(name, mod, timeout_s=120):
    """Per-source hard timeout (hang fix 2026-12-12). Fail-open."""
    print(name, "start", flush=True)
    t0 = time.time()
    old = signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, timeout_s)
    try:
        jobs = __import__(mod).scrape()
        print(name, "done", len(jobs), "in", round(time.time()-t0,1), "s", flush=True)
        return jobs
    except _SourceTimeout:
        print(name, "TIMEOUT after", timeout_s, "s FAIL-OPEN", flush=True)
        return []
    except Exception as e:
        print(name, "FAIL-OPEN", type(e).__name__, str(e)[:120], flush=True)
        return []
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)

def main():
    existing = load("karachi_jobs.json")
    seen = {norm_key(j.get("url")) for j in existing}
    added = 0
    for name, mod in [("mustakbil", "mustakbil_scraper"), ("ats", "ats_monitor"), ("rozee", "rozee_api"), ("jooble", "jooble_api"), ("iwork4sindh", "iwork4sindh_scraper")]:
        jobs = run_source(name, mod)
        for j in jobs:
            k = norm_key(j.get("url"))
            if k and k not in seen:
                seen.add(k); existing.append(j); added += 1
        print(name, "fetched", len(jobs), flush=True)
    if existing:
        json.dump(existing, open("karachi_jobs.json", "w"), indent=1)
    print("merged total", len(existing), "added", added, flush=True)

if __name__ == "__main__":
    main()
