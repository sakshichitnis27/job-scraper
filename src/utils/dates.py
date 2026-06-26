from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, time, timezone, timedelta

from src.models import JobRecord


DATE_FORMATS = (
    "%B %d, %Y",
    "%b %d, %Y",
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%m/%d/%Y",
    "%Y-%m-%d %I:%M %p",
)


def parse_posted_at(value: str) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None
    if text.isdigit():
        try:
            return datetime.fromtimestamp(int(text), timezone.utc)
        except (ValueError, OSError):
            return None
    iso_text = text.replace("Z", "+00:00")
    iso_text = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", iso_text)
    try:
        parsed = datetime.fromisoformat(iso_text)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        pass
    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt)
            return parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


@dataclass(frozen=True)
class FreshnessResult:
    jobs: list[JobRecord]
    old_count: int
    unknown_count: int


def filter_recent_jobs(
    jobs: list[JobRecord],
    max_age_days: int,
    include_unknown_posted_at: bool = False,
    now: datetime | None = None,
    max_age_hours: int | None = None,
) -> FreshnessResult:
    if max_age_hours is not None and max_age_hours < 0:
        return FreshnessResult(jobs=jobs, old_count=0, unknown_count=0)
    if max_age_hours is None and max_age_days < 0:
        return FreshnessResult(jobs=jobs, old_count=0, unknown_count=0)
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    reference = reference.astimezone(timezone.utc)
    if max_age_hours is not None:
        cutoff = reference - timedelta(hours=max_age_hours)
    else:
        cutoff = reference - timedelta(days=max_age_days)
    fresh_jobs: list[JobRecord] = []
    old_count = 0
    unknown_count = 0
    for job in jobs:
        posted_at = parse_posted_at(job.posted_at)
        if posted_at is None:
            unknown_count += 1
            if include_unknown_posted_at:
                fresh_jobs.append(job)
            continue
        if posted_at >= cutoff:
            fresh_jobs.append(job)
        else:
            old_count += 1
    return FreshnessResult(jobs=fresh_jobs, old_count=old_count, unknown_count=unknown_count)
