from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx

from src.models import JobRecord
from src.utils.dates import parse_posted_at


def build_markdown_digest(jobs: list[JobRecord], generated_at: datetime | None = None) -> str:
    timestamp = generated_at or datetime.now(timezone.utc)
    lines = [
        "# Matched Jobs Digest",
        "",
        f"Generated: {timestamp.isoformat()}",
        f"Matched jobs: {len(jobs)}",
        "",
    ]
    if not jobs:
        lines.append("No matched jobs for this run.")
        return "\n".join(lines) + "\n"

    counts = Counter(job.company for job in jobs)
    lines.append("## Company Counts")
    lines.extend(f"- {company}: {count}" for company, count in sorted(counts.items()))
    lines.append("")
    lines.append("## Jobs")
    for job in sorted(jobs, key=lambda item: item.match_score, reverse=True):
        lines.extend(
            [
                f"### {job.company.title()} - {job.title}",
                f"- Score: {job.match_score}",
                f"- Location: {job.location or 'Unknown'}",
                f"- Team: {job.team or 'Unknown'}",
                f"- Posted: {job.posted_at or 'Unknown'}",
                f"- Workstyle: {job.remote_type or 'Unknown'}",
                f"- Role hits: {', '.join(job.role_hits) or 'None'}",
                f"- Skill hits: {', '.join(job.skill_hits) or 'None'}",
                f"- Visa/relocation hits: {', '.join(job.visa_relocation_hits) or 'None'}",
                f"- Apply: {job.apply_url or job.source_url}",
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


@dataclass(frozen=True)
class TelegramResult:
    enabled: bool
    sent: bool
    message_count: int = 0
    error: str = ""


def _job_age_text(posted_at: str, generated_at: datetime) -> str:
    parsed = parse_posted_at(posted_at)
    if parsed is None:
        return "unknown age"
    age_days = (generated_at.astimezone(timezone.utc).date() - parsed.astimezone(timezone.utc).date()).days
    if age_days <= 0:
        return "posted today"
    if age_days == 1:
        return "1 day old"
    return f"{age_days} days old"


def _telegram_sort_key(job: JobRecord) -> tuple[datetime, float, str]:
    posted = parse_posted_at(job.posted_at) or datetime.min.replace(tzinfo=timezone.utc)
    return (posted, job.match_score, job.company)


def _freshness_text(max_age_days: int, max_age_hours: int | None) -> str:
    if max_age_hours is not None:
        return f"posted within {max_age_hours} hour(s)"
    return f"posted within {max_age_days} day(s)"


def build_telegram_message(
    jobs: list[JobRecord],
    *,
    max_age_days: int,
    matched_only: bool,
    max_age_hours: int | None = None,
    generated_at: datetime | None = None,
) -> str:
    timestamp = generated_at or datetime.now(timezone.utc)
    title = "🔮 Oracle has found jobs for you"
    mode = "matched software jobs" if matched_only else "fresh job links"
    lines = [
        title,
        f"⏱️ Window: {_freshness_text(max_age_days, max_age_hours)}",
        f"🎯 Results: {len(jobs)} {mode}",
        "",
    ]
    if not jobs:
        lines.append("No jobs matched the current notification rule.")
        return "\n".join(lines)

    for index, job in enumerate(sorted(jobs, key=_telegram_sort_key, reverse=True), start=1):
        link = job.apply_url or job.source_url
        if not link:
            continue
        posted = job.posted_at or "Unknown"
        location = job.location or job.country or "Unknown"
        lines.extend(
            [
                f"{index}. {job.title}",
                f"Company: {job.company.title()}",
                f"Location: {location}",
                f"Posted: {posted} ({_job_age_text(job.posted_at, timestamp)})",
                f"Apply: {link}",
                "",
            ]
        )
    return "\n".join(lines).strip()


def _message_chunks(message: str, limit: int = 3900) -> list[str]:
    if len(message) <= limit:
        return [message]
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for line in message.splitlines():
        next_len = current_len + len(line) + 1
        if current and next_len > limit:
            chunks.append("\n".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len = next_len
    if current:
        chunks.append("\n".join(current))
    return chunks


def _telegram_api_url(bot_token: str) -> str:
    return f"https://api.telegram.org/bot{bot_token}/sendMessage"


def _telegram_error(response_payload: Any) -> str:
    if isinstance(response_payload, dict):
        description = response_payload.get("description")
        if description:
            return str(description)
    return "Telegram API request failed"


def _response_payload(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return {}


def send_telegram_message(
    *,
    enabled: bool,
    bot_token: str,
    chat_id: str,
    message: str,
    send_empty: bool,
    jobs: list[JobRecord],
    timeout_seconds: float,
) -> TelegramResult:
    if not enabled:
        return TelegramResult(enabled=False, sent=False)
    if not jobs and not send_empty:
        return TelegramResult(enabled=True, sent=False)
    if not bot_token.strip() or not chat_id.strip():
        return TelegramResult(enabled=True, sent=False, error="Missing Telegram credentials")

    try:
        count = 0
        for chunk in _message_chunks(message):
            response = httpx.post(
                _telegram_api_url(bot_token),
                json={
                    "chat_id": chat_id,
                    "text": chunk,
                    "disable_web_page_preview": True,
                },
                timeout=timeout_seconds,
            )
            if response.status_code >= 400:
                return TelegramResult(
                    enabled=True,
                    sent=False,
                    message_count=count,
                    error=f"Telegram HTTP {response.status_code}: {_telegram_error(_response_payload(response))}",
                )
            payload = _response_payload(response)
            if not payload.get("ok"):
                return TelegramResult(
                    enabled=True,
                    sent=False,
                    message_count=count,
                    error=_telegram_error(payload),
                )
            count += 1
        return TelegramResult(enabled=True, sent=True, message_count=count)
    except Exception as exc:
        return TelegramResult(enabled=True, sent=False, error=repr(exc))
