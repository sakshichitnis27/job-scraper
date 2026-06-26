from __future__ import annotations

import hashlib
import json
import re
from html import unescape
from typing import Any, Iterable

from bs4 import BeautifulSoup


COUNTRY_HINTS = {
    "united states": "United States",
    "usa": "United States",
    "us": "United States",
    "india": "India",
    "canada": "Canada",
    "united kingdom": "United Kingdom",
    "uk": "United Kingdom",
    "germany": "Germany",
    "france": "France",
    "spain": "Spain",
    "netherlands": "Netherlands",
    "sweden": "Sweden",
    "estonia": "Estonia",
    "romania": "Romania",
    "poland": "Poland",
    "ireland": "Ireland",
    "austria": "Austria",
    "switzerland": "Switzerland",
    "czech republic": "Czech Republic",
    "czechia": "Czech Republic",
    "denmark": "Denmark",
    "finland": "Finland",
    "italy": "Italy",
    "luxembourg": "Luxembourg",
    "norway": "Norway",
    "portugal": "Portugal",
    "australia": "Australia",
    "japan": "Japan",
    "singapore": "Singapore",
    "worldwide": "Worldwide",
    "remote": "Remote",
}


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    text = unescape(str(value)).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def html_to_text(html: Any) -> str:
    if html is None:
        return ""
    soup = BeautifulSoup(str(html), "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return clean_text(soup.get_text(" "))


def stable_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def join_values(values: Any) -> str:
    if values is None:
        return ""
    if isinstance(values, str):
        return clean_text(values)
    if isinstance(values, dict):
        preferred = values.get("name") or values.get("displayName") or values.get("city")
        if preferred:
            return clean_text(preferred)
        return clean_text(" ".join(str(v) for v in values.values() if v))
    if isinstance(values, Iterable):
        parts = [join_values(item) for item in values]
        return "; ".join(part for part in parts if part)
    return clean_text(values)


def extract_country(location: str) -> str:
    normalized = clean_text(location).lower()
    for needle, country in COUNTRY_HINTS.items():
        if re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", normalized):
            return country
    if "," in location:
        return clean_text(location.split(",")[-1])
    return ""


def absolute_url(base: str, href: str) -> str:
    from urllib.parse import urljoin

    return urljoin(base, href or "")


def raw_field(value: Any) -> Any:
    if isinstance(value, dict):
        if "raw" in value:
            return value.get("raw")
        if "snippet" in value:
            return value.get("snippet")
    return value
