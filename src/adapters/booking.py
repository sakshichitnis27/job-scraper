from __future__ import annotations

from typing import Any

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import clean_text, html_to_text, join_values


def parse_booking_jobs(payload: Any) -> list[dict[str, str]]:
    records = payload.get("jobs", []) if isinstance(payload, dict) else []
    jobs: list[dict[str, str]] = []
    for record in records:
        data = record.get("data") if isinstance(record, dict) else None
        if not isinstance(data, dict):
            continue
        title = clean_text(data.get("title"))
        if not title:
            continue
        categories = _booking_categories(data)
        source_url = clean_text(
            ((data.get("meta_data") or {}).get("canonical_url"))
            or f"https://jobs.booking.com/booking/jobs/{data.get('slug')}?lang=en-us"
        )
        location = clean_text(data.get("full_location")) or join_values([data.get("city"), data.get("country")])
        description = join_values(
            [
                data.get("description"),
                data.get("brand"),
                data.get("department"),
                categories,
                data.get("employment_type"),
            ]
        )
        jobs.append(
            {
                "job_id": clean_text(data.get("req_id") or data.get("slug") or data.get("jobId")),
                "title": title,
                "team": categories or clean_text(data.get("department") or data.get("brand")),
                "location": location,
                "remote_type": clean_text(data.get("workplace_type")),
                "employment_type": clean_text(data.get("employment_type")),
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": clean_text(data.get("apply_url") or source_url),
                "posted_at": clean_text(data.get("posted_date") or data.get("create_date")),
            }
        )
    return jobs


class BookingAdapter(BaseAdapter):
    company = "booking"
    start_url = "https://jobs.booking.com/booking/jobs/categories/Engineering"
    api_url = "https://jobs.booking.com/api/jobs"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        payload = self.context.client.get_json(
            self.api_url,
            params={
                "categories": "Engineering",
                "limit": self.cap(max_jobs),
                "page": 1,
                "tags1": "Booking.com Company Hierarchy|Transport Company Hierarchy",
            },
        )
        self.save_raw("jobs", payload)
        return [
            self.make_job(fields, **fields)
            for fields in parse_booking_jobs(payload)[: self.cap(max_jobs)]
        ]


def _booking_categories(data: dict[str, Any]) -> str:
    names = []
    for category in data.get("categories") or []:
        if isinstance(category, dict):
            names.append(category.get("name"))
        else:
            names.append(category)
    return join_values(names)
