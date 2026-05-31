"""
Portal scrapers for the job monitoring system.
Each scrape_*() function returns list[dict] with at minimum:
  title, url, institution, source  (+ location, deadline, domain, grade where available)

Add your scraper functions below the shared helpers section.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import date
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitor/1.0)"}

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def get_soup(url: str) -> BeautifulSoup:
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "html.parser")


def detect_last_page(soup: BeautifulSoup) -> int:
    """Return the highest ?page=N value found in any anchor href (0-indexed)."""
    page_nums = []
    for a in soup.find_all("a", href=True):
        m = re.search(r"[?&]page=(\d+)", a["href"])
        if m:
            page_nums.append(int(m.group(1)))
    return max(page_nums, default=0)


def extract_ld_json_jobs(soup: BeautifulSoup, institution: str, source: str) -> list[dict]:
    """Extract JobPosting entries from application/ld+json script tags."""
    jobs = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if item.get("@type") != "JobPosting":
                continue
            loc = item.get("jobLocation", {})
            if isinstance(loc, list):
                loc = loc[0] if loc else {}
            address = loc.get("address", {})
            location = address.get("addressLocality", "") or address.get("addressRegion", "")
            jobs.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "location": location,
                "institution": institution,
                "source": source,
            })
    return jobs


# ---------------------------------------------------------------------------
# Scrapers — add your scrape_*() functions below
# ---------------------------------------------------------------------------
#
# Convention:
#   def scrape_<slug>() -> list[dict]:
#       jobs: list[dict] = []
#       try:
#           ...
#           log.info("Scraped %d jobs from <Name>", len(jobs))
#       except Exception as exc:
#           log.warning("scrape_<slug> failed: %s", exc)
#       return jobs
#
# Use get_soup() for HTML, requests.get/post + HEADERS for JSON APIs.
# Use extract_ld_json_jobs() when the page embeds ld+json JobPosting blocks.
# Use detect_last_page() for ?page=N style pagination.
