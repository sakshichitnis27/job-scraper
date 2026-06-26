from __future__ import annotations

import json
from json import JSONDecodeError
from typing import Any

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import clean_text, html_to_text, join_values


def parse_yahoo_jobs(payload: Any) -> list[dict[str, str]]:
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except JSONDecodeError:
            return []
    records = payload.get("data", []) if isinstance(payload, dict) else []
    jobs: list[dict[str, str]] = []
    for record in records:
        fields = record.get("fields") if isinstance(record, dict) else None
        if not isinstance(fields, dict):
            continue
        title = clean_text(fields.get("JobTitle"))
        if not title:
            continue
        location = join_values([fields.get("PrimaryLocation"), fields.get("OtherLocations")])
        description = join_values([fields.get("JobDescription"), fields.get("JobCategory"), fields.get("Brand")])
        apply_url = clean_text(fields.get("ApplyLink"))
        jobs.append(
            {
                "job_id": clean_text(fields.get("ReqNo") or record.get("id") or apply_url),
                "title": title,
                "team": clean_text(fields.get("Brand")),
                "location": location,
                "remote_type": "remote" if "remote" in f"{location} {description}".lower() else "",
                "employment_type": clean_text(fields.get("JobLevel")),
                "description_text": html_to_text(description),
                "source_url": apply_url,
                "apply_url": apply_url,
                "posted_at": clean_text(fields.get("PostingDate")),
            }
        )
    return jobs


class YahooAdapter(BaseAdapter):
    company = "yahoo"
    start_url = "https://www.yahooinc.com/careers/search.html"
    search_url = "https://www.yahooinc.com/careers/calls/makeVespaCalls.php"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        jobs: list[JobRecord] = []
        page_size = 20
        for page in range(self.page_cap(max_pages)):
            response_text = self.context.client.post_form_text(
                self.search_url,
                data={
                    "searchContent": "",
                    "action": "searchJobs",
                    "job_cats": "",
                    "job_brands": "",
                    "job_locations": "",
                    "job_levels": "",
                    "offset": page * page_size,
                    "check": "true",
                },
            )
            self.save_raw(f"search_page_{page + 1}", response_text, "json")
            parsed = parse_yahoo_jobs(response_text)
            if not parsed:
                self.save_raw(
                    "status",
                    {
                        "status": "manual_follow_up_needed",
                        "reason": "Yahoo search endpoint did not return parseable job rows.",
                    },
                )
                break
            for fields in parsed:
                if len(jobs) >= self.cap(max_jobs):
                    return jobs
                jobs.append(self.make_job(fields, **fields))
            if len(parsed) < page_size:
                break
        return jobs
