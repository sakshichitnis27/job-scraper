from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, ClassVar

from src.config import Settings
from src.models import JobRecord
from src.storage import LocalStorage
from src.utils.http import PoliteHttpClient
from src.utils.text import extract_country, stable_hash


@dataclass
class AdapterContext:
    client: PoliteHttpClient
    storage: LocalStorage
    settings: Settings


class BaseAdapter(ABC):
    company: ClassVar[str]
    start_url: ClassVar[str]

    def __init__(self, context: AdapterContext) -> None:
        self.context = context

    @abstractmethod
    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        raise NotImplementedError

    def save_raw(self, label: str, content: Any, suffix: str = "json") -> None:
        self.context.storage.save_raw(self.company, label, content, suffix)

    def make_job(self, raw: Any, **fields: Any) -> JobRecord:
        location = fields.get("location", "")
        if not fields.get("country"):
            fields["country"] = extract_country(location)
        if not fields.get("raw_hash"):
            fields["raw_hash"] = stable_hash(raw)
        if not fields.get("apply_url"):
            fields["apply_url"] = fields.get("source_url", "")
        return JobRecord(company=self.company, **fields)

    def cap(self, max_jobs: int | None) -> int:
        return max_jobs or self.context.settings.max_jobs_per_company

    def page_cap(self, max_pages: int | None) -> int:
        return max_pages or self.context.settings.max_pages_per_company
