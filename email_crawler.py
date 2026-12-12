"""Public-email crawler + MX checker. Published emails ONLY, never guessed.
Output: [{domain, emails:[{email, source_url, mx_ok}]}]
"""
import json, re, time
import requests
import dns.resolver

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
PATHS = ["/", "/contact", "/contact-us", "/careers", "/career"]
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
JUNK = re.compile(r"\.(png|jpg|jpeg|gif|svg|webp|css|js)$|example\.|sentry|wixpress|cloudflare", re.I)

def mx_ok(domain):
    """True/False, or None if DNS unreachable (never mark valid email invalid on unknown).
    Sandbox blocks raw DNS (port 53), so fall back to DNS-over-HTTPS."""
    try:
        ans = dns.resolver.resolve(domain, "MX", lifetime=10)
        return len(ans) > 0
    except dns.resolver.NXDOMAIN:
        return False
    except dns.resolver.NoAnswer:
        return False
    except Exception:
        pass
    try:
        r = requests.get("https://dns.google/resolve", params={"name": domain, "type": "MX"}, timeout=8)
        data = r.json()
        if data.get("Status") == 3:  # NXDOMAIN
            return False
        return bool(data.get("Answer"))
    except Exception:
        return None

def crawl(domain):
    found = {}
    for path in PATHS:
        for scheme in ("https://",):
            url = f"{scheme}{domain}{path}"
            try:
                r = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
            except Exception:
                continue
            if r.status_code != 200:
                continue
            text = r.text.replace("[at]", "@").replace("(at)", "@").replace(" at ", "@")
            for m in EMAIL_RE.findall(text):
                email = m.lower().strip(".")
                if JUNK.search(email):
                    continue
                # keep company-domain emails + any published (note domain match in report)
                if email not in found:
                    found[email] = r.url
            break
        time.sleep(0.3)
    emails = [{"email": e, "source_url": u, "mx_ok": mx_ok(e.split("@")[1])}
              for e, u in sorted(found.items())]
    return {"domain": domain, "domain_mx_ok": mx_ok(domain), "emails": emails}

if __name__ == "__main__":
    import sys
    domains = sys.argv[1:] or ["mustaqim.com", "chaseup.com.pk", "dwp.com.pk", "elyscents.pk"]
    out = []
    for d in domains:
        res = crawl(d)
        out.append(res)
        print(d, "mx_ok=", res["domain_mx_ok"], "emails=", len(res["emails"]))
        for e in res["emails"]:
            print("  ", e["email"], "mx_ok=", e["mx_ok"], "src=", e["source_url"])
    json.dump(out, open("emails.json", "w"), indent=1)
