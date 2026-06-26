from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import Any, ClassVar
from urllib.parse import unquote

from bs4 import BeautifulSoup

from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.text import absolute_url, clean_text, html_to_text, join_values


class HtmlPageAdapter(BaseAdapter):
    start_url: ClassVar[str]

    def parse_jobs(self, html: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        html = self.context.client.get_text(self.start_url)
        self.save_raw("careers", html, "html")
        jobs: list[JobRecord] = []
        for fields in self.parse_jobs(html):
            if len(jobs) >= self.cap(max_jobs):
                break
            if fields.get("title"):
                jobs.append(self.make_job(fields, **fields))
        return jobs


class SapGermanyAdapter(HtmlPageAdapter):
    company = "sap"
    start_url = "https://jobs.sap.com/search/?q=&locationsearch=Germany"

    def parse_jobs(self, html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        jobs: list[dict[str, Any]] = []
        seen: set[str] = set()
        for link in soup.find_all("a", href=True):
            href = str(link["href"])
            if "/job/" not in href:
                continue
            source_url = absolute_url("https://jobs.sap.com", href)
            if source_url in seen:
                continue
            seen.add(source_url)
            title = clean_text(link.get_text(" "))
            location = _sap_location_from_href(href)
            jobs.append(
                {
                    "job_id": _trailing_numeric_id(href),
                    "title": title,
                    "team": "",
                    "location": location,
                    "country": "Germany",
                    "remote_type": "",
                    "employment_type": "",
                    "description_text": clean_text(f"{title} {location} Germany"),
                    "source_url": source_url,
                    "apply_url": source_url,
                    "posted_at": "",
                }
            )
        return jobs


class ZalandoGermanyAdapter(HtmlPageAdapter):
    company = "zalando"
    start_url = "https://jobs.zalando.com/en/jobs?location=Germany&category=Software%20Engineering"

    def parse_jobs(self, html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        jobs: list[dict[str, Any]] = []
        seen: set[str] = set()
        for link in soup.find_all("a", href=True):
            href = str(link["href"])
            if "/en/jobs/" not in href:
                continue
            source_url = absolute_url("https://jobs.zalando.com", href)
            if source_url in seen:
                continue
            seen.add(source_url)
            title = _zalando_title_from_href(href) or clean_text(link.get_text(" ").split(" View job")[0])
            text = clean_text(link.get_text(" "))
            jobs.append(
                {
                    "job_id": _trailing_numeric_id(href),
                    "title": title,
                    "team": _zalando_team(text),
                    "location": "Germany",
                    "country": "Germany",
                    "remote_type": "hybrid" if "hybrid" in text.lower() else "",
                    "employment_type": "",
                    "description_text": text,
                    "source_url": source_url,
                    "apply_url": source_url,
                    "posted_at": "",
                }
            )
        return jobs


class PersonioGermanyAdapter(BaseAdapter):
    company = "personio"
    start_url = "https://personio.jobs.personio.de/xml?language=en"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        text = self.context.client.get_text(self.start_url)
        self.save_raw("jobs", text, "xml")
        root = ET.fromstring(text)
        jobs: list[JobRecord] = []
        for position in root.findall("position"):
            if len(jobs) >= self.cap(max_jobs):
                break
            fields = parse_personio_position(position)
            if not _text_has_any(fields["location"], ("Munich", "Berlin", "Germany")):
                continue
            if fields.get("title"):
                jobs.append(self.make_job(ET.tostring(position, encoding="unicode"), **fields))
        return jobs


def parse_personio_position(position: ET.Element) -> dict[str, str]:
    title = clean_text(position.findtext("name"))
    location_parts = [position.findtext("office")]
    for office in position.findall("./additionalOffices/office"):
        location_parts.append(office.text)
    description = join_values(
        [title, position.findtext("department"), position.findtext("recruitingCategory"), _xml_text(position)]
    )
    return {
        "job_id": clean_text(position.findtext("id")),
        "title": title,
        "team": clean_text(position.findtext("department") or position.findtext("recruitingCategory")),
        "location": join_values(location_parts),
        "country": "Germany",
        "remote_type": "hybrid" if "hybrid" in description.lower() else "",
        "employment_type": clean_text(position.findtext("schedule") or position.findtext("employmentType")),
        "description_text": description,
        "source_url": "https://www.personio.com/about-personio/careers/",
        "apply_url": "https://www.personio.com/about-personio/careers/",
        "posted_at": clean_text(position.findtext("createdAt")),
    }


class BoltEstoniaAdapter(HtmlPageAdapter):
    company = "bolt"
    start_url = "https://bolt.eu/en/careers/positions/"

    def parse_jobs(self, html: str) -> list[dict[str, Any]]:
        jobs: list[dict[str, Any]] = []
        seen: set[str] = set()
        for match in re.finditer(r'\{\\"roleTitle\\":\\"(?P<title>(?:\\\\.|[^"\\])*)\\"', html):
            start = max(0, match.start() - 1200)
            end = min(len(html), match.start() + 6000)
            block = html[start:end]
            if '\\"country\\":\\"Estonia' not in block:
                continue
            title = _decode_rsc_string(match.group("title"))
            href_match = re.search(r'\\"href\\":\\"(?P<href>[^"]+)\\"', block)
            href = _decode_rsc_string(href_match.group("href")) if href_match else "/en/careers/positions/"
            team_match = re.search(r'\\"teamTitle\\":\\"(?P<team>(?:\\\\.|[^"\\])*)\\"', block)
            date_match = re.search(r'\\"jobPostedDate\\":\\"\$D(?P<date>[^"]+)\\"', block)
            source_url = absolute_url("https://bolt.eu", href)
            if source_url in seen:
                continue
            seen.add(source_url)
            jobs.append(
                {
                    "job_id": _trailing_numeric_id(href) or title.lower(),
                    "title": title,
                    "team": _decode_rsc_string(team_match.group("team")) if team_match else "",
                    "location": "Estonia",
                    "country": "Estonia",
                    "remote_type": "",
                    "employment_type": "",
                    "description_text": html_to_text(_decode_rsc_string(block[:2000])),
                    "source_url": source_url,
                    "apply_url": source_url,
                    "posted_at": clean_text(date_match.group("date") if date_match else ""),
                }
            )
        return jobs


class DeelRemoteAdapter(HtmlPageAdapter):
    company = "deel"
    start_url = "https://www.deel.com/careers/"

    def parse_jobs(self, html: str) -> list[dict[str, Any]]:
        return _parse_ashby_links(html, self.start_url, default_location="Remote")


class SupabaseRemoteAdapter(HtmlPageAdapter):
    company = "supabase"
    start_url = "https://supabase.com/careers"

    def parse_jobs(self, html: str) -> list[dict[str, Any]]:
        return _parse_ashby_links(html, self.start_url, default_location="Remote")


class ZapierRemoteAdapter(HtmlPageAdapter):
    company = "zapier"
    start_url = "https://zapier.com/jobs"

    def parse_jobs(self, html: str) -> list[dict[str, Any]]:
        return []


class CriteoFranceAdapter(HtmlPageAdapter):
    company = "criteo"
    start_url = "https://careers.criteo.com/en/jobs/"

    def parse_jobs(self, html: str) -> list[dict[str, Any]]:
        if "Cloudflare" in html and "Displaying 1 to 10" not in html:
            return []
        return _parse_criteo_cards(html)


class StatusOnlyOfficialAdapter(BaseAdapter):
    start_url: ClassVar[str]
    reason: ClassVar[str]

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        html = self.context.client.get_text(self.start_url)
        self.save_raw("careers", html, "html")
        self.save_raw(
            "status",
            {
                "status": "manual_follow_up_needed",
                "reason": self.reason,
                "start_url": self.start_url,
            },
        )
        return []


class SnowflakeAdapter(BaseAdapter):
    company = "snowflake"
    start_url = "https://careers.snowflake.com/widgets"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        payload = {
            "lang": "en_us",
            "deviceType": "desktop",
            "country": "us",
            "pageName": "search-results",
            "ddoKey": "refineSearch",
            "from": 0,
            "jobs": True,
            "counts": True,
            "all_fields": ["category", "country", "city", "state", "postalCode", "location", "type", "jobId", "phLocSlider"],
            "size": self.cap(max_jobs) or 100,
            "clearAll": False,
            "jdsource": "facets",
            "isSliderEnable": False,
            "pageId": "page8-wanGSi",
            "siteType": "external",
            "global": True,
            "selected_fields": {}
        }
        data = self.context.client.post_json(self.start_url, payload)
        self.save_raw("careers", data)
        jobs_data = data.get("refineSearch", {}).get("data", {}).get("jobs", [])
        
        jobs: list[JobRecord] = []
        for fields in jobs_data:
            if len(jobs) >= self.cap(max_jobs):
                break
            title = clean_text(fields.get("title", ""))
            location = clean_text(fields.get("location", ""))
            if not title:
                continue
            
            jobs.append(
                self.make_job(
                    fields,
                    job_id=clean_text(fields.get("jobId", "")),
                    title=title,
                    team=clean_text(fields.get("category", "")),
                    location=location,
                    country=clean_text(fields.get("country", "")),
                    remote_type="",
                    employment_type=clean_text(fields.get("type", "")),
                    description_text=clean_text(fields.get("descriptionTeaser", "")),
                    source_url=clean_text(fields.get("applyUrl", "")),
                    apply_url=clean_text(fields.get("applyUrl", "")),
                    posted_at=clean_text(fields.get("postedDate", "")),
                )
            )
        return jobs


class DuckDuckGoAdapter(StatusOnlyOfficialAdapter):
    company = "duckduckgo"
    start_url = "https://duckduckgo.com/hiring"
    reason = "DuckDuckGo's server-rendered careers page did not expose job cards or a public ATS feed."


class VenmoAdapter(StatusOnlyOfficialAdapter):
    company = "venmo"
    start_url = "https://venmo.com/about/jobs/"
    reason = "Venmo redirects hiring into PayPal-family jobs, which returned a Cloudflare challenge from this environment."


def _parse_ashby_links(html: str, base_url: str, default_location: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    jobs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in soup.find_all("a", href=True):
        href = str(link["href"])
        if "ashby" not in href.lower() and "ashby_jid=" not in href.lower():
            continue
        source_url = absolute_url(base_url, href)
        if source_url in seen:
            continue
        seen.add(source_url)
        text = clean_text(link.get_text(" "))
        title = _title_before_location(text)
        jobs.append(
            {
                "job_id": _ashby_id(href) or source_url,
                "title": title,
                "team": _team_from_text(text),
                "location": _location_from_text(text, default_location),
                "country": "",
                "remote_type": "remote" if _text_has_any(text, ("Remote", "Multiple Locations", "EMEA", "APAC", "AMER")) else "",
                "employment_type": "FullTime" if "FullTime" in text else "",
                "description_text": text,
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": "",
            }
        )
    return jobs


def _parse_generic_links(links: list[Any], base_url: str, location: str) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in links:
        href = str(link["href"])
        source_url = absolute_url(base_url, href)
        if source_url in seen:
            continue
        seen.add(source_url)
        text = clean_text(link.get_text(" "))
        jobs.append(
            {
                "job_id": _trailing_numeric_id(href) or source_url,
                "title": text,
                "team": "",
                "location": location,
                "country": location if location in {"France", "Germany", "Sweden", "Estonia"} else "",
                "remote_type": "remote" if "remote" in text.lower() else "",
                "employment_type": "",
                "description_text": text,
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": "",
            }
        )
    return jobs


def _parse_criteo_cards(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    jobs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for card in soup.select(".card-job"):
        link = card.select_one("h2.card-title a[href]")
        if link is None:
            continue
        source_url = absolute_url("https://careers.criteo.com", str(link["href"]))
        if source_url in seen:
            continue
        seen.add(source_url)
        title = clean_text(link.get_text(" "))
        location = join_values(node.get_text(" ") for node in card.select(".job-meta-locations li"))
        meta_text = clean_text(card.get_text(" "))
        team = ""
        for item in card.select(".job-meta > li"):
            item_text = clean_text(item.get_text(" "))
            if "Hybrid" not in item_text and item_text not in {location, ""}:
                team = item_text
        date_node = card.select_one(".card-date")
        jobs.append(
            {
                "job_id": _criteo_job_id(source_url),
                "title": title,
                "team": team,
                "location": location,
                "remote_type": "hybrid" if "hybrid" in meta_text.lower() else "",
                "employment_type": "",
                "description_text": meta_text,
                "source_url": source_url,
                "apply_url": source_url,
                "posted_at": _criteo_posted_at(clean_text(date_node.get_text(" ") if date_node else "")),
            }
        )
    return jobs


def _sap_location_from_href(href: str) -> str:
    slug = unquote(href.split("/job/", 1)[-1].split("/", 1)[0])
    city = slug.split("-", 1)[0]
    return clean_text(f"{city}, Germany")


def _zalando_title_from_href(href: str) -> str:
    slug = unquote(href.rstrip("/").split("/")[-1])
    slug = re.sub(r"^\d+-", "", slug)
    return clean_text(slug.replace("-", " "))


def _zalando_team(text: str) -> str:
    for team in ("Software Engineering", "Applied Science", "Product Management", "IT Consulting", "Data"):
        if team.lower() in text.lower():
            return team
    return ""


def _trailing_numeric_id(value: str) -> str:
    numbers = re.findall(r"\d+", value)
    return numbers[-1] if numbers else ""


def _criteo_job_id(value: str) -> str:
    match = re.search(r"/jobs/(?P<id>[^/]+)/", value)
    return match.group("id") if match else _trailing_numeric_id(value)


def _criteo_posted_at(value: str) -> str:
    lowered = value.lower().replace("posted", "").strip()
    today = datetime.now(timezone.utc).date()
    if lowered == "today":
        return today.isoformat()
    if lowered == "yesterday":
        return (today - timedelta(days=1)).isoformat()
    match = re.search(r"(\d+)\s+days?\s+ago", lowered)
    if match:
        return (today - timedelta(days=int(match.group(1)))).isoformat()
    return clean_text(value)


def _ashby_id(href: str) -> str:
    if "ashby_jid=" in href:
        return href.split("ashby_jid=", 1)[-1].split("&", 1)[0]
    return href.rstrip("/").split("/")[-1] if "ashby" in href.lower() else ""


def _decode_rsc_string(value: str) -> str:
    try:
        return bytes(value, "utf-8").decode("unicode_escape")
    except UnicodeDecodeError:
        return bytes(value.rstrip("\\"), "utf-8").decode("unicode_escape", errors="ignore")


def _text_has_any(text: str, terms: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(term.lower() in lowered for term in terms)


def _xml_text(element: ET.Element) -> str:
    return clean_text(" ".join(text for text in element.itertext() if text))


def _title_before_location(text: str) -> str:
    markers = (
        " Multiple Locations ",
        " Remote ",
        " EMEA ",
        " APAC ",
        " AMER ",
        " India ",
        " Europe ",
        " South Africa ",
    )
    for marker in markers:
        if marker in text:
            return clean_text(text.split(marker, 1)[0])
    return clean_text(text.replace(" Apply for position", ""))


def _location_from_text(text: str, default_location: str) -> str:
    for marker in ("Multiple Locations", "Remote", "EMEA", "APAC", "AMER", "India", "Europe", "South Africa"):
        if marker in text:
            return marker
    return default_location


def _team_from_text(text: str) -> str:
    for team in ("Engineering", "Product", "Data", "Infrastructure", "Platform", "Support", "Security"):
        if team.lower() in text.lower():
            return team
    return ""



class GithubAdapter(StatusOnlyOfficialAdapter):
    company = "github"
    start_url = "https://example.com/careers"
    reason = "Added to Watchlist pending custom integration."
