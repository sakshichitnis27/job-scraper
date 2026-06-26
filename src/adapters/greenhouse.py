from __future__ import annotations

from typing import Any, ClassVar

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.source_registry import GREENHOUSE_BOARDS, GREENHOUSE_LOCATION_SCOPES, WATCHLIST_GREENHOUSE_BOARDS
from src.utils.text import clean_text, html_to_text, join_values


def parse_greenhouse_job(record: dict[str, Any]) -> dict[str, str]:
    departments = record.get("departments") or []
    offices = record.get("offices") or []
    location = record.get("location") or {}
    location_text = clean_text(location.get("name")) if isinstance(location, dict) else clean_text(location)
    if not location_text:
        location_text = join_values(offices)
    return {
        "job_id": clean_text(record.get("id") or record.get("requisition_id")),
        "title": clean_text(record.get("title")),
        "team": join_values(departments),
        "location": location_text,
        "remote_type": "remote" if "remote" in f"{location_text} {record.get('content', '')}".lower() else "",
        "employment_type": clean_text(record.get("employment_type")),
        "description_text": html_to_text(record.get("content")),
        "source_url": clean_text(record.get("absolute_url")),
        "apply_url": clean_text(record.get("absolute_url")),
        "posted_at": clean_text(record.get("first_published") or record.get("updated_at")),
    }


class GreenhouseAdapter(BaseAdapter):
    board_token: ClassVar[str]
    start_url: ClassVar[str]
    location_scope: ClassVar[tuple[str, ...]] = ()

    @property
    def api_url(self) -> str:
        return f"https://boards-api.greenhouse.io/v1/boards/{self.board_token}/jobs"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        payload = self.context.client.get_json(self.api_url, params={"content": "true"})
        self.save_raw("jobs", payload)
        records = payload.get("jobs", []) if isinstance(payload, dict) else []
        jobs = []
        limit = self.cap(max_jobs)
        for record in records:
            if len(jobs) >= limit:
                break
            fields = parse_greenhouse_job(record)
            if not _matches_location_scope(fields, self.location_scope):
                continue
            if fields.get("title"):
                jobs.append(self.make_job(record, **fields))
        return jobs


def _adapter_class_name(company: str) -> str:
    return "".join(part.capitalize() for part in company.replace("-", "_").split("_")) + "Adapter"


def make_greenhouse_adapter(company: str, board_token: str) -> type[GreenhouseAdapter]:
    return type(
        _adapter_class_name(company),
        (GreenhouseAdapter,),
        {
            "company": company,
            "board_token": board_token,
            "start_url": f"https://job-boards.greenhouse.io/{board_token}",
            "location_scope": GREENHOUSE_LOCATION_SCOPES.get(company, ()),
        },
    )


GREENHOUSE_ADAPTERS: dict[str, type[GreenhouseAdapter]] = {
    company: make_greenhouse_adapter(company, board_token)
    for company, board_token in (GREENHOUSE_BOARDS | WATCHLIST_GREENHOUSE_BOARDS).items()
}

# Backward-compatible aliases for older imports/tests.
AdyenAdapter = GREENHOUSE_ADAPTERS["adyen"]
WoltAdapter = GREENHOUSE_ADAPTERS["wolt"]
TwilioAdapter = GREENHOUSE_ADAPTERS["twilio"]
SumUpAdapter = GREENHOUSE_ADAPTERS["sumup"]
ContentfulAdapter = GREENHOUSE_ADAPTERS["contentful"]
CelonisAdapter = GREENHOUSE_ADAPTERS["celonis"]
GetYourGuideAdapter = GREENHOUSE_ADAPTERS["getyourguide"]
MonzoAdapter = GREENHOUSE_ADAPTERS["monzo"]
TrueLayerAdapter = GREENHOUSE_ADAPTERS["truelayer"]
DoorDashAdapter = GREENHOUSE_ADAPTERS["doordash"]
N26Adapter = GREENHOUSE_ADAPTERS["n26"]
PinterestAdapter = GREENHOUSE_ADAPTERS["pinterest"]
RobloxAdapter = GREENHOUSE_ADAPTERS["roblox"]
TradeRepublicAdapter = GREENHOUSE_ADAPTERS["traderepublic"]


def _matches_location_scope(fields: dict[str, str], terms: tuple[str, ...]) -> bool:
    if not terms:
        return True
    haystack = f"{fields.get('location', '')} {fields.get('country', '')}".lower()
    return any(term.lower() in haystack for term in terms)
