# Job Monitoring

Daily monitor for IT-security and cyber security job openings at specific organizations. New positions are delivered via Gotify notifications.

## How it works

`monitor.py` calls scraper functions from `parsers.py` once a day, filters results for security-related roles, compares them against `known_jobs.json`, and sends a Gotify push notification for every new match. Already-seen jobs are persisted so you are only notified once.

## Setup

```bash
bash init.sh
```

This creates a `.venv`, installs dependencies, and copies `.env.example` → `.env`. Edit `.env` and fill in your Gotify server URL and application token.

## Usage

```bash
.venv/bin/python monitor.py
```

Run once daily, e.g. via cron:

```
0 8 * * * cd /path/to/job-monitoring && .venv/bin/python monitor.py
```

## Adding a portal

Use the `/add-portal` Claude Code skill:

```
/add-portal https://jobs.example.com/security "Example Corp"
```

The skill analyses the portal, writes a `scrape_example()` function in `parsers.py`, registers it in `monitor.py`, writes and runs tests, then fires Gotify notifications for any newly found security jobs.

Alternatively, add a scraper manually:

1. Write `scrape_<slug>() -> list[dict]` in `parsers.py` (see the comment template at the bottom of the file).
2. Import and register it in `monitor.py`'s `scrapers` list.
3. If the portal is already scoped to security roles, add the source slug to `PRE_FILTERED_SOURCES`.

## Monitored Portals

Add your portals here.

| Organisation | URL | Status |
|---|---|---|
| _(example)_ | https://jobs.example.com/security | active |
