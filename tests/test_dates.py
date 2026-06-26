from datetime import datetime, timezone

from src.models import JobRecord
from src.utils.dates import filter_recent_jobs, parse_posted_at


def test_parse_common_posted_at_formats() -> None:
    assert parse_posted_at("2026-05-31T12:00:00Z") is not None
    assert parse_posted_at("2026-06-02T16:00:00+0000") == datetime(2026, 6, 2, 16, tzinfo=timezone.utc)
    assert parse_posted_at("2026-06-02 10:22 AM") == datetime(2026, 6, 2, 10, 22, tzinfo=timezone.utc)
    assert parse_posted_at("May 31, 2026") is not None
    assert parse_posted_at("") is None


def test_filter_recent_jobs_excludes_old_and_unknown_by_default() -> None:
    now = datetime(2026, 5, 31, tzinfo=timezone.utc)
    jobs = [
        JobRecord(company="test", job_id="fresh", title="Backend Engineer", posted_at="2026-05-30"),
        JobRecord(company="test", job_id="old", title="Backend Engineer", posted_at="2026-05-01"),
        JobRecord(company="test", job_id="unknown", title="Backend Engineer", posted_at=""),
    ]
    result = filter_recent_jobs(jobs, max_age_days=7, now=now)
    assert [job.job_id for job in result.jobs] == ["fresh"]
    assert result.old_count == 1
    assert result.unknown_count == 1


def test_filter_recent_jobs_supports_hour_window() -> None:
    now = datetime(2026, 6, 2, 12, 0, tzinfo=timezone.utc)
    jobs = [
        JobRecord(company="test", job_id="fresh", title="Backend Engineer", posted_at="2026-06-01T11:00:00Z"),
        JobRecord(company="test", job_id="old", title="Backend Engineer", posted_at="2026-06-01T09:59:59Z"),
    ]
    result = filter_recent_jobs(jobs, max_age_days=7, max_age_hours=26, now=now)
    assert [job.job_id for job in result.jobs] == ["fresh"]
    assert result.old_count == 1
