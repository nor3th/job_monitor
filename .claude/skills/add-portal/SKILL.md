---
name: add-portal
description: Add a new job portal scraper to parsers.py, write tests, and notify via Gotify for any newly found security jobs
allowed-tools: Bash Read Write Edit WebFetch
---

You are extending the job monitoring system with a new portal scraper. Scrapers live in `parsers.py`; orchestration lives in `monitor.py`. Work autonomously: analyse the portal, write the scraper function in `parsers.py`, write tests, run them, fix failures, import and register the scraper in `monitor.py`'s `main()`, then fire Gotify notifications for any newly discovered security jobs.

## Input

`$ARGUMENTS` contains a URL and an optional description. The URL is the first URL-shaped token; everything else is the description.

Example: `https://jobs.acme.com/security "Acme Corp threat intelligence team"`

---

## Step 0 — Detect existing platform

Check whether the URL matches a known ATS platform with a standard API pattern. If so, skip Steps 1–2 and implement directly using the known pattern.

| URL pattern | API pattern |
|---|---|
| `*.myworkdayjobs.com/*` | Workday JSON POST to `/wday/cxs/<org>/<board>/jobs` with offset pagination |
| `welcometothejungle.com/*/companies/*` | Algolia search API POST with company facet filter |
| `boards.greenhouse.io/*` or `api.greenhouse.io/v1/boards/*` | Greenhouse GET `/v1/boards/<board>/jobs` |
| `jobs.ashbyhq.com/*` | Ashby GET `https://api.ashbyhq.com/posting-api/job-board/<board>` |
| Phenom People (various career subdomains) | Paginated HTML with `/en/job/` links |

**Workday hint derivation** from `https://acme.wd5.myworkdayjobs.com/en-US/AcmeCareers`:
- `api_url` → `https://acme.wd5.myworkdayjobs.com/wday/cxs/acme/AcmeCareers/jobs`
- `job_base_url` → `https://acme.wd5.myworkdayjobs.com/en-US/AcmeCareers`

---

## Step 1 — Analyse the portal

Fetch the URL with `WebFetch`. Determine:

- **JSON API** — identify list endpoint, pagination strategy (page/offset/cursor), and field names for title, URL, location
- **XML sitemap** — extract `<loc>` job URLs, filter by path pattern
- **HTML** — identify CSS selectors for job cards, title link, location
- **Known ATS not listed above** — Lever (`api.lever.co/v0/postings/<org>`), SmartRecruiters, Personio, etc.

---

## Step 2 — Plan the scraper

Decide:
- **Function name**: `scrape_<slug>()` where `<slug>` is a short snake_case identifier
- **Pagination**: single page / page loop / offset loop / cursor
- **Location**: which field or selector provides it
- **Pre-filtered?**: add slug to `PRE_FILTERED_SOURCES` only if the portal is already scoped to security/threat-intel roles exclusively

---

## Step 3 — Write the scraper function

Read `parsers.py` first to understand the exact structure, then insert the new function in the **Scrapers** section (alphabetical order by company name).

Follow these conventions exactly:

```python
def scrape_<slug>() -> list[dict]:
    jobs: list[dict] = []
    try:
        # ... fetch and parse logic using requests.get/post and HEADERS ...
        # Each entry must have at minimum: title, url, institution, source
        # Add location if available
        log.info("Scraped %d jobs from <Name>", len(jobs))
    except Exception as exc:
        log.warning("scrape_<slug> failed: %s", exc)
    return jobs
```

Rules:
- Use module-level `HEADERS` for all requests
- Use `requests.get()` or `requests.post()` (already imported)
- Use `BeautifulSoup(resp.text, "html.parser")` for HTML (already imported)
- Build absolute URLs with `urljoin` when needed
- Wrap the entire body in `try/except Exception` — a broken scraper must never crash `main()`
- Log count with `log.info("Scraped %d jobs from <Name>", len(jobs))`

---

