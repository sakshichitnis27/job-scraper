from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


logger = logging.getLogger(__name__)


class RobotsDeniedError(RuntimeError):
    pass


@dataclass
class PoliteHttpClient:
    user_agent: str
    delay_seconds: float = 1.0
    timeout_seconds: float = 30.0
    respect_robots: bool = True
    _client: httpx.Client = field(init=False)
    _last_request_by_host: dict[str, float] = field(default_factory=dict, init=False)
    _robots_by_origin: dict[str, RobotFileParser | None] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        self._client = httpx.Client(
            timeout=self.timeout_seconds,
            follow_redirects=True,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
            },
        )

    def close(self) -> None:
        self._client.close()

    def _origin(self, url: str) -> str:
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"

    def _host(self, url: str) -> str:
        return urlparse(url).netloc

    def _wait_for_host(self, url: str) -> None:
        host = self._host(url)
        last = self._last_request_by_host.get(host)
        if last is not None:
            elapsed = time.monotonic() - last
            if elapsed < self.delay_seconds:
                time.sleep(self.delay_seconds - elapsed)
        self._last_request_by_host[host] = time.monotonic()

    def _robot_parser(self, url: str) -> RobotFileParser | None:
        origin = self._origin(url)
        if origin in self._robots_by_origin:
            return self._robots_by_origin[origin]
        parser = RobotFileParser()
        parser.set_url(f"{origin}/robots.txt")
        try:
            response = self._client.get(f"{origin}/robots.txt")
            if response.status_code >= 400:
                self._robots_by_origin[origin] = None
                return None
            parser.parse(response.text.splitlines())
            self._robots_by_origin[origin] = parser
            return parser
        except httpx.HTTPError as exc:
            logger.warning("Could not fetch robots.txt for %s: %s", origin, exc)
            self._robots_by_origin[origin] = None
            return None

    def _check_robots(self, url: str) -> None:
        if not self.respect_robots:
            return
        parser = self._robot_parser(url)
        if parser is not None and not parser.can_fetch(self.user_agent, url):
            raise RobotsDeniedError(f"robots.txt disallows {url}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        reraise=True,
    )
    def _send(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        self._check_robots(url)
        self._wait_for_host(url)
        response = self._client.request(method, url, **kwargs)
        response.raise_for_status()
        return response

    def get_text(self, url: str, **kwargs: Any) -> str:
        return self._send("GET", url, **kwargs).text

    def get_json(self, url: str, **kwargs: Any) -> Any:
        return self._send("GET", url, **kwargs).json()

    def post_json(self, url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> Any:
        request_headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if headers:
            request_headers.update(headers)
        return self._send("POST", url, json=payload, headers=request_headers).json()

    def post_form_text(self, url: str, data: dict[str, Any], headers: dict[str, str] | None = None) -> str:
        request_headers = {"Accept": "text/plain,application/json;q=0.9,*/*;q=0.8"}
        if headers:
            request_headers.update(headers)
        return self._send("POST", url, data=data, headers=request_headers).text

    def cookie_value(self, name: str) -> str:
        value = self._client.cookies.get(name)
        return value or ""
