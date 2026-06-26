from __future__ import annotations

import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from typing import Any

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import clean_text, html_to_text, join_values


def parse_remoteok_jobs(payload: Any) -> list[dict[str, str]]:
    records = payload if isinstance(payload, list) else []
    jobs: list[dict[str, str]] = []
    for record in records:
        if not isinstance(record, dict):
            continue
        title = clean_text(record.get("position") or record.get("title"))
        if not title:
            continue
        source_url = clean_text(record.get("url") or record.get("apply_url"))
        salary = _remoteok_salary(record)
        tags = join_values(record.get("tags"))
        description = join_values([record.get("description"), salary, tags])
        jobs.append(
            {
                "job_id": clean_text(record.get("id") or record.get("slug") or source_url),
                "title": title,
                "team": clean_text(record.get("company")),
                "location": clean_text(record.get("location")),
                "remote_type": "remote",
                "employment_type": "",
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": clean_text(record.get("apply_url") or source_url),
                "posted_at": clean_text(record.get("date") or record.get("epoch")),
            }
        )
    return jobs


def parse_remotive_jobs(payload: Any) -> list[dict[str, str]]:
    records = payload.get("jobs", []) if isinstance(payload, dict) else []
    jobs: list[dict[str, str]] = []
    for record in records:
        if not isinstance(record, dict):
            continue
        title = clean_text(record.get("title"))
        if not title:
            continue
        description = join_values(
            [record.get("description"), record.get("salary"), record.get("category"), record.get("tags")]
        )
        source_url = clean_text(record.get("url"))
        jobs.append(
            {
                "job_id": clean_text(record.get("id")),
                "title": title,
                "team": clean_text(record.get("company_name")),
                "location": clean_text(record.get("candidate_required_location")),
                "remote_type": "remote",
                "employment_type": clean_text(record.get("job_type")),
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": clean_text(record.get("publication_date")),
            }
        )
    return jobs


def parse_arbeitnow_jobs(payload: Any) -> list[dict[str, str]]:
    records = payload.get("data", []) if isinstance(payload, dict) else []
    jobs: list[dict[str, str]] = []
    for record in records:
        if not isinstance(record, dict):
            continue
        title = clean_text(record.get("title"))
        if not title:
            continue
        source_url = clean_text(record.get("url"))
        description = join_values([record.get("description"), record.get("tags"), record.get("job_types")])
        jobs.append(
            {
                "job_id": clean_text(record.get("slug") or source_url),
                "title": title,
                "team": clean_text(record.get("company_name")),
                "location": clean_text(record.get("location")),
                "remote_type": "remote" if record.get("remote") else "",
                "employment_type": join_values(record.get("job_types")),
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": clean_text(record.get("created_at")),
            }
        )
    return jobs


def parse_weworkremotely_jobs(xml_text: str) -> list[dict[str, str]]:
    root = ET.fromstring(xml_text)
    jobs: list[dict[str, str]] = []
    for item in root.findall("./channel/item"):
        raw_title = clean_text(item.findtext("title"))
        employer, title = _split_wwr_title(raw_title)
        if not title:
            continue
        region = clean_text(item.findtext("region"))
        country = clean_text(item.findtext("country"))
        state = clean_text(item.findtext("state"))
        category = clean_text(item.findtext("category"))
        skills = clean_text(item.findtext("skills"))
        employment_type = clean_text(item.findtext("type"))
        source_url = clean_text(item.findtext("link") or item.findtext("guid"))
        description = join_values([item.findtext("description"), category, skills])
        jobs.append(
            {
                "job_id": clean_text(item.findtext("guid") or source_url),
                "title": title,
                "team": employer,
                "location": join_values([region, country, state]),
                "remote_type": "remote",
                "employment_type": employment_type,
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": _rss_date_to_iso(clean_text(item.findtext("pubDate"))),
            }
        )
    return jobs