## Step 4 — Register in monitor.py

Two changes in `monitor.py`:

1. Add the import (keep alphabetical order):
```python
from parsers import scrape_<slug>
```

2. Add to the `scrapers` list in `main()` (keep alphabetical order by company name):
```python
("<Company Name>", scrape_<slug>),
```

If the portal is pre-scoped to security roles, also add the source slug string to `PRE_FILTERED_SOURCES` near the top of `monitor.py`.

Also add the portal to `README.md` — append a row to the Monitored Portals table with status `active`.

---

## Step 5 — Write tests

Create `tests/test_<slug>.py`. Use only `unittest` (stdlib) and `unittest.mock.patch` — no extra dependencies required.

```python
import unittest
from unittest.mock import patch, MagicMock

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from parsers import scrape_<slug>


class Test<ClassName>Scraper(unittest.TestCase):

    # ── Happy path ────────────────────────────────────────────────────────────

    @patch("parsers.requests.get")   # or parsers.requests.post if applicable
    def test_returns_expected_count(self, mock_get):
        """Realistic fixture response returns correct number of job dicts."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = { ... }  # mirror actual API shape
        mock_resp.text = "..."                 # for HTML scrapers
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        jobs = scrape_<slug>()
        self.assertEqual(len(jobs), <expected_count>)

    @patch("parsers.requests.get")
    def test_job_has_required_fields(self, mock_get):
        """Every returned job dict contains the required keys."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = { ... }
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        jobs = scrape_<slug>()
        self.assertGreater(len(jobs), 0)
        for job in jobs:
            for key in ("title", "url", "institution", "source"):
                self.assertIn(key, job, f"Missing required field '{key}'")

    # ── Edge cases ────────────────────────────────────────────────────────────

    @patch("parsers.requests.get")
    def test_empty_response_returns_empty_list(self, mock_get):
        """Empty listing returns [] without raising."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = { ... }  # empty list variant
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        jobs = scrape_<slug>()
        self.assertEqual(jobs, [])

    @patch("parsers.requests.get")
    def test_network_error_returns_empty_list(self, mock_get):
        """Network failure returns [] without raising."""
        import requests as req
        mock_get.side_effect = req.RequestException("timeout")

        jobs = scrape_<slug>()
        self.assertEqual(jobs, [])


if __name__ == "__main__":
    unittest.main()
```

Design the fixtures to mirror the actual portal response shape you observed in Step 1.

Run the tests:
```bash
.venv/bin/python -m pytest tests/test_<slug>.py -v
```
If pytest is not installed: `.venv/bin/python -m unittest tests/test_<slug>.py -v`

Fix all failures before continuing.

---

## Step 6 — Notify via Gotify for new jobs found

Run the new scraper against the live portal, apply keyword filtering, diff against `known_jobs.json`, and send a Gotify notification for every new security job:

```bash
.venv/bin/python -c "
import sys
sys.path.insert(0, '.')
from parsers import scrape_<slug>
from monitor import is_security_related, load_known_jobs, save_known_jobs, send_gotify

jobs = [j for j in scrape_<slug>() if is_security_related(j)]
known = load_known_jobs()
new = [j for j in jobs if j['url'] not in known]
print(f'Security jobs found: {len(jobs)}, new: {len(new)}')
for j in new:
    send_gotify(
        f\"{j.get('institution', '?')} - {j['title']}\",
        f\"Location: {j.get('location', 'N/A')}\nURL: {j['url']}\"
    )
    known[j['url']] = j
save_known_jobs(known)
print('Done. known_jobs.json updated.')
"
```

New jobs are persisted to `known_jobs.json` so the next full `monitor.py` run does not re-notify for them.

---

## Step 7 — Summary

Report back with:
- Portal type detected (JSON API / HTML / ATS name)
- Function name and source slug
- Whether added to `PRE_FILTERED_SOURCES`
- Test results (N tests, all passed)
- Count of new security jobs found and notified
