from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.http import RobotsDeniedError
from src.utils.text import clean_text, html_to_text, join_values


def _timestamp_to_iso(value: Any) -> str:
    if not value:
        return ""
    try:
        return datetime.fromtimestamp(int(value), timezone.utc).isoformat()
    except (TypeError, ValueError, OSError):
        return str(value)


def _custom(detail: dict[str, Any], *names: str) -> str:
    for name in names:
        value = detail.get(name)
        if value:
            return join_values(value)
    custom = detail.get("customFields") or {}
    if isinstance(custom, dict):
        for name in names:
            value = custom.get(name)
            if value:
                return join_values(value)
    return ""


def parse_eightfold_position(
    company: str,
    position: dict[str, Any],
    detail: dict[str, Any],
    public_base_url: str,
) -> dict[str, Any]:
    data = detail.get("data", detail) if isinstance(detail, dict) else {}
    action = data.get("positionUserActions", {}).get("applyAction", {})
    apply_url = action.get("applyUrl") or data.get("applyUrl") or data.get("publicUrl") or position.get("positionUrl")
    source_url = data.get("publicUrl") or position.get("positionUrl") or f"{public_base_url.rstrip('/')}/{position.get('id', '')}"
    description = data.get("jobDescription") or data.get("description") or position.get("jobDescription") or ""
    remote_type = (
        _custom(data, "efcustomTextWorkSite", "workLocationOption", "workSite")
        or join_values(position.get("workLocationOption"))
    )
    employment_type = _custom(data, "efcustomTextEmploymentType", "employmentType") or join_values(
        position.get("employmentType")
    )
    return {
        "company": company,
        "job_id": clean_text(position.get("displayJobId") or position.get("atsJobId") or position.get("id")),
        "title": clean_text(position.get("name") or data.get("name") or data.get("title")),
        "team": clean_text(position.get("department") or data.get("department") or _custom(data, "department")),
        "location": join_values(position.get("locations") or data.get("locations") or position.get("standardizedLocations")),
        "remote_type": remote_type,
        "employment_type": employment_type,
        "description_text": html_to_text(description),
        "source_url": source_url,
        "apply_url": apply_url or source_url,
        "posted_at": _timestamp_to_iso(position.get("postedTs") or data.get("postedTs")),
    }


class EightfoldAdapter(BaseAdapter):
    search_url: str
    detail_url: str
    domain: str
    public_base_url: str

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        jobs: list[JobRecord] = []
        start = 0
        limit = self.cap(max_jobs)
        for page in range(self.page_cap(max_pages)):
            try:
                payload = self.context.client.get_json(
                    self.search_url,
                    params={"domain": self.domain, "query": "", "location": "", "start": start},
                )
            except RobotsDeniedError as exc:
                self.save_raw(
                    "robots_disallowed_endpoint",
                    {
                        "status": "skipped",
                        "reason": str(exc),
                        "start_url": self.start_url,
                        "endpoint": self.search_url,
                    },
                )
                return jobs
            self.save_raw(f"search_page_{page + 1}", payload)
            positions = payload.get("data", {}).get("positions", []) if isinstance(payload, dict) else []
            if not positions:
                break
            for position in positions:
                if len(jobs) >= limit:
                    return jobs
                position_id = position.get("id")
                detail_payload: dict[str, Any] = {}
                if position_id:
                    detail_payload = self.context.client.get_json(
                        self.detail_url,
                        params={"position_id": position_id, "domain": self.domain, "hl": "en"},
                    )
                    self.save_raw(f"detail_{position_id}", detail_payload)
                fields = parse_eightfold_position(self.company, position, detail_payload, self.public_base_url)
                fields.pop("company", None)
                if fields.get("title"):
                    jobs.append(self.make_job({"position": position, "detail": detail_payload}, **fields))
            start += len(positions)
        return jobs
