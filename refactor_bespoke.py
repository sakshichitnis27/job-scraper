from src.adapters.bespoke import BespokeAdapter
import re

with open("src/adapters/bespoke.py", "r") as f:
    text = f.read()

new_bespoke = """from __future__ import annotations

from typing import ClassVar

from bs4 import BeautifulSoup
from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import clean_text


def parse_bespoke_jobs(html: str, start_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    jobs: list[dict[str, str]] = []
    links = soup.find_all("a", href=True)
    for a in links:
        href = a["href"]
        text = clean_text(a.get_text())
        if ("job" in href.lower() or "role" in href.lower()) and len(text) > 5:
            url = href if href.startswith("http") else f"{start_url.rstrip('/')}/{href.lstrip('/')}"
            if text.lower() in ["jobs", "careers", "search jobs", "view jobs"]:
                continue
            jobs.append({
                "job_id": href,
                "title": text,
                "team": "",
                "location": "",
                "remote_type": "",
                "employment_type": "",
                "description_text": "Custom parser needed for this bespoke site.",
                "source_url": url,
                "apply_url": url,
                "posted_at": "",
            })
    return jobs


class BespokeAdapter(BaseAdapter):
    company: ClassVar[str]
    start_url: ClassVar[str]

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        try:
            html = self.context.client.get_text(self.start_url)
            self.save_raw("homepage", html, "html")
            
            parsed = parse_bespoke_jobs(html, self.start_url)
            jobs = []
            for fields in parsed:
                if len(jobs) >= self.cap(max_jobs):
                    break
                jobs.append(self.make_job(**fields))
            return jobs
        except Exception as e:
            self.save_raw("error", {"error": str(e)}, "json")
            return []
"""

# replace top part until make_bespoke_adapter
text = re.sub(r'^.*?def make_bespoke_adapter', new_bespoke + '\ndef make_bespoke_adapter', text, flags=re.DOTALL)

with open("src/adapters/bespoke.py", "w") as f:
    f.write(text)
