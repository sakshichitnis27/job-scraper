from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from src.models import JobRecord, SCHEMA_FIELDS
from src.notifications import build_markdown_digest


class StorageBackend(Protocol):
    def save_raw(self, company: str, label: str, content: Any, suffix: str = "json") -> Path:
        ...

    def save_normalized(self, jobs: list[JobRecord], timestamp: str) -> Path:
        ...

    def save_matched(self, jobs: list[JobRecord], timestamp: str) -> dict[str, Path]:
        ...


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def dedupe_jobs(jobs: list[JobRecord]) -> list[JobRecord]:
    by_key: dict[str, JobRecord] = {}
    for job in jobs:
        key = job.dedupe_key()
        existing = by_key.get(key)
        if existing is None or job.match_score > existing.match_score:
            by_key[key] = job
    return list(by_key.values())


class LocalStorage:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir
        self.data_dir = root_dir / "data"
        self.raw_dir = self.data_dir / "raw"
        self.normalized_dir = self.data_dir / "normalized"
        self.matched_dir = self.data_dir / "matched"
        self.state_dir = self.data_dir / "state"
        self.notified_jobs_path = self.state_dir / "notified_jobs.json"
        self.reports_dir = root_dir / "artifacts" / "run_reports"
        for directory in (self.raw_dir, self.normalized_dir, self.matched_dir, self.state_dir, self.reports_dir):
            directory.mkdir(parents=True, exist_ok=True)

    def save_raw(self, company: str, label: str, content: Any, suffix: str = "json") -> Path:
        company_dir = self.raw_dir / company
        company_dir.mkdir(parents=True, exist_ok=True)
        safe_label = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in label)
        path = company_dir / f"latest_{safe_label}.{suffix}"
        if suffix == "json":
            path.write_text(json.dumps(content, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        else:
            path.write_text(str(content), encoding="utf-8")
        return path

    def save_adapter_sample(self, company: str, jobs: list[JobRecord], timestamp: str) -> Path:
        path = self.normalized_dir / f"latest_{company}_sample.json"
        path.write_text(
            json.dumps([job.model_dump() for job in jobs[:5]], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return path

    def save_normalized(self, jobs: list[JobRecord], timestamp: str) -> Path:
        path = self.normalized_dir / "latest.json"
        payload = [job.model_dump() for job in jobs]
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def save_matched(self, jobs: list[JobRecord], timestamp: str) -> dict[str, Path]:
        json_path = self.matched_dir / "matched_jobs.json"
        csv_path = self.matched_dir / "matched_jobs.csv"
        digest_path = self.matched_dir / "digest.md"

        payload = [job.model_dump() for job in jobs]
        json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=SCHEMA_FIELDS)
            writer.writeheader()
            writer.writerows(job.export_row() for job in jobs)

        digest = build_markdown_digest(jobs)
        digest_path.write_text(digest, encoding="utf-8")
        return {"json": json_path, "csv": csv_path, "digest": digest_path}

    def save_run_report(self, timestamp: str, report: str) -> Path:
        path = self.reports_dir / "latest.md"
        path.write_text(report, encoding="utf-8")
        return path

    def load_notified_job_keys(self) -> set[str]:
        if not self.notified_jobs_path.exists():
            return set()
        payload = json.loads(self.notified_jobs_path.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            return {str(item) for item in payload}
        if isinstance(payload, dict):
            keys = payload.get("keys", [])
            if isinstance(keys, list):
                return {str(item) for item in keys}
        raise ValueError(f"Invalid notified-job state file: {self.notified_jobs_path}")

    def filter_new_jobs(self, jobs: list[JobRecord]) -> list[JobRecord]:
        notified = self.load_notified_job_keys()
        return [job for job in jobs if job.dedupe_key() not in notified]

    def mark_jobs_notified(self, jobs: list[JobRecord], timestamp: str) -> Path:
        notified = self.load_notified_job_keys()
        notified.update(job.dedupe_key() for job in jobs)
        payload = {
            "updated_at": timestamp,
            "keys": sorted(notified),
        }
        self.notified_jobs_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return self.notified_jobs_path
