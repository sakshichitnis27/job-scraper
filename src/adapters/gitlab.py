from __future__ import annotations

from typing import Any

from bs4 import BeautifulSoup

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import absolute_url, clean_text, html_to_text, join_values


def _looks_like_job(record: dict[str, Any]) -> bool:
    keys = {key.lower() for key in record}
    return bool({"title", "name"} & keys) and bool({"location", "locations", "url", "href", "path"} & keys)


def _walk_jobs(value: Any) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    if isinstance(value, dict):
        if _looks_like_job(value):
            jobs.append(value)
        for nested in value.values():
            jobs.extend(_walk_jobs(nested))
    elif isinstance(value, list):
        for nested in value:
            jobs.extend(_walk_jobs(nested))
    return jobs


def parse_gitlab_jobs(payload: Any) -> list[dict[str, str]]:
    parsed: list[dict[str, str]] = []
    seen: set[str] = set()
    for record in _walk_jobs(payload):
        title = clean_text(record.get("title") or record.get("name"))
        if not title:
            continue
        href = clean_text(record.get("url") or record.get("href") or record.get("path"))
        source_url = absolute_url("https://about.gitlab.com", href)
        key = f"{title}:{source_url}"
        if key in seen:
            continue
        seen.add(key)
        location = join_values(record.get("location") or record.get("locations") or record.get("region"))
        description = record.get("description") or record.get("content") or record.get("text") or ""
        parsed.append(
            {
                "job_id": clean_text(record.get("id") or record.get("slug") or source_url.rsplit("/", 1)[-1]),
                "title": title,
                "team": join_values(record.get("department") or record.get("team")),
                "location": location,
                "remote_type": "remote" if "remote" in f"{location} {description}".lower() else "",
                "employment_type": clean_text(record.get("employment_type") or record.get("type")),
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": clean_text(record.get("date") or record.get("posted_at")),
            }
        )
    return parsed


class GitLabAdapter(BaseAdapter):
    company = "gitlab"
    start_url = "https://about.gitlab.com/jobs/all-jobs/"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        html = self.context.client.get_text(self.start_url)
        self.save_raw("all_jobs_page", html, "html")
        soup = BeautifulSoup(html, "html.parser")
        payload_tag = soup.select_one("script[data-nuxt-data][data-src]")
        if not payload_tag:
            self.save_raw("status", {"status": "no Nuxt payload found"})
            return []
        payload_url = absolute_url("https://about.gitlab.com", payload_tag.get("data-src", ""))
        payload = self.context.client.get_json(payload_url)
        self.save_raw("nuxt_payload", payload)
        jobs = []
        for fields in parse_gitlab_jobs(payload)[: self.cap(max_jobs)]:
            if fields.get("title"):
                jobs.append(self.make_job(fields, **fields))
        return jobs
