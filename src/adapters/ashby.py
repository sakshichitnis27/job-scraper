from __future__ import annotations

import json
from typing import Any, ClassVar

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.source_registry import ASHBY_SOURCES, WATCHLIST_ASHBY_SOURCES
from src.utils.json_extract import extract_balanced
from src.utils.text import clean_text, html_to_text, join_values


def parse_ashby_jobs(html: str, board_slug: str) -> list[dict[str, str]]:
    data = _extract_app_data(html)
    postings = ((data.get("jobBoard") or {}).get("jobPostings") or []) if isinstance(data, dict) else []
    jobs: list[dict[str, str]] = []
    for posting in postings:
        if not isinstance(posting, dict) or not posting.get("isListed", True):
            continue
        title = clean_text(posting.get("title"))
        if not title or "talent community" in title.lower():
            continue
        source_url = f"https://jobs.ashbyhq.com/{board_slug}/{posting.get('id')}"
        location = _ashby_location(posting)
        workplace = clean_text(posting.get("workplaceType"))
        description = join_values(
            [
                title,
                posting.get("departmentName") or posting.get("teamName"),
                location,
                workplace,
                posting.get("compensationTierSummary"),
            ]
        )
        jobs.append(
            {
                "job_id": clean_text(posting.get("jobId") or posting.get("id")),
                "title": title,
                "team": clean_text(posting.get("departmentName") or posting.get("teamName")),
                "location": location,
                "remote_type": workplace.lower(),
                "employment_type": clean_text(posting.get("employmentType")),
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": clean_text(posting.get("publishedDate") or posting.get("updatedAt")),
            }
        )
    return jobs


class AshbyAdapter(BaseAdapter):
    ashby_slug: ClassVar[str]
    start_url: ClassVar[str]

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        html = self.context.client.get_text(self.start_url)
        self.save_raw("jobs", html, "html")
        return [
            self.make_job(fields, **fields)
            for fields in parse_ashby_jobs(html, self.ashby_slug)[: self.cap(max_jobs)]
        ]


def make_ashby_adapter(company: str, ashby_slug: str, start_url: str) -> type[AshbyAdapter]:
    return type(
        _adapter_class_name(company),
        (AshbyAdapter,),
        {
            "company": company,
            "ashby_slug": ashby_slug,
            "start_url": start_url,
        },
    )


def _adapter_class_name(company: str) -> str:
    return "".join(part.capitalize() for part in company.replace("-", "_").split("_")) + "Adapter"


ASHBY_ADAPTERS: dict[str, type[AshbyAdapter]] = {
    company: make_ashby_adapter(company, ashby_slug, start_url)
    for company, (ashby_slug, start_url) in (ASHBY_SOURCES | WATCHLIST_ASHBY_SOURCES).items()
}


def _extract_app_data(html: str) -> dict[str, Any]:
    marker = "window.__appData"
    marker_index = html.find(marker)
    if marker_index == -1:
        return {}
    start = html.find("{", marker_index)
    if start == -1:
        return {}
    try:
        return json.loads(extract_balanced(html, start))
    except (ValueError, json.JSONDecodeError):
        return {}


def _ashby_location(posting: dict[str, Any]) -> str:
    parts = [posting.get("locationName")]
    for secondary in posting.get("secondaryLocations") or []:
        if isinstance(secondary, dict):
            parts.append(secondary.get("locationName"))
    return join_values(parts)
