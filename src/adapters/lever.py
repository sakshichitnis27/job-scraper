from __future__ import annotations

from typing import Any, ClassVar

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.source_registry import LEVER_SOURCES
from src.utils.text import clean_text, html_to_text, join_values


def parse_lever_posting(record: dict[str, Any]) -> dict[str, str]:
    categories = record.get("categories") or {}
    location = clean_text(categories.get("location"))
    content_parts = [record.get("descriptionPlain"), record.get("description")]
    for list_item in record.get("lists") or []:
        content_parts.append(list_item.get("text"))
        for item in list_item.get("content") or []:
            if isinstance(item, dict):
                content_parts.append(item.get("text"))
            else:
                content_parts.append(item)
    return {
        "job_id": clean_text(record.get("id")),
        "title": clean_text(record.get("text")),
        "team": clean_text(categories.get("team") or categories.get("department")),
        "location": location,
        "remote_type": "remote" if "remote" in f"{location} {record.get('workplaceType', '')}".lower() else "",
        "employment_type": clean_text(categories.get("commitment")),
        "description_text": html_to_text(join_values(content_parts)),
        "source_url": clean_text(record.get("hostedUrl")),
        "apply_url": clean_text(record.get("applyUrl") or record.get("hostedUrl")),
        "posted_at": clean_text(record.get("createdAt")),
    }


class LeverAdapter(BaseAdapter):
    lever_company: ClassVar[str]
    start_url: ClassVar[str]
    location_scope: ClassVar[tuple[str, ...]] = ()

    @property
    def postings_url(self) -> str:
        return f"https://api.lever.co/v0/postings/{self.lever_company}"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        payload = self.context.client.get_json(self.postings_url, params={"mode": "json"})
        self.save_raw("postings", payload)
        records = payload if isinstance(payload, list) else []
        jobs: list[JobRecord] = []
        limit = self.cap(max_jobs)
        for record in records:
            if len(jobs) >= limit:
                break
            fields = parse_lever_posting(record)
            if not _matches_location_scope(fields, self.location_scope):
                continue
            if fields.get("title"):
                jobs.append(self.make_job(record, **fields))
        return jobs


def _adapter_class_name(company: str) -> str:
    return "".join(part.capitalize() for part in company.replace("-", "_").split("_")) + "Adapter"


def make_lever_adapter(
    company: str,
    lever_company: str,
    start_url: str,
    location_scope: tuple[str, ...],
) -> type[LeverAdapter]:
    return type(
        _adapter_class_name(company),
        (LeverAdapter,),
        {
            "company": company,
            "lever_company": lever_company,
            "start_url": start_url,
            "location_scope": location_scope,
        },
    )


LEVER_ADAPTERS: dict[str, type[LeverAdapter]] = {
    company: make_lever_adapter(company, lever_company, start_url, location_scope)
    for company, (lever_company, start_url, location_scope) in LEVER_SOURCES.items()
}

# Backward-compatible alias for older imports/tests.
SpotifyAdapter = LEVER_ADAPTERS["spotify"]


def _matches_location_scope(fields: dict[str, str], terms: tuple[str, ...]) -> bool:
    if not terms:
        return True
    haystack = f"{fields.get('location', '')} {fields.get('country', '')}".lower()
    return any(term.lower() in haystack for term in terms)