class RemoteOkAdapter(BaseAdapter):
    company = "remoteok"
    start_url = "https://remoteok.com"
    api_url = "https://remoteok.com/api"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        payload = self.context.client.get_json(self.api_url)
        self.save_raw("jobs", payload)
        return [
            self.make_job(fields, **fields)
            for fields in parse_remoteok_jobs(payload)[: self.cap(max_jobs)]
        ]


class RemotiveAdapter(BaseAdapter):
    company = "remotive"
    start_url = "https://remotive.com"
    api_url = "https://remotive.com/api/remote-jobs"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        payload = self.context.client.get_json(self.api_url, params={"limit": self.cap(max_jobs)})
        self.save_raw("jobs", payload)
        return [
            self.make_job(fields, **fields)
            for fields in parse_remotive_jobs(payload)[: self.cap(max_jobs)]
        ]


class ArbeitnowAdapter(BaseAdapter):
    company = "arbeitnow"
    start_url = "https://www.arbeitnow.com"
    api_url = "https://www.arbeitnow.com/api/job-board-api"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        jobs: list[JobRecord] = []
        for page in range(1, self.page_cap(max_pages) + 1):
            payload = self.context.client.get_json(self.api_url, params={"page": page})
            self.save_raw(f"jobs_page_{page}", payload)
            records = parse_arbeitnow_jobs(payload)
            for fields in records:
                if len(jobs) >= self.cap(max_jobs):
                    return jobs
                jobs.append(self.make_job(fields, **fields))
            if not records or not _has_next_page(payload):
                break
        return jobs


class WeWorkRemotelyAdapter(BaseAdapter):
    company = "weworkremotely"
    start_url = "https://weworkremotely.com/remote-jobs.rss"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        xml_text = self.context.client.get_text(self.start_url)
        self.save_raw("jobs", xml_text, "xml")
        return [
            self.make_job(fields, **fields)
            for fields in parse_weworkremotely_jobs(xml_text)[: self.cap(max_jobs)]
        ]


def _remoteok_salary(record: dict[str, Any]) -> str:
    salary_min = record.get("salary_min") or 0
    salary_max = record.get("salary_max") or 0
    if not salary_min and not salary_max:
        return ""
    if salary_min and salary_max:
        return f"salary {salary_min}-{salary_max}"
    return f"salary {salary_min or salary_max}"


def _split_wwr_title(raw_title: str) -> tuple[str, str]:
    if ": " not in raw_title:
        return "", raw_title
    employer, title = raw_title.split(": ", 1)
    return clean_text(employer), clean_text(title)


def _rss_date_to_iso(value: str) -> str:
    if not value:
        return ""
    try:
        return parsedate_to_datetime(value).isoformat()
    except (TypeError, ValueError):
        return value


def _has_next_page(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    links = payload.get("links")
    return isinstance(links, dict) and bool(links.get("next"))


def parse_himalayas_jobs(payload: Any) -> list[dict[str, str]]:
    records = payload.get("jobs", []) if isinstance(payload, dict) else []
    jobs: list[dict[str, str]] = []
    for record in records:
        if not isinstance(record, dict):
            continue
        title = clean_text(record.get("title"))
        if not title:
            continue
        description = join_values([record.get("description"), record.get("excerpt")])
        source_url = clean_text(record.get("applicationLink") or record.get("guid"))
        jobs.append(
            {
                "job_id": clean_text(record.get("guid") or source_url),
                "title": title,
                "team": clean_text(record.get("companyName")),
                "location": join_values(record.get("locationRestrictions")),
                "remote_type": "remote",
                "employment_type": clean_text(record.get("employmentType")),
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": str(record.get("pubDate") or ""),
            }
        )
    return jobs


class HimalayasAdapter(BaseAdapter):
    company = "himalayas"
    start_url = "https://himalayas.app"
    api_url = "https://himalayas.app/jobs/api"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        payload = self.context.client.get_json(self.api_url, params={"limit": self.cap(max_jobs), "offset": 0})
        self.save_raw("jobs", payload)
        return [
            self.make_job(fields, **fields)
            for fields in parse_himalayas_jobs(payload)[: self.cap(max_jobs)]
        ]
