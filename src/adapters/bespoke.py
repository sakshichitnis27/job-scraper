from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any, ClassVar
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from src.adapters.base import BaseAdapter
from src.models import JobRecord
from src.utils.dates import parse_posted_at
from src.utils.text import clean_text, html_to_text


def parse_bespoke_jobs(html: str, start_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    jobs: list[dict[str, str]] = []
    links = soup.find_all("a", href=True)
    for a in links:
        href = a["href"]
        text = clean_text(a.get_text())
        if ("job" in href.lower() or "role" in href.lower() or "career" in href.lower()) and len(text) > 5:
            url = urljoin(start_url, href)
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



def _atlassian_location(locations: Any) -> str:
    if not isinstance(locations, list):
        return ""
    cleaned: list[str] = []
    for location in locations:
        text = clean_text(location)
        if not text:
            continue
        parts = [clean_text(part) for part in text.split(" - ") if clean_text(part)]
        if len(parts) >= 2 and parts[0].lower() == "remote":
            text = "Remote"
        elif len(parts) >= 2:
            text = ", ".join(dict.fromkeys(parts[1:]))
        if text and text not in cleaned:
            cleaned.append(text)
    return "; ".join(cleaned)


def parse_atlassian_jobs(payload: Any) -> list[dict[str, str]]:
    if not isinstance(payload, list):
        return []
    jobs: list[dict[str, str]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        job_id = clean_text(item.get("id"))
        title = clean_text(item.get("title"))
        if not job_id or not title:
            continue
        portal = item.get("portalJobPost") if isinstance(item.get("portalJobPost"), dict) else {}
        location = _atlassian_location(item.get("locations"))
        description = html_to_text(
            " ".join(
                str(part or "")
                for part in [item.get("overview"), item.get("responsibilities"), item.get("qualifications")]
            )
        )
        remote_type = "remote" if "remote" in location.lower() else ""
        source_url = f"https://www.atlassian.com/company/careers/details/{job_id}"
        jobs.append({
            "job_id": job_id,
            "title": title,
            "team": clean_text(item.get("category")),
            "location": location,
            "remote_type": remote_type,
            "employment_type": clean_text(item.get("type")),
            "description_text": description,
            "source_url": source_url,
            "apply_url": clean_text(item.get("applyUrl") or portal.get("portalUrl") or source_url),
            "posted_at": clean_text(portal.get("updatedDate")),
        })
    jobs.sort(
        key=lambda job: parse_posted_at(job.get("posted_at", "")) or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    return jobs


def _react_router_stream_values(html: str) -> list[Any]:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script"):
        text = script.get_text()
        if "window.__reactRouterContext.streamController.enqueue" not in text:
            continue
        match = re.search(r"enqueue\((.*)\);?$", text, re.S)
        if not match:
            continue
        try:
            return json.loads(json.loads(match.group(1)))
        except (TypeError, json.JSONDecodeError):
            continue
    return []


def _serialized_key(values: list[Any], key: str) -> str:
    if key.startswith("_") and key[1:].isdigit():
        value = values[int(key[1:])]
        return str(value)
    return key


def _serialized_value(values: list[Any], ref: Any) -> Any:
    if isinstance(ref, int):
        if ref >= 0:
            return values[ref]
        return None
    return ref


def _serialized_get(values: list[Any], obj_ref: Any, field: str) -> Any:
    obj = _serialized_value(values, obj_ref)
    if not isinstance(obj, dict):
        return None
    for key, value in obj.items():
        if _serialized_key(values, str(key)) == field:
            return value
    return None


def _serialized_scalar(values: list[Any], ref: Any) -> str:
    value = _serialized_value(values, ref)
    if value is None or isinstance(value, (dict, list)):
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return clean_text(str(value))


def _shopify_slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def parse_shopify_jobs(html: str, start_url: str) -> list[dict[str, str]]:
    values = _react_router_stream_values(html)
    if not values:
        return []
    loader_ref = _serialized_get(values, values[0], "loaderData")
    careers_ref = _serialized_get(values, loader_ref, "($locale)/careers")
    posting_refs = _serialized_value(values, _serialized_get(values, careers_ref, "jobPostingsWithJobs"))
    if not isinstance(posting_refs, list):
        return []

    jobs: list[dict[str, str]] = []
    for wrapper_ref in posting_refs:
        posting_ref = _serialized_get(values, wrapper_ref, "jobPosting")
        listed = _serialized_value(values, _serialized_get(values, posting_ref, "isListed"))
        if listed is False:
            continue
        title = _serialized_scalar(values, _serialized_get(values, posting_ref, "title"))
        posting_id = _serialized_scalar(values, _serialized_get(values, posting_ref, "id"))
        if not title or not posting_id or "talent community" in title.lower():
            continue
        team = _serialized_scalar(values, _serialized_get(values, posting_ref, "teamName"))
        department = _serialized_scalar(values, _serialized_get(values, posting_ref, "departmentName"))
        location = _serialized_scalar(values, _serialized_get(values, posting_ref, "locationExternalName"))
        if not location:
            location = _serialized_scalar(values, _serialized_get(values, posting_ref, "locationName"))
        workplace = _serialized_scalar(values, _serialized_get(values, posting_ref, "workplaceType"))
        employment_type = _serialized_scalar(values, _serialized_get(values, posting_ref, "employmentType"))
        published = _serialized_scalar(values, _serialized_get(values, posting_ref, "publishedDate"))
        updated = _serialized_scalar(values, _serialized_get(values, posting_ref, "updatedAt"))
        slug = _shopify_slug(title)
        source_url = f"https://www.shopify.com/careers/{slug}_{posting_id}" if slug else start_url
        apply_url = _serialized_scalar(values, _serialized_get(values, posting_ref, "applyLink"))
        if not apply_url:
            apply_url = _serialized_scalar(values, _serialized_get(values, posting_ref, "externalLink"))
        jobs.append({
            "job_id": posting_id,
            "title": title,
            "team": team or department,
            "location": location,
            "remote_type": workplace.lower(),
            "employment_type": employment_type,
            "description_text": clean_text(" ".join(part for part in [title, team, department, location, workplace] if part)),
            "source_url": source_url,
            "apply_url": apply_url or source_url,
            "posted_at": published or updated,
        })
    jobs.sort(key=lambda job: job.get("posted_at", ""), reverse=True)
    return jobs


def _is_recent_for_settings(posted_at: str, max_age_days: int, max_age_hours: int | None) -> bool:
    parsed = parse_posted_at(posted_at)
    if parsed is None:
        return False
    now = datetime.now(timezone.utc)
    if max_age_hours is not None:
        cutoff = now - timedelta(hours=max_age_hours)
    else:
        cutoff = now - timedelta(days=max_age_days)
    return parsed >= cutoff


def _shopify_detail_posting_ref(values: list[Any]) -> Any:
    if not values:
        return None
    loader_ref = _serialized_get(values, values[0], "loaderData")
    loader = _serialized_value(values, loader_ref)
    if not isinstance(loader, dict):
        return None
    for route_ref in loader.values():
        posting_ref = _serialized_get(values, route_ref, "jobPosting")
        if posting_ref is not None:
            return posting_ref
    return None


def parse_shopify_job_detail(html: str, fallback: dict[str, str]) -> dict[str, str]:
    values = _react_router_stream_values(html)
    posting_ref = _shopify_detail_posting_ref(values)
    if posting_ref is None:
        return fallback
    fields = dict(fallback)
    title = _serialized_scalar(values, _serialized_get(values, posting_ref, "title"))
    if title:
        fields["title"] = title
    team = _serialized_scalar(values, _serialized_get(values, posting_ref, "teamName"))
    department = _serialized_scalar(values, _serialized_get(values, posting_ref, "departmentName"))
    if team or department:
        fields["team"] = team or department
    location = _serialized_scalar(values, _serialized_get(values, posting_ref, "locationExternalName"))
    if not location:
        location = _serialized_scalar(values, _serialized_get(values, posting_ref, "locationName"))
    if location:
        fields["location"] = location
    workplace = _serialized_scalar(values, _serialized_get(values, posting_ref, "workplaceType"))
    if workplace:
        fields["remote_type"] = workplace.lower()
    employment_type = _serialized_scalar(values, _serialized_get(values, posting_ref, "employmentType"))
    if employment_type:
        fields["employment_type"] = employment_type
    published = _serialized_scalar(values, _serialized_get(values, posting_ref, "publishedDate"))
    updated = _serialized_scalar(values, _serialized_get(values, posting_ref, "updatedAt"))
    if published or updated:
        fields["posted_at"] = published or updated
    description = _serialized_scalar(values, _serialized_get(values, posting_ref, "descriptionPlain"))
    if not description:
        description_html = _serialized_scalar(values, _serialized_get(values, posting_ref, "descriptionHtml"))
        description = _clean_html_fragment(description_html)
    if description:
        fields["description_text"] = description
    return fields


def _iter_json_objects(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _iter_json_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from _iter_json_objects(child)


def _clean_html_fragment(value: Any) -> str:
    return clean_text(BeautifulSoup(str(value or ""), "html.parser").get_text(" ", strip=True))


def _extract_jobposting_json_ld(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        for item in _iter_json_objects(data):
            kind = item.get("@type")
            kinds = kind if isinstance(kind, list) else [kind]
            if any(str(candidate).lower() == "jobposting" for candidate in kinds):
                return item
    return {}


def _jobposting_location(posting: dict[str, Any], fallback: str) -> str:
    locations = posting.get("jobLocation") or []
    if isinstance(locations, dict):
        locations = [locations]
    values: list[str] = []
    for location in locations:
        if not isinstance(location, dict):
            continue
        address = location.get("address") or {}
        if not isinstance(address, dict):
            continue
        parts = [
            address.get("addressLocality"),
            address.get("addressRegion"),
            address.get("addressCountry"),
        ]
        text = clean_text(", ".join(str(part) for part in parts if part and part != "UNAVAILABLE"))
        if text:
            values.append(text)
    return "; ".join(values) or fallback


def parse_github_job_cards(html: str, start_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    jobs: list[dict[str, str]] = []
    seen: set[str] = set()
    for panel in soup.select("mat-expansion-panel.search-result-item"):
        link = panel.select_one("a.job-title-link[href]")
        if not link:
            continue
        title = clean_text(link.get_text(" ", strip=True))
        href = str(link.get("href") or "")
        source_url = urljoin(start_url, href)
        if not title or source_url in seen:
            continue
        seen.add(source_url)
        req_id = ""
        req_el = panel.select_one(".req-id span")
        if req_el:
            req_id = clean_text(req_el.get_text(" ", strip=True))
        if not req_id:
            match = re.search(r"/jobs/(\d+)", href)
            req_id = match.group(1) if match else href
        location_el = panel.select_one("span.label-value.location")
        team_el = panel.select_one("span.categories.label-value")
        apply_el = panel.select_one("a.apply-button[href]")
        remote_type = "remote" if panel.select_one(".telecommute") else ""
        jobs.append({
            "job_id": req_id,
            "title": title,
            "team": clean_text(team_el.get_text(" ", strip=True)) if team_el else "",
            "location": clean_text(location_el.get_text(" ", strip=True)) if location_el else "",
            "remote_type": remote_type,
            "employment_type": "",
            "description_text": "",
            "source_url": source_url,
            "apply_url": urljoin(start_url, str(apply_el.get("href"))) if apply_el else source_url,
            "posted_at": "",
        })
    return jobs


def parse_github_job_detail(html: str, fallback: dict[str, str]) -> dict[str, str]:
    posting = _extract_jobposting_json_ld(html)
    if not posting:
        return fallback
    fields = dict(fallback)
    fields["title"] = clean_text(str(posting.get("title") or fields["title"]))
    fields["location"] = _jobposting_location(posting, fields.get("location", ""))
    fields["employment_type"] = clean_text(str(posting.get("employmentType") or fields.get("employment_type", "")))
    fields["description_text"] = _clean_html_fragment(posting.get("description")) or fields.get("description_text", "")
    fields["posted_at"] = clean_text(str(posting.get("datePosted") or fields.get("posted_at", "")))
    return fields


def blocked_page_reason(company: str, html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    page_text = clean_text(soup.get_text(" ", strip=True))[:2000]
    marker = f"{title} {page_text} {html[:3000]}".lower()
    if "cloudflare" in marker and ("access denied" in marker or "rate limited" in marker or "error 1015" in marker):
        return "Cloudflare access denied/rate limited the careers page"
    if company == "atlassian" and "atlassian.com/404" in marker:
        return "configured Atlassian careers URL returned a 404 page"
    return ""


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
                jobs.append(self.make_job(raw={"url": fields.get("source_url")}, **fields))
            return jobs
        except Exception as e:
            self.save_raw("error", {"error": str(e)}, "json")
            raise

def make_bespoke_adapter(company: str, start_url: str) -> type[BespokeAdapter]:
    class_name = "".join(part.capitalize() for part in company.split("-")) + "Adapter"
    return type(
        class_name,
        (BespokeAdapter,),
        {
            "company": company,
            "start_url": start_url,
        },
    )

BESPOKE_SOURCES = {
    "byborgenterprises": "https://www.byborgenterprises.com/career/",
    "epilot": "https://www.epilot.cloud/en/company/careers",
    "eurowings": "https://www.eurowings.com/careers",
    "exness": "https://exness-careers.com/",
    "freeletics": "https://www.freeletics.com/en/corporate/careers/",
    "grape": "https://careers.grape.com/",
    "hellobetter": "https://hellobetter.de/en/career/",
    "iceye": "https://www.iceye.com/careers",
    "iointeractive": "https://ioi.dk/careers",
    "limehome": "https://career.limehome.de/",
    "moneyforward": "https://recruit.moneyforward.com/en",
    "nimble": "https://www.nimble.com/company/careers/",
    "novonordisk": "https://www.novonordisk.com/careers.html",
    "oxa": "https://oxa.tech/careers/",
    "splashdamage": "https://careers.splashdamage.com/",
    "stockly": "https://www.welcometothejungle.com/en/companies/stockly/jobs",
    "sybo": "https://sybogames.com/careers/",
    "topic": "https://workatht.com/",
    "volvocars": "https://jobs.volvocars.com/",
    "doist": "https://doist.com/careers",
    "hubspot": "https://www.hubspot.com/careers",
    "yelp": "https://www.yelp.careers/",
    "shopify": "https://www.shopify.com/careers/search",
    "atlassian": "https://www.atlassian.com/company/careers/all-jobs",
    "github": "https://github.careers/jobs",
    "wellfound": "https://wellfound.com/jobs"
}


class AtlassianCareersAdapter(BaseAdapter):
    company = "atlassian"
    start_url = "https://www.atlassian.com/endpoint/careers/listings"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        payload = self.context.client.get_json(self.start_url)
        self.save_raw("jobs", payload, "json")
        return [
            self.make_job(raw=fields, **fields)
            for fields in parse_atlassian_jobs(payload)[: self.cap(max_jobs)]
        ]


class PlaywrightAdapter(BaseAdapter):
    company = "placeholder"
    start_url = "placeholder"

    def parse_rendered_jobs(self, html: str, max_jobs: int | None = None) -> list[JobRecord]:
        parsed = parse_bespoke_jobs(html, self.start_url)
        jobs = []
        for fields in parsed:
            if len(jobs) >= self.cap(max_jobs):
                break
            jobs.append(self.make_job(raw={"url": fields.get("source_url")}, **fields))
        return jobs

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.save_raw("error", {"error": "playwright not installed"}, "json")
            return []

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36")
                page.goto(self.start_url, timeout=60000, wait_until="load")

                # Small wait to ensure React finishes rendering
                page.wait_for_timeout(3000)

                html = page.content()
                browser.close()

            self.save_raw("homepage", html, "html")

            blocked_reason = blocked_page_reason(self.company, html)
            if blocked_reason:
                raise RuntimeError(blocked_reason)

            return self.parse_rendered_jobs(html, max_jobs=max_jobs)
        except Exception as e:
            self.save_raw("error", {"error": str(e)}, "json")
            raise


class ShopifyCareersAdapter(PlaywrightAdapter):
    company = "shopify"
    start_url = BESPOKE_SOURCES["shopify"]

    def parse_rendered_jobs(self, html: str, max_jobs: int | None = None) -> list[JobRecord]:
        parsed = parse_shopify_jobs(html, self.start_url)
        jobs = []
        for fields in parsed:
            if len(jobs) >= self.cap(max_jobs):
                break
            raw = dict(fields)
            if _is_recent_for_settings(
                fields.get("posted_at", ""),
                self.context.settings.max_job_age_days,
                self.context.settings.max_job_age_hours,
            ):
                try:
                    detail_html = self.context.client.get_text(fields["source_url"])
                    fields = parse_shopify_job_detail(detail_html, fields)
                    raw["detail_enriched"] = True
                except Exception as exc:
                    raw["detail_error"] = repr(exc)
            jobs.append(self.make_job(raw=raw, **fields))
        return jobs


class GitHubCareersAdapter(PlaywrightAdapter):
    company = "github"
    start_url = "https://github.careers/careers-home/jobs?sortBy=posted_date"

    def parse_rendered_jobs(self, html: str, max_jobs: int | None = None) -> list[JobRecord]:
        cards = parse_github_job_cards(html, self.start_url)
        jobs = []
        for fields in cards:
            if len(jobs) >= self.cap(max_jobs):
                break
            raw = {"url": fields.get("source_url")}
            try:
                detail_html = self.context.client.get_text(fields["source_url"])
                fields = parse_github_job_detail(detail_html, fields)
                raw["posted_at"] = fields.get("posted_at")
            except Exception as exc:
                raw["detail_error"] = repr(exc)
            jobs.append(self.make_job(raw=raw, **fields))
        return jobs


def make_playwright_adapter(company: str, start_url: str) -> type[PlaywrightAdapter]:
    class_name = "".join(part.capitalize() for part in company.split("-")) + "PlaywrightAdapter"
    return type(
        class_name,
        (PlaywrightAdapter,),
        {
            "company": company,
            "start_url": start_url,
        },
    )


class OdooAdapter(BaseAdapter):
    company = "odoo"
    start_url = "https://www.odoo.com/jobs"

    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        try:
            html = self.context.client.get_text(self.start_url)
            self.save_raw("homepage", html, "html")
            soup = BeautifulSoup(html, "html.parser")
            
            jobs = []
            for a in soup.find_all("a", href=re.compile(r"^/jobs/[a-zA-Z0-9-]+-[0-9]+$")):
                title_elem = a.find(["h3", "h4", "h5", "span"])
                if not title_elem:
                    continue
                title = title_elem.get_text(strip=True)
                if not title:
                    continue
                    
                url = urljoin(self.start_url, a["href"])
                
                # Extract location if possible
                container = a.find_parent("div", class_=re.compile(r"col|row|card|mb"))
                location = ""
                if container:
                    loc_elem = container.find(string=re.compile(r"Gandhinagar|Dubai|Brussels|Louvain|San Francisco|New York|Buffalo"))
                    if loc_elem:
                        location = loc_elem.strip()
                        
                job = self.make_job(
                    raw={"href": a["href"]},
                    job_id=a["href"],
                    title=title,
                    team="",
                    location=location,
                    remote_type="",
                    employment_type="",
                    description_text="Odoo custom scraper.",
                    source_url=url,
                    apply_url=url,
                    posted_at=""
                )
                jobs.append(job)
                if len(jobs) >= self.cap(max_jobs):
                    break
                    
            return jobs
        except Exception as e:
            self.save_raw("error", {"error": str(e)}, "json")
            return []

BESPOKE_ADAPTERS: dict[str, type[BaseAdapter]] = {
    company: make_bespoke_adapter(company, start_url)
    for company, start_url in BESPOKE_SOURCES.items()
}
BESPOKE_ADAPTERS["odoo"] = OdooAdapter
BESPOKE_ADAPTERS["shopify"] = ShopifyCareersAdapter
BESPOKE_ADAPTERS["atlassian"] = AtlassianCareersAdapter
BESPOKE_ADAPTERS["github"] = GitHubCareersAdapter
BESPOKE_ADAPTERS["wellfound"] = make_playwright_adapter("wellfound", BESPOKE_SOURCES["wellfound"])
