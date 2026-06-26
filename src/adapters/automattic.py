from __future__ import annotations

from typing import Any

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.json_extract import extract_json_array_after_assignment
from src.utils.text import clean_text, html_to_text, join_values


def parse_automattic_jobs(html: str) -> list[dict[str, Any]]:
    records = extract_json_array_after_assignment(html, "ghJobsData")
    jobs: list[dict[str, Any]] = []
    for record in records:
        if record.get("type") and record.get("type") != "job":
            continue
        metadata = record.get("metadata") or {}
        jobs.append(
            {
                "job_id": clean_text(record.get("id")),
                "title": clean_text(record.get("title")),
                "team": join_values(metadata.get("Team") or metadata.get("Category")),
                "location": "Distributed / remote",
                "country": "Remote",
                "remote_type": "distributed remote",
                "employment_type": clean_text(record.get("type")),
                "description_text": html_to_text(record.get("content")),
                "source_url": clean_text(record.get("href")),
                "apply_url": clean_text(record.get("href")),
                "posted_at": "",
            }
        )
    return jobs


class AutomatticAdapter(BaseAdapter):
    company = "automattic"
    start_url = "https://automattic.com/jobs/"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        html = self.context.client.get_text(self.start_url)
        self.save_raw("jobs_page", html, "html")
        jobs = []
        for fields in parse_automattic_jobs(html)[: self.cap(max_jobs)]:
            if fields.get("title"):
                jobs.append(self.make_job(fields, **fields))
        return jobs
