from __future__ import annotations

from typing import Any

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import absolute_url, clean_text, html_to_text, join_values


AMAZON_EUROPE_COUNTRIES: dict[str, str] = {
    "AUT": "Austria",
    "BEL": "Belgium",
    "CHE": "Switzerland",
    "CZE": "Czech Republic",
    "DEU": "Germany",
    "DNK": "Denmark",
    "ESP": "Spain",
    "EST": "Estonia",
    "FIN": "Finland",
    "FRA": "France",
    "GBR": "United Kingdom",
    "GRC": "Greece",
    "HRV": "Croatia",
    "HUN": "Hungary",
    "IRL": "Ireland",
    "ITA": "Italy",
    "LUX": "Luxembourg",
    "NLD": "Netherlands",
    "NOR": "Norway",
    "POL": "Poland",
    "PRT": "Portugal",
    "ROU": "Romania",
    "SVK": "Slovakia",
    "SWE": "Sweden",
}


def parse_amazon_job(record: dict[str, Any], base_url: str = "https://www.amazon.jobs") -> dict[str, str]:
    country_code = clean_text(record.get("country_code"))
    source_url = absolute_url(base_url, clean_text(record.get("job_path")))
    description = join_values(
        [
            html_to_text(record.get("description")),
            html_to_text(record.get("basic_qualifications")),
            html_to_text(record.get("preferred_qualifications")),
        ]
    )
    return {
        "job_id": clean_text(record.get("id_icims") or record.get("id")),
        "title": clean_text(record.get("title")),
        "team": clean_text(record.get("job_category") or record.get("job_family") or record.get("business_category")),
        "location": clean_text(record.get("normalized_location") or record.get("location")),
        "country": AMAZON_EUROPE_COUNTRIES.get(country_code, country_code),
        "remote_type": _remote_type(record),
        "employment_type": clean_text(record.get("job_schedule_type")),
        "description_text": description,
        "source_url": source_url,
        "apply_url": clean_text(record.get("url_next_step")) or source_url,
        "posted_at": clean_text(record.get("posted_date")),
    }


class AmazonEuropeAdapter(BaseAdapter):
    company = "amazon_eu"
    start_url = "https://www.amazon.jobs/en/search.json"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        jobs: list[JobRecord] = []
        limit = self.cap(max_jobs)
        page_size = min(limit, 10)
        for country_code in AMAZON_EUROPE_COUNTRIES:
            for page in range(self.page_cap(max_pages)):
                if len(jobs) >= limit:
                    return jobs
                payload = self.context.client.get_json(
                    self.start_url,
                    params=[
                        ("offset", page * page_size),
                        ("result_limit", page_size),
                        ("sort", "recent"),
                        ("normalized_country_code[]", country_code),
                    ],
                )
                self.save_raw(f"{country_code.lower()}_page_{page + 1}", payload)
                records = payload.get("jobs", []) if isinstance(payload, dict) else []
                if not records:
                    break
                for record in records:
                    if len(jobs) >= limit:
                        return jobs
                    fields = parse_amazon_job(record)
                    if fields.get("title"):
                        jobs.append(self.make_job(record, **fields))
        return jobs


def _remote_type(record: dict[str, Any]) -> str:
    text = f"{record.get('location', '')} {record.get('normalized_location', '')} {record.get('description', '')}".lower()
    if "remote" in text or "virtual" in text:
        return "remote"
    if "hybrid" in text:
        return "hybrid"
    return ""
