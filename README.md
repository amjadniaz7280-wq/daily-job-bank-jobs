# Daily Job Bank — Karachi Jobs (GitHub Actions + JobSpy)

Ye repo **Daily Job Bank v2** ke liye Karachi ki naukriyan dhoondta hai — bilkul **FREE**, koi API key nahi, koi card nahi, koi server nahi.

## Ye kya karta hai

- Har 6 ghante baad GitHub ke free server par scraper chalta hai.
- JobSpy (free, MIT) se Indeed, LinkedIn, Bayt aur Glassdoor se Karachi ki inventory / warehouse / supply-chain / MIS jobs nikalta hai.
- Result `karachi_jobs.json` mein save hota hai — har job mein sirf ye 6 cheezein: `title`, `company`, `url`, `location`, `description`, `date_posted`.
- n8n is JSON ko seedha repo se parhta hai — PC on rakhne ki zaroorat nahi.

## Repo kaise banayen (5 minute)

1. GitHub par naya repo banayen:
   - Naam: `daily-job-bank-jobs`
   - **Public** rakhen (private repo mein raw URL ke liye token chahiye hota hai)
   - "Add a README file" ko **tick na** karen (files hum khud upload karenge)
2. Is folder ki saari files repo mein upload karen (drag-and-drop se):
   - `jobspy_scraper.py`
   - `requirements.txt`
   - `.github/workflows/scrape.yml` (folder same rakhna hai)
   - `README.md`
3. GitHub repo mein **Actions** tab kholen — agar pehli dafa hai to "I understand my workflows, go ahead and enable them" dabayen.
4. Actions tab mein **"Scrape Karachi jobs"** workflow kholen → **Run workflow** dabayen (pehli dafa manual run).
5. Kuch minute baad repo mein `karachi_jobs.json` ban jayegi. Uske baad har 6 ghante khud update hoti rahegi.

## n8n mein URL

n8n HTTP Request node mein ye URL use karen:

```
https://raw.githubusercontent.com/amjadniaz7280/daily-job-bank-jobs/main/karachi_jobs.json
```

> Agar GitHub username `amjadniaz7280` se mukhtalif hai, to URL mein sirf wohi ek lafz badalna hai.

## Kharcha

- GitHub Actions: free (public repo)
- JobSpy: free, koi key nahi
- Kul kharcha: **0 PKR**
