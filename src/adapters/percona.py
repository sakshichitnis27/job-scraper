from __future__ import annotations

from typing import Any

from bs4 import BeautifulSoup

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import clean_text


def parse_percona_jobs(html: str, base_url: str = "https://www.percona.com/careers/") -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    jobs: list[dict[str, Any]] = []
    for card in soup.select("div[class*=bde-div-42914-109]"):
        title = clean_text(_card_text(card, "bde-text-42914-100"))
        if not title:
            continue
        team = clean_text(_card_text(card, "bde-text-42914-101"))
        location = clean_text(_card_text(card, "bde-text-42914-102")).removeprefix("Location:").strip()
        employment_type = clean_text(_card_text(card, "bde-text-42914-103")).removeprefix("Work Type").strip()
        description = clean_text(card.get_text(" "))
        jobs.append(
            {
                "job_id": clean_text(f"{title}:{team}:{location}").lower(),
                "title": title,
                "team": team,
                "location": location,
                "remote_type": "remote" if "remote" in f"{title} {location}".lower() else "",
                "employment_type": employment_type,
                "description_text": description,
                "source_url": base_url,
                "apply_url": base_url,
                "posted_at": "",
            }
        )
    return jobs


class PerconaAdapter(BaseAdapter):
    company = "percona"
    start_url = "https://www.percona.com/careers/"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        html = self.context.client.get_text(self.start_url)
        self.save_raw("careers", html, "html")
        jobs: list[JobRecord] = []
        for fields in parse_percona_jobs(html)[: self.cap(max_jobs)]:
            jobs.append(self.make_job(fields, **fields))
        return jobs


def _card_text(card: Any, class_name: str) -> str:
    element = card.select_one(f'div[class*="{class_name}"]')
    return element.get_text(" ", strip=True) if element else ""
