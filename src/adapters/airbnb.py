from __future__ import annotations

import re

from bs4 import BeautifulSoup

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import absolute_url, clean_text, html_to_text


BASE_URL = "https://careers.airbnb.com"


def parse_airbnb_listings(html: str, base_url: str = BASE_URL) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    items = soup.select("ul.job-list li")
    if not items:
        anchors = soup.select("a[href*='/positions/']")
        items = [anchor.parent for anchor in anchors if anchor.parent]
    jobs: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in items:
        link = item.select_one("a[href*='/positions/']")
        if not link:
            continue
        href = absolute_url(base_url, link.get("href", ""))
        if href in seen:
            continue
        seen.add(href)
        title = clean_text(link.get_text(" ")) or clean_text(item.select_one("h2,h3").get_text(" ") if item.select_one("h2,h3") else "")
        text = clean_text(item.get_text(" "))
        job_id_match = re.search(r"/positions/(\d+)/", href)
        jobs.append(
            {
                "job_id": job_id_match.group(1) if job_id_match else "",
                "title": title,
                "location": text.replace(title, "", 1).strip(),
                "remote_type": "Live and Work Anywhere"
                if "Live and Work Anywhere" in text
                else ("Hybrid" if "Hybrid" in text else ""),
                "employment_type": "Contract" if "contract" in text.lower() else "",
                "source_url": href,
                "apply_url": href,
            }
        )
    return jobs


def parse_airbnb_detail(html: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.select_one("h1")
    content = soup.select_one("main") or soup.select_one("article") or soup.body
    text = html_to_text(str(content) if content else html)
    return {
        "title": clean_text(title.get_text(" ") if title else ""),
        "description_text": text,
        "remote_type": "Live and Work Anywhere"
        if "Live and Work Anywhere" in text
        else ("Hybrid" if "Hybrid" in text else ""),
        "employment_type": "Contract" if "contract" in text.lower() else "",
    }


class AirbnbAdapter(BaseAdapter):
    company = "airbnb"
    start_url = "https://careers.airbnb.com/positions/"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        jobs: list[JobRecord] = []
        limit = self.cap(max_jobs)
        next_url = self.start_url
        for page in range(1, self.page_cap(max_pages) + 1):
            html = self.context.client.get_text(next_url)
            self.save_raw(f"list_page_{page}", html, "html")
            listings = parse_airbnb_listings(html)
            for listing in listings:
                if len(jobs) >= limit:
                    return jobs
                detail: dict[str, str] = {}
                if listing.get("source_url"):
                    detail_html = self.context.client.get_text(listing["source_url"])
                    self.save_raw(f"detail_{listing.get('job_id') or len(jobs) + 1}", detail_html, "html")
                    detail = parse_airbnb_detail(detail_html)
                fields = {**listing, **{key: value for key, value in detail.items() if value}}
                if fields.get("title"):
                    jobs.append(self.make_job({"listing": listing, "detail": detail}, **fields))
            soup = BeautifulSoup(html, "html.parser")
            next_link = soup.select_one("link[rel='next']") or soup.select_one("a.next")
            href = next_link.get("href") if next_link else ""
            if not href:
                break
            next_url = absolute_url(BASE_URL, href)
        return jobs
