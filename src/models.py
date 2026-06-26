from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.utils.text import stable_hash


SCHEMA_FIELDS = [
    "company",
    "job_id",
    "title",
    "team",
    "location",
    "country",
    "remote_type",
    "employment_type",
    "description_text",
    "source_url",
    "apply_url",
    "posted_at",
    "role_hits",
    "skill_hits",
    "workstyle_hits",
    "visa_relocation_hits",
    "negative_hits",
    "match_score",
    "matched",
    "raw_hash",
]


class JobRecord(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    company: str
    job_id: str = ""
    title: str
    team: str = ""
    location: str = ""
    country: str = ""
    remote_type: str = ""
    employment_type: str = ""
    description_text: str = ""
    source_url: str = ""
    apply_url: str = ""
    posted_at: str = ""
    role_hits: list[str] = Field(default_factory=list)
    skill_hits: list[str] = Field(default_factory=list)
    workstyle_hits: list[str] = Field(default_factory=list)
    visa_relocation_hits: list[str] = Field(default_factory=list)
    negative_hits: list[str] = Field(default_factory=list)
    match_score: float = 0.0
    matched: bool = False
    raw_hash: str = ""

    @field_validator(
        "role_hits",
        "skill_hits",
        "workstyle_hits",
        "visa_relocation_hits",
        "negative_hits",
        mode="before",
    )
    @classmethod
    def _empty_list_for_none(cls, value: Any) -> list[str]:
        if value is None:
            return []
        return value

    @field_validator(
        "job_id",
        "team",
        "location",
        "country",
        "remote_type",
        "employment_type",
        "description_text",
        "source_url",
        "apply_url",
        "posted_at",
        "raw_hash",
        mode="before",
    )
    @classmethod
    def _empty_string_for_none(cls, value: Any) -> str:
        if value is None:
            return ""
        return str(value)

    def dedupe_key(self) -> str:
        if self.job_id:
            return f"{self.company}:{self.job_id}".lower()
        fallback = {
            "company": self.company,
            "title": self.title,
            "location": self.location,
            "apply_url": self.apply_url,
        }
        return f"{self.company}:hash:{stable_hash(fallback)}"

    def export_row(self) -> dict[str, Any]:
        row = self.model_dump()
        for key in (
            "role_hits",
            "skill_hits",
            "workstyle_hits",
            "visa_relocation_hits",
            "negative_hits",
        ):
            row[key] = "; ".join(row[key])
        return {field: row.get(field, "") for field in SCHEMA_FIELDS}
