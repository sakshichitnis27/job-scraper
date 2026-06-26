from __future__ import annotations

from urllib.parse import unquote

from bs4 import BeautifulSoup

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import absolute_url, clean_text, html_to_text, raw_field


SEARCH_PAYLOAD = {
    "query": "",
    "search_fields": {
        "title": {},
        "location": {},
        "category": {},
        "city_filter": {},
        "country_filter": {},
        "remote_locations": {},
        "hybrid_locations": {},
    },
    "result_fields": {
        "title": {"raw": {}},
        "location": {"raw": {}},
        "remote_locations": {"raw": {}},
        "hybrid_locations": {"raw": {}},
        "job_type": {"raw": {}},
        "content": {"snippet": {"fallback": True}},
        "category": {"raw": {}},
        "country_filter": {"raw": {}},
        "city_filter": {"raw": {}},
        "url": {"raw": {}},
        "created_at": {"raw": {}},
    },
    "page": {"size": 10, "current": 1},
    "filters": {"all": [{"any": [{"group_id": 1509}]}, {"any": [{"live": 1}]}]},
    "facets": {
        "category": {"type": "value", "size": 30},
        "location": {"type": "value", "size": 30},
        "job_type": {"type": "value", "size": 30},
    },
    "sort": [{"_score": "desc"}, {"created_at": "desc"}],
}


def parse_elastic_results(payload: dict) -> list[dict[str, str]]:
    jobs = []
    for item in payload.get("results", []):
        url = clean_text(raw_field(item.get("url")))
        source_url = absolute_url("https://jobs.elastic.co/jobs/", url)
        jobs.append(
            {
                "job_id": clean_text(item.get("id", {}).get("raw") or item.get("_meta", {}).get("id")),
                "title": clean_text(raw_field(item.get("title"))),
                "team": clean_text(raw_field(item.get("category"))),
                "location": clean_text(raw_field(item.get("location"))),
                "country": clean_text(raw_field(item.get("country_filter"))),
                "remote_type": clean_text(raw_field(item.get("job_type"))),
                "employment_type": "",
                "description_text": html_to_text(raw_field(item.get("content"))),
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": clean_text(raw_field(item.get("created_at"))),
            }
        )
    return jobs


def parse_elastic_detail(html: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.select_one("#job-title") or soup.select_one("h1")
    content = soup.select_one("#job-desc") or soup.select_one("main") or soup.body
    return {
        "title": clean_text(title.get_text(" ") if title else ""),
        "description_text": html_to_text(str(content) if content else html),
    }


class ElasticAdapter(BaseAdapter):
    company = "elastic"
    start_url = "https://jobs.elastic.co/"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        limit = self.cap(max_jobs)
        try:
            self.context.client.get_text("https://jobs.elastic.co/sanctum/csrf-cookie")
            token = unquote(self.context.client.cookie_value("XSRF-TOKEN"))
            headers = {"X-Requested-With": "XMLHttpRequest", "X-XSRF-TOKEN": token}
            payload = {**SEARCH_PAYLOAD, "page": {"size": min(limit, 50), "current": 1}}
            response = self.context.client.post_json("https://jobs.elastic.co/api/appSearch", payload, headers=headers)
        except Exception as exc:
            self.save_raw(
                "manual_follow_up_needed",
                {
                    "status": "manual follow-up needed",
                    "reason": str(exc),
                    "start_url": self.start_url,
                },
            )
            return []

        self.save_raw("app_search_page_1", response)
        jobs: list[JobRecord] = []
        for fields in parse_elastic_results(response)[:limit]:
            detail = {}
            if fields.get("source_url"):
                try:
                    detail_html = self.context.client.get_text(fields["source_url"])
                    self.save_raw(f"detail_{fields.get('job_id') or len(jobs) + 1}", detail_html, "html")
                    detail = parse_elastic_detail(detail_html)
                except Exception:
                    detail = {}
            merged = {**fields, **{key: value for key, value in detail.items() if value}}
            if merged.get("title"):
                jobs.append(self.make_job({"search": fields, "detail": detail}, **merged))
        return jobs
