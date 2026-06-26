from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from src.constants import (
    COMPANIES,
    DEFAULT_MAX_JOB_AGE_DAYS,
    DEFAULT_NOTIFY_MATCHED_ONLY,
    DEFAULT_USER_AGENT,
)


class ConfigurationError(ValueError):
    pass


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _optional_int_env(name: str) -> int | None:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return None
    return int(raw)


@dataclass(frozen=True)
class Settings:
    root_dir: Path
    data_dir: Path
    artifacts_dir: Path
    tmp_dir: Path
    mode: str = "local"
    max_jobs_per_company: int = 50
    max_pages_per_company: int = 3
    max_job_age_days: int = DEFAULT_MAX_JOB_AGE_DAYS
    max_job_age_hours: int | None = None
    include_unknown_posted_at: bool = False
    delay_seconds: float = 1.0
    timeout_seconds: float = 30.0
    respect_robots: bool = True
    user_agent: str = DEFAULT_USER_AGENT
    telegram_enabled: bool = False
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    telegram_send_empty: bool = True
    notify_matched_only: bool = DEFAULT_NOTIFY_MATCHED_ONLY

    def validate(self) -> None:
        if self.telegram_enabled:
            missing = [
                name
                for name, value in (
                    ("TELEGRAM_BOT_TOKEN", self.telegram_bot_token),
                    ("TELEGRAM_CHAT_ID", self.telegram_chat_id),
                )
                if not value.strip()
            ]
            if missing:
                raise ConfigurationError(
                    "Telegram is enabled but required environment variable(s) are missing: "
                    + ", ".join(missing)
                )
        if self.timeout_seconds <= 0:
            raise ConfigurationError("JOB_SCRAPER_TIMEOUT_SECONDS must be greater than 0.")
        if self.delay_seconds < 0:
            raise ConfigurationError("JOB_SCRAPER_DELAY_SECONDS must be 0 or greater.")
        if self.max_jobs_per_company <= 0:
            raise ConfigurationError("JOB_SCRAPER_MAX_JOBS_PER_COMPANY must be greater than 0.")
        if self.max_pages_per_company <= 0:
            raise ConfigurationError("JOB_SCRAPER_MAX_PAGES_PER_COMPANY must be greater than 0.")

    @classmethod
    def from_env(cls, root_dir: Path | None = None) -> "Settings":
        root = root_dir or Path(__file__).resolve().parents[1]
        return cls(
            root_dir=root,
            data_dir=root / "data",
            artifacts_dir=root / "artifacts",
            tmp_dir=root / "tmp",
            mode=os.getenv("JOB_SCRAPER_MODE", "local"),
            max_jobs_per_company=int(os.getenv("JOB_SCRAPER_MAX_JOBS_PER_COMPANY", "50")),
            max_pages_per_company=int(os.getenv("JOB_SCRAPER_MAX_PAGES_PER_COMPANY", "3")),
            max_job_age_days=int(os.getenv("JOB_SCRAPER_MAX_JOB_AGE_DAYS", str(DEFAULT_MAX_JOB_AGE_DAYS))),
            max_job_age_hours=_optional_int_env("JOB_SCRAPER_MAX_JOB_AGE_HOURS"),
            include_unknown_posted_at=_bool_env("JOB_SCRAPER_INCLUDE_UNKNOWN_POSTED_AT", False),
            delay_seconds=float(os.getenv("JOB_SCRAPER_DELAY_SECONDS", "1.0")),
            timeout_seconds=float(os.getenv("JOB_SCRAPER_TIMEOUT_SECONDS", "30")),
            respect_robots=_bool_env("JOB_SCRAPER_RESPECT_ROBOTS", True),
            user_agent=os.getenv("JOB_SCRAPER_USER_AGENT", DEFAULT_USER_AGENT),
            telegram_enabled=_bool_env("JOB_SCRAPER_TELEGRAM_ENABLED", False),
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
            telegram_send_empty=_bool_env("JOB_SCRAPER_TELEGRAM_SEND_EMPTY", True),
            notify_matched_only=_bool_env("JOB_SCRAPER_NOTIFY_MATCHED_ONLY", DEFAULT_NOTIFY_MATCHED_ONLY),
        )
