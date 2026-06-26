from __future__ import annotations

from typing import Any

from bs4 import BeautifulSoup

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.json_extract import extract_json_object_near_marker, json_parse_payloads
from src.utils.text import absolute_url, clean_text, join_values


def _search_results_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        if isinstance(payload.get("searchResults"), list):
            return payload["searchResults"]
        for value in payload.values():
            nested = _search_results_from_payload(value)
            if nested:
                return nested
    if isinstance(payload, list):
        for value in payload:
            nested = _search_results_from_payload(value)
            if nested:
                return nested
    return []


def parse_apple_jobs(html: str, base_url: str = "https://jobs.apple.com") -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    payloads = json_parse_payloads(html, ["searchResults", "totalRecords"])
    if not payloads:
        object_payload = extract_json_object_near_marker(html, '"searchResults"')
        if object_payload:
            payloads = [object_payload]
    for payload in payloads:
        for item in _search_results_from_payload(payload):
            locations = item.get("locations") or []
            title_slug = item.get("transformedPostingTitle") or ""
            job_id = item.get("reqId") or item.get("id") or item.get("positionId")
            detail_path = f"/en-us/details/{job_id}/{title_slug}" if job_id and title_slug else ""
            team = item.get("team") or {}
            jobs.append(
                {
                    "job_id": clean_text(job_id),
                    "title": clean_text(item.get("postingTitle")),
                    "team": clean_text(team.get("teamName") if isinstance(team, dict) else team),
                    "location": join_values(locations),
                    "country": join_values([loc.get("countryName") for loc in locations if isinstance(loc, dict)]),
                    "remote_type": "remote" if item.get("homeOffice") else "",
                    "employment_type": "",
                    "description_text": clean_text(item.get("jobSummary")),
                    "source_url": absolute_url(base_url, detail_path),
                    "apply_url": absolute_url(base_url, detail_path),
                    "posted_at": clean_text(item.get("postDateInGMT") or item.get("postingDate")),
                }
            )
    if jobs:
        return jobs

    soup = BeautifulSoup(html, "html.parser")
    for item in soup.select("#search-job-list li.rc-accordion-item"):
        link = item.select_one("h3 a[href*='/en-us/details/']")
        if not link:
            continue
        href = link.get("href", "")
        job_id = href.split("/details/")[-1].split("/")[0] if "/details/" in href else ""
        summary = item.select_one("[id*='job-summary']") or item.select_one(".job-list-item p")
        location = item.select_one(".table--advanced-search__location-sub") or item.select_one(
            "[id^='search-store-name']"
        )
        team = item.select_one(".team-name")
        posted = item.select_one(".job-posted-date")
        jobs.append(
            {
                "job_id": clean_text(job_id),
                "title": clean_text(link.get_text(" ")),
                "team": clean_text(team.get_text(" ") if team else ""),
                "location": clean_text(location.get_text(" ") if location else ""),
                "country": "",
                "remote_type": "",
                "employment_type": "",
                "description_text": clean_text(summary.get_text(" ") if summary else ""),
                "source_url": absolute_url(base_url, href),
                "apply_url": absolute_url(base_url, href),
                "posted_at": clean_text(posted.get_text(" ") if posted else ""),
            }
        )
    return jobs


class AppleAdapter(BaseAdapter):
    company = "apple"
    start_url = "https://jobs.apple.com/en-us/search?location=united-states-USA"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        jobs: list[JobRecord] = []
        limit = self.cap(max_jobs)
        for page in range(1, self.page_cap(max_pages) + 1):
            url = f"{self.start_url}&page={page}"
            html = self.context.client.get_text(url)
            self.save_raw(f"search_page_{page}", html, "html")
            parsed = parse_apple_jobs(html)
            for fields in parsed:
                if len(jobs) >= limit:
                    return jobs
                if fields.get("title"):
                    jobs.append(self.make_job(fields, **fields))
            if not parsed:
                break
        return jobs
