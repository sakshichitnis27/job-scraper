from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from src.adapters.base import AdapterContext
from src.config import COMPANIES, Settings
from src.main import ADAPTERS
from src.scoring import score_job
from src.storage import LocalStorage, utc_timestamp
from src.utils.dates import filter_recent_jobs
from src.utils.http import PoliteHttpClient, RobotsDeniedError


@dataclass(frozen=True)
class SmokeResult:
    company: str
    scraped: int
    eligible: int
    old_excluded: int = 0
    unknown_date_excluded: int = 0
    sample_title: str = ""
    sample_url: str = ""
    error: str = ""

    @property
    def status(self) -> str:
        if self.error:
            return "error"
        if self.eligible > 0:
            return "ok"
        if self.scraped > 0:
            return "stale"
        return "zero"


def select_companies(values: list[str] | None) -> list[str]:
    if not values or "all" in values:
        return list(COMPANIES)
    return values


def run_smoke(
    settings: Settings,
    companies: list[str] | None = None,
    max_jobs: int = 1,
    max_pages: int = 1,
    max_age_days: int = 365,
    include_unknown_posted_at: bool = True,
) -> tuple[list[SmokeResult], Path]:
    storage = LocalStorage(settings.root_dir)
    client = PoliteHttpClient(
        user_agent=settings.user_agent,
        delay_seconds=settings.delay_seconds,
        timeout_seconds=settings.timeout_seconds,
        respect_robots=settings.respect_robots,
    )
    context = AdapterContext(client=client, storage=storage, settings=settings)
    results: list[SmokeResult] = []
    timestamp = utc_timestamp()
    try:
        for company in select_companies(companies):
            adapter_class = ADAPTERS[company]
            adapter = adapter_class(context)
            try:
                raw_jobs = adapter.fetch_jobs(max_jobs=max_jobs, max_pages=max_pages)
                scored = [score_job(job) for job in raw_jobs]
                fresh_result = filter_recent_jobs(
                    scored,
                    max_age_days=max_age_days,
                    include_unknown_posted_at=include_unknown_posted_at,
                )
                storage.save_adapter_sample(company, fresh_result.jobs[:1], timestamp)
                sample = fresh_result.jobs[0] if fresh_result.jobs else None
                results.append(
                    SmokeResult(
                        company=company,
                        scraped=len(scored),
                        eligible=len(fresh_result.jobs),
                        old_excluded=fresh_result.old_count,
                        unknown_date_excluded=0 if include_unknown_posted_at else fresh_result.unknown_count,
                        sample_title=sample.title if sample else "",
                        sample_url=sample.apply_url or sample.source_url if sample else "",
                    )
                )
            except RobotsDeniedError as exc:
                storage.save_raw(company, "smoke_robots_denied", {"error": str(exc)})
                results.append(SmokeResult(company=company, scraped=0, eligible=0, error=str(exc)))
            except Exception as exc:
                logging.exception("Smoke adapter failed: %s", company)
                storage.save_raw(company, "smoke_error", {"error": repr(exc)})
                results.append(SmokeResult(company=company, scraped=0, eligible=0, error=repr(exc)))
    finally:
        client.close()

    report = build_smoke_report(
        results,
        max_jobs=max_jobs,
        max_pages=max_pages,
        max_age_days=max_age_days,
        include_unknown_posted_at=include_unknown_posted_at,
        respect_robots=settings.respect_robots,
    )
    return results, save_smoke_report(settings.root_dir, timestamp, report)


def build_smoke_report(
    results: list[SmokeResult],
    max_jobs: int,
    max_pages: int,
    max_age_days: int,
    include_unknown_posted_at: bool,
    respect_robots: bool,
) -> str:
    ok_count = sum(result.status == "ok" for result in results)
    lines = [
        "# Live Source Smoke Report",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        f"Sources checked: {len(results)}",
        f"OK sources: {ok_count}",
        f"Max jobs fetched per source: {max_jobs}",
        f"Max pages per source: {max_pages}",
        f"Freshness window: {max_age_days} day(s)",
        f"Unknown posted dates included: {include_unknown_posted_at}",
        f"Respect robots.txt: {respect_robots}",
        "",
        "| Company | Status | Scraped | Eligible | Old excluded | Unknown-date excluded | Sample | Error |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for result in results:
        sample = _markdown_link(result.sample_title, result.sample_url) if result.sample_title else ""
        lines.append(
            "| {company} | {status} | {scraped} | {eligible} | {old} | {unknown} | {sample} | {error} |".format(
                company=result.company,
                status=result.status,
                scraped=result.scraped,
                eligible=result.eligible,
                old=result.old_excluded,
                unknown=result.unknown_date_excluded,
                sample=_escape_table_cell(sample),
                error=_escape_table_cell(result.error),
            )
        )
    return "\n".join(lines)


def save_smoke_report(root_dir: Path, timestamp: str, report: str) -> Path:
    reports_dir = root_dir / "artifacts" / "smoke_reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / "latest.md"
    path.write_text(report, encoding="utf-8")
    return path


def _markdown_link(label: str, url: str) -> str:
    if not url:
        return label
    return f"[{label}]({url})"


def _escape_table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a live smoke check over configured job sources.")
    parser.add_argument("--company", action="append", choices=("all", *ADAPTERS), help="Company to run. Repeatable.")
    parser.add_argument(
        "--max-jobs",
        type=int,
        default=10,
        help="Max jobs to fetch while looking for one eligible sample per source.",
    )
    parser.add_argument("--max-pages", type=int, default=1, help="Max pages per source.")
    parser.add_argument("--max-age-days", type=int, default=365, help="Accept jobs posted within this many days.")
    parser.add_argument(
        "--exclude-unknown-posted-at",
        action="store_true",
        help="Treat jobs without a posted date as ineligible.",
    )
    parser.add_argument(
        "--ignore-robots",
        action="store_true",
        help="Disable robots.txt checks for this explicit smoke run.",
    )
    parser.add_argument(
        "--fail-on-missing",
        action="store_true",
        help="Exit non-zero if any selected source returns no eligible job or errors.",
    )
    parser.add_argument("--log-level", default="WARNING", help="Python log level.")
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO))
    settings = Settings.from_env()
    overrides = {"telegram_enabled": False}
    if args.ignore_robots:
        overrides["respect_robots"] = False
    settings = replace(settings, **overrides)
    results, report_path = run_smoke(
        settings=settings,
        companies=select_companies(args.company),
        max_jobs=args.max_jobs,
        max_pages=args.max_pages,
        max_age_days=args.max_age_days,
        include_unknown_posted_at=not args.exclude_unknown_posted_at,
    )
    ok_count = sum(result.status == "ok" for result in results)
    print(f"smoke_ok={ok_count} smoke_total={len(results)} report_path={report_path}")
    if args.fail_on_missing and ok_count != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
