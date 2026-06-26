from pathlib import Path

from src.models import JobRecord, SCHEMA_FIELDS
from src.storage import LocalStorage, dedupe_jobs


def test_schema_fields_present() -> None:
    job = JobRecord(company="test", job_id="1", title="Backend Engineer", raw_hash="abc")
    assert list(job.model_dump().keys()) == SCHEMA_FIELDS


def test_dedupe_prefers_higher_score() -> None:
    low = JobRecord(company="test", job_id="1", title="Backend Engineer", match_score=10, raw_hash="a")
    high = JobRecord(company="test", job_id="1", title="Backend Engineer", match_score=20, raw_hash="b")
    deduped = dedupe_jobs([low, high])
    assert len(deduped) == 1
    assert deduped[0].raw_hash == "b"


def test_storage_exports(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    job = JobRecord(company="test", job_id="1", title="Backend Engineer", matched=True, raw_hash="abc")
    raw = storage.save_raw("test", "jobs", {"ok": True})
    sample = storage.save_adapter_sample("test", [job], "20260101T000000Z")
    normalized = storage.save_normalized([job], "20260101T000000Z")
    matched = storage.save_matched([job], "20260101T000000Z")
    report = storage.save_run_report("20260101T000000Z", "# Report")
    assert raw == tmp_path / "data" / "raw" / "test" / "latest_jobs.json"
    assert sample == tmp_path / "data" / "normalized" / "latest_test_sample.json"
    assert normalized == tmp_path / "data" / "normalized" / "latest.json"
    assert matched["json"] == tmp_path / "data" / "matched" / "matched_jobs.json"
    assert matched["csv"] == tmp_path / "data" / "matched" / "matched_jobs.csv"
    assert matched["digest"] == tmp_path / "data" / "matched" / "digest.md"
    assert report == tmp_path / "artifacts" / "run_reports" / "latest.md"
    assert raw.exists()
    assert sample.exists()
    assert normalized.exists()
    assert matched["json"].exists()
    assert matched["csv"].exists()
    assert matched["digest"].exists()
    assert report.exists()


def test_notified_job_state_filters_already_sent_jobs(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    first = JobRecord(company="test", job_id="1", title="Backend Engineer")
    second = JobRecord(company="test", job_id="2", title="Frontend Engineer")

    storage.mark_jobs_notified([first], "20260101T000000Z")

    assert storage.load_notified_job_keys() == {first.dedupe_key()}
    assert storage.filter_new_jobs([first, second]) == [second]
