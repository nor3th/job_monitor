#!/usr/bin/env python3
"""
Job Monitor
Scrapes job portals once a day, stores known jobs, and sends Gotify alerts for new ones.
"""

import json
import logging
import os
import sys
from pathlib import Path

import requests
import urllib3
from dotenv import load_dotenv

# Import your scraper functions from parsers.py, e.g.:
# from parsers import scrape_example

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

load_dotenv()

GOTIFY_URL = os.environ["GOTIFY_URL"]
GOTIFY_TOKEN = os.environ["GOTIFY_TOKEN"]
GOTIFY_PRIORITY = int(os.getenv("GOTIFY_PRIORITY", "5"))

KNOWN_JOBS_FILE = Path(__file__).parent / "known_jobs.json"

SECURITY_KEYWORDS = [
    "cyber",
    "cybersecurity",
    "cyber security",
    "cyber intelligence",
    "it security",
    "information security",
    "infosec",
    "network security",
    "soc ",          # trailing space avoids "social"
    "siem",
    "penetration",
    "incident response",
    "vulnerability",
    "ciso",
    "cert",
    "csirt",
    "threat intelligence",
    "threat hunting",
    "threat detection",
    "threat researcher",
    "malware",
    "security engineer",
    "security analyst",
    "security architect",
    "security operations",
    "detection engineer",
    "red team",
    "devsecops",
    "appsec",
    "forensic",
    "reverse engin",
    "security research",
]

# Source slugs whose portal already filters for security roles (skip keyword check)
PRE_FILTERED_SOURCES: set[str] = set()

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------


def is_security_related(job: dict) -> bool:
    if job.get("source") in PRE_FILTERED_SOURCES:
        return True
    haystack = " ".join(
        [
            job.get("title", ""),
            job.get("domain", ""),
            job.get("category", ""),
            job.get("institution", ""),
        ]
    ).lower()
    return any(kw in haystack for kw in SECURITY_KEYWORDS)


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------


def load_known_jobs() -> dict[str, dict]:
    if KNOWN_JOBS_FILE.exists():
        with KNOWN_JOBS_FILE.open() as f:
            return json.load(f)
    return {}


def save_known_jobs(jobs: dict[str, dict]) -> None:
    with KNOWN_JOBS_FILE.open("w") as f:
        json.dump(jobs, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------


def send_gotify(title: str, message: str, priority: int = GOTIFY_PRIORITY) -> None:
    url = f"{GOTIFY_URL.rstrip('/')}/message"
    try:
        resp = requests.post(
            url,
            json={"title": title, "message": message, "priority": priority},
            headers={"X-Gotify-Key": GOTIFY_TOKEN},
            timeout=10,
            verify=False,
        )
        resp.raise_for_status()
        log.info("Gotify notification sent: %s", title)
    except requests.RequestException as e:
        log.error("Failed to send Gotify notification: %s", e)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    log.info("Starting job monitor")

    # Register your scrapers here as ("Display Name", scrape_function) tuples.
    scrapers: list[tuple[str, object]] = [
        # ("Example Corp", scrape_example),
    ]

    all_jobs: list[dict] = []
    for name, fn in scrapers:
        try:
            all_jobs += fn()
        except Exception as e:
            log.error("Failed to scrape %s: %s", name, e)

    log.info("Total jobs scraped: %d", len(all_jobs))

    security_jobs = [j for j in all_jobs if is_security_related(j)]
    log.info("Security-related jobs found: %d", len(security_jobs))

    known = load_known_jobs()
    new_jobs = [j for j in security_jobs if j["url"] not in known]

    if not new_jobs:
        log.info("No new security jobs found.")
    else:
        log.info("New security jobs: %d", len(new_jobs))
        for job in new_jobs:
            title = job["title"]
            url = job["url"]
            deadline = job.get("deadline", "")
            institution = job.get("institution") or job.get("category", "")
            location = job.get("location", "")

            lines = []
            if institution:
                lines.append(f"Institution/DG: {institution}")
            if location:
                lines.append(f"Location: {location}")
            if deadline:
                lines.append(f"Deadline: {deadline}")
            lines.append(f"URL: {url}")

            log.info("New cyber job: %s @ %s", title, institution)
            send_gotify(
                title=f"{institution} - {title}",
                message="\n".join(lines),
            )

    updated = {**known, **{j["url"]: j for j in security_jobs}}
    save_known_jobs(updated)
    log.info("Known jobs file updated (%d entries)", len(updated))


if __name__ == "__main__":
    main()
