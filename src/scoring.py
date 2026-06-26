from __future__ import annotations

import re
from dataclasses import dataclass

from src.constants import (
    MIN_MATCH_SCORE,
    NEGATIVE_KEYWORDS,
    ROLE_KEYWORDS,
    SKILL_KEYWORDS,
    TITLE_EXCLUDE_KEYWORDS,
    VISA_RELOCATION_KEYWORDS,
    WORKSTYLE_KEYWORDS,
)
from src.models import JobRecord


@dataclass(frozen=True)
class ScoreResult:
    role_hits: list[str]
    skill_hits: list[str]
    workstyle_hits: list[str]
    visa_relocation_hits: list[str]
    negative_hits: list[str]
    match_score: float
    matched: bool


def _keyword_pattern(keyword: str) -> re.Pattern[str]:
    escaped = re.escape(keyword.lower()).replace(r"\ ", r"\s+")
    prefix = r"(?<![a-z0-9])" if keyword[0].isalnum() else ""
    suffix = r"(?![a-z0-9])" if keyword[-1].isalnum() else ""
    return re.compile(prefix + escaped + suffix, re.IGNORECASE)


def find_hits(text: str, keywords: list[str]) -> list[str]:
    normalized = text.lower()
    hits = [keyword for keyword in keywords if _keyword_pattern(keyword).search(normalized)]
    return sorted(set(hits), key=lambda item: keywords.index(item))


def score_text(title: str, body: str) -> ScoreResult:
    title_text = title or ""
    full_text = " ".join(part for part in [title, body] if part)
    role_hits = find_hits(full_text, ROLE_KEYWORDS)
    title_role_hits = find_hits(title_text, ROLE_KEYWORDS)
    skill_hits = find_hits(full_text, SKILL_KEYWORDS)
    workstyle_hits = find_hits(full_text, WORKSTYLE_KEYWORDS)
    visa_hits = find_hits(full_text, VISA_RELOCATION_KEYWORDS)
    negative_hits = find_hits(full_text, NEGATIVE_KEYWORDS)
    title_exclude_hits = find_hits(title_text, TITLE_EXCLUDE_KEYWORDS)
    for hit in title_exclude_hits:
        if hit not in negative_hits:
            negative_hits.append(hit)

    score = 0.0
    score += len(role_hits) * 12
    score += len(title_role_hits) * 10
    score += min(len(skill_hits), 10) * 5
    score += min(len(workstyle_hits), 5) * 4
    score += min(len(visa_hits), 5) * 6

    clearly_software = bool(role_hits) and len(skill_hits) >= 2
    if negative_hits:
        score -= len(negative_hits) * (2 if clearly_software else 8)
    if title_exclude_hits:
        score -= len(title_exclude_hits) * 20

    if score < 0:
        score = 0.0
    matched = (
        not title_exclude_hits
        and score >= MIN_MATCH_SCORE
        and (
            (bool(role_hits) and len(skill_hits) >= 2)
            or (bool(role_hits) and bool(visa_hits))
            or (bool(role_hits) and bool(workstyle_hits) and bool(skill_hits))
        )
    )

    return ScoreResult(
        role_hits=role_hits,
        skill_hits=skill_hits,
        workstyle_hits=workstyle_hits,
        visa_relocation_hits=visa_hits,
        negative_hits=negative_hits,
        match_score=round(score, 2),
        matched=matched,
    )


def score_job(job: JobRecord) -> JobRecord:
    body = " ".join(
        part
        for part in [
            job.team,
            job.location,
            job.remote_type,
            job.employment_type,
            job.description_text,
        ]
        if part
    )
    result = score_text(job.title, body)
    return job.model_copy(update=result.__dict__)
