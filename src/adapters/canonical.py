from __future__ import annotations

from typing import Any

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.json_extract import extract_json_array_after_assignment
from src.utils.text import absolute_url, clean_text, html_to_text, join_values


def parse_canonical_jobs(html: str) -> list[dict[str, Any]]:
    records = extract_json_array_after_assignment(html, "vacancies")
    jobs: list[dict[str, Any]] = []
    for record in records:
        source_url = absolute_url("https://canonical.com", f"/careers/{record.get('id', '')}")
        apply_url = record.get("url") or source_url
        remote_text = " ".join(
            clean_text(record.get(key)) for key in ("location", "office", "description") if record.get(key)
        )
        jobs.append(
            {
                "job_id": clean_text(record.get("id")),
                "title": clean_text(record.get("title")),
                "team": join_values(record.get("departments") or record.get("discipline_track")),
                "location": clean_text(record.get("location") or record.get("office")),
                "remote_type": "remote" if "home based" in remote_text.lower() or "remote" in remote_text.lower() else "",
                "employment_type": clean_text(record.get("employment")),
                "description_text": html_to_text(record.get("description") or join_values(record.get("skills"))),
                "source_url": source_url,
                "apply_url": clean_text(apply_url),
                "posted_at": clean_text(record.get("date")),
            }
        )
    return jobs


class CanonicalAdapter(BaseAdapter):
    company = "canonical"
    start_url = "https://canonical.com/careers"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        html = self.context.client.get_text(self.start_url)
        self.save_raw("careers_page", html, "html")
        jobs = []
        for fields in parse_canonical_jobs(html)[: self.cap(max_jobs)]:
            if fields.get("title"):
                jobs.append(self.make_job(fields, **fields))
        return jobs
