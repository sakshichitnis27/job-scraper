from __future__ import annotations

import json
from typing import Any, ClassVar

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.source_registry import WORKDAY_SOURCES, WATCHLIST_WORKDAY_SOURCES
from src.utils.text import clean_text, html_to_text, join_values


def parse_workday_jobs(payload: Any, base_url: str) -> list[dict[str, str]]:
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            return []
            
    postings = payload.get("jobPostings", []) if isinstance(payload, dict) else []
    jobs: list[dict[str, str]] = []
    
    for posting in postings:
        if not isinstance(posting, dict):
            continue
            
        title = clean_text(posting.get("title"))
        if not title:
            continue
            
        external_path = clean_text(posting.get("externalPath"))
        source_url = f"{base_url.rstrip('/')}/en-US{external_path}" if external_path else ""
        
        location = clean_text(posting.get("locationsText"))
        posted_on = clean_text(posting.get("postedOn"))
        
        # Additional fields might be in bulletFields or other metadata
        bullet_fields = posting.get("bulletFields", [])
        description = join_values([title, location] + bullet_fields)
        
        jobs.append(
            {
                "job_id": clean_text(posting.get("bulletFields", [""])[0] if posting.get("bulletFields") else external_path),
                "title": title,
                "team": "",
                "location": location,
                "remote_type": "remote" if "remote" in f"{location} {description}".lower() else "",
                "employment_type": "",
                "description_text": html_to_text(description),
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": posted_on,
            }
        )
    return jobs


class WorkdayAdapter(BaseAdapter):
    workday_base_url: ClassVar[str]
    workday_tenant: ClassVar[str]
    workday_site: ClassVar[str]
    
    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        jobs: list[JobRecord] = []
        page_size = 20
        # Workday standard JSON search endpoint
        api_url = f"{self.workday_base_url.rstrip('/')}/wday/cxs/{self.workday_tenant}/{self.workday_site}/jobs"
        
        for page in range(self.page_cap(max_pages)):
            offset = page * page_size
            payload = {
                "appliedFacets": {},
                "limit": page_size,
                "offset": offset,
                "searchText": ""
            }
            
            response_json = self.context.client.post_json(
                api_url,
                payload,
                headers={"Accept": "application/json"}
            )
            self.save_raw(f"search_page_{page + 1}", json.dumps(response_json), "json")
            
            parsed = parse_workday_jobs(response_json, self.workday_base_url)
            if not parsed:
                # Could be end of results or error
                if page == 0:
                    self.save_raw(
                        "status",
                        {
                            "status": "manual_follow_up_needed",
                            "reason": "Workday search endpoint did not return parseable job rows.",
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


def make_workday_adapter(company: str, base_url: str, tenant: str, site: str) -> type[WorkdayAdapter]:
    return type(
        _adapter_class_name(company),
        (WorkdayAdapter,),
        {
            "company": company,
            "workday_base_url": base_url,
            "workday_tenant": tenant,
            "workday_site": site,
        },
    )


def _adapter_class_name(company: str) -> str:
    return "".join(part.capitalize() for part in company.replace("-", "_").split("_")) + "Adapter"


WORKDAY_ADAPTERS: dict[str, type[WorkdayAdapter]] = {
    company: make_workday_adapter(company, base_url, tenant, site)
    for company, (base_url, tenant, site) in (WORKDAY_SOURCES | WATCHLIST_WORKDAY_SOURCES).items()
}
