from __future__ import annotations

from typing import Any, ClassVar

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.source_registry import SMARTRECRUITERS_SOURCES
from src.utils.text import clean_text, html_to_text, join_values


def parse_smartrecruiters_posting(record: dict[str, Any]) -> dict[str, str]:
    location = record.get("location") or {}
    function = record.get("function") or {}
    department = record.get("department") or {}
    employment = record.get("typeOfEmployment") or {}
    sections = (record.get("jobAd") or {}).get("sections") or {}
    description_parts = []
    for key in ("companyDescription", "jobDescription", "qualifications", "additionalInformation"):
        section = sections.get(key) or {}
        description_parts.append(html_to_text(section.get("text")))
    for custom in record.get("customField") or []:
        label = custom.get("fieldLabel")
        value = custom.get("valueLabel")
        if label and value:
            description_parts.append(f"{label}: {value}")
    location_text = _smartrecruiters_location(location)
    description = join_values(description_parts)
    return {
        "job_id": clean_text(record.get("id") or record.get("uuid") or record.get("refNumber")),
        "title": clean_text(record.get("name")),
        "team": clean_text(function.get("label") or department.get("label") or department.get("name")),
        "location": location_text,
        "remote_type": _remote_type(location, description),
        "employment_type": clean_text(employment.get("label")),
        "description_text": description,
        "source_url": clean_text(record.get("postingUrl") or record.get("ref")),
        "apply_url": clean_text(record.get("applyUrl") or record.get("postingUrl") or record.get("ref")),
        "posted_at": clean_text(record.get("releasedDate")),
    }


class SmartRecruitersAdapter(BaseAdapter):
    company_identifier: ClassVar[str]
    start_url: ClassVar[str]
    location_scope: ClassVar[tuple[str, ...]] = ()

    @property
    def postings_url(self) -> str:
        return f"https://api.smartrecruiters.com/v1/companies/{self.company_identifier}/postings"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        if self.context.settings.respect_robots:
            self.save_raw(
                "robots_policy",
                {
                    "status": "skipped",
                    "reason": "api.smartrecruiters.com robots.txt disallows generic user agents",
                    "endpoint": self.postings_url,
                    "start_url": self.start_url,
                    "how_to_run": "Set JOB_SCRAPER_RESPECT_ROBOTS=false only if you choose to opt out.",
                },
            )
            return []

        jobs: list[JobRecord] = []
        limit = self.cap(max_jobs)
        page_size = 100 if self.location_scope else min(limit, 100)
        for page in range(self.page_cap(max_pages)):
            payload = self.context.client.get_json(
                self.postings_url,
                params={
                    "limit": page_size,
                    "offset": page * page_size,
                    "destination": "PUBLIC",
                },
            )
            self.save_raw(f"postings_page_{page + 1}", payload)
            postings = payload.get("content", []) if isinstance(payload, dict) else []
            if not postings:
                break
            for posting in postings:
                if len(jobs) >= limit:
                    return jobs
                if self.location_scope and not _matches_location_text(
                    _smartrecruiters_location(posting.get("location")), self.location_scope
                ):
                    continue
                detail = self.context.client.get_json(f"{self.postings_url}/{posting['id']}")
                self.save_raw(f"detail_{posting['id']}", detail)
                fields = parse_smartrecruiters_posting(detail)
                if not _matches_location_scope(fields, self.location_scope):
                    continue
                if fields.get("title"):
                    jobs.append(self.make_job({"posting": posting, "detail": detail}, **fields))
        return jobs


def _smartrecruiters_location(location: Any) -> str:
    if not isinstance(location, dict):
        return clean_text(location)
    if location.get("fullLocation"):
        return clean_text(location.get("fullLocation"))
    parts = [location.get("city"), location.get("region"), location.get("country")]
    return clean_text(", ".join(str(part) for part in parts if part))


def _remote_type(location: Any, description: str) -> str:
    if isinstance(location, dict):
        if location.get("remote"):
            return "remote"
        if location.get("hybrid"):
            return "hybrid"
    text = f"{_smartrecruiters_location(location)} {description}".lower()
    if "remote" in text:
        return "remote"
    if "hybrid" in text:
        return "hybrid"
    return ""


def _adapter_class_name(company: str) -> str:
    return "".join(part.capitalize() for part in company.replace("-", "_").split("_")) + "Adapter"


def make_smartrecruiters_adapter(
    company: str,
    company_identifier: str,
    start_url: str,
    location_scope: tuple[str, ...],
) -> type[SmartRecruitersAdapter]:
    return type(
        _adapter_class_name(company),
        (SmartRecruitersAdapter,),
        {
            "company": company,
            "company_identifier": company_identifier,
            "start_url": start_url,
            "location_scope": location_scope,
        },
    )


SMARTRECRUITERS_ADAPTERS: dict[str, type[SmartRecruitersAdapter]] = {
    company: make_smartrecruiters_adapter(company, identifier, start_url, location_scope)
    for company, (identifier, start_url, location_scope) in SMARTRECRUITERS_SOURCES.items()
}

# Backward-compatible aliases for older imports/tests.
DeliveryHeroAdapter = SMARTRECRUITERS_ADAPTERS["deliveryhero"]
VisaAdapter = SMARTRECRUITERS_ADAPTERS["visa"]
WiseAdapter = SMARTRECRUITERS_ADAPTERS["wise"]


def _matches_location_scope(fields: dict[str, str], terms: tuple[str, ...]) -> bool:
    return _matches_location_text(f"{fields.get('location', '')} {fields.get('country', '')}", terms)


def _matches_location_text(text: str, terms: tuple[str, ...]) -> bool:
    if not terms:
        return True
    haystack = text.lower()
    return any(term.lower() in haystack for term in terms)
