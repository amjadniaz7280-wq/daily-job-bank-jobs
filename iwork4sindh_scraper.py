"""iwork4sindh Karachi scraper. robots.txt (2026-12-12): Disallow /api/, /public/,
/*?keyword=, Crawl-delay 10. So: no API, no keyword URLs, slow rate.
Fail-open: returns [] on bot challenge / any error."""
import re, time, requests
from bs4 import BeautifulSoup

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
PAGES = ["https://iwork4sindh.com/jobs", "https://iwork4sindh.com/"]
RELEVANT = re.compile(r"inventory|warehouse|stock|store|supply chain|logistic|material|dispatch|distribution|scm|mis|procurement", re.I)

def scrape():
    jobs, seen = [], set()
    for page in PAGES:
        try:
            r = requests.get(page, headers=H, timeout=25)
        except Exception as e:
            print("ERR", page, e); continue
        if r.status_code != 200 or "One moment" in r.text[:2000]:
            print("BLOCKED/challenge", page, r.status_code, len(r.text)); continue
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            title = a.get_text(" ", strip=True)
            if "/job" in a["href"] and RELEVANT.search(title) and a["href"] not in seen:
                seen.add(a["href"])
                url = a["href"] if a["href"].startswith("http") else "https://iwork4sindh.com" + a["href"]
                jobs.append({"title": title, "company": "", "url": url, "location": "Karachi, Pakistan",
                             "description": "", "date_posted": ""})
        time.sleep(10)  # robots crawl-delay
    return jobs

if __name__ == "__main__":
    import json
    out = scrape()
    print(json.dumps(out, indent=1)[:3000]); print("TOTAL", len(out))
    json.dump(out, open("iwork4sindh_jobs.json", "w"), indent=1)
