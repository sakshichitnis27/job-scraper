from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass, replace
from datetime import datetime, timezone

from dotenv import load_dotenv

from src.adapters.airbnb import AirbnbAdapter
from src.adapters.amazon import AmazonEuropeAdapter
from src.adapters.apple import AppleAdapter
from src.adapters.ashby import ASHBY_ADAPTERS
from src.adapters.workday import WORKDAY_ADAPTERS
from src.adapters.automattic import AutomatticAdapter
from src.adapters.base import AdapterContext, BaseAdapter
from src.adapters.bespoke import BESPOKE_ADAPTERS
from src.adapters.booking import BookingAdapter
from src.adapters.canonical import CanonicalAdapter
from src.adapters.elastic import ElasticAdapter
from src.adapters.greenhouse import GREENHOUSE_ADAPTERS
from src.adapters.gitlab import GitLabAdapter
from src.adapters.job_portals import (
    ArbeitnowAdapter,
    HimalayasAdapter,
    RemoteOkAdapter,
    RemotiveAdapter,
    WeWorkRemotelyAdapter,
)
from src.adapters.lever import LEVER_ADAPTERS
from src.adapters.microsoft import MicrosoftAdapter
from src.adapters.nvidia import NvidiaAdapter
from src.adapters.official_pages import (

    BoltEstoniaAdapter,
    CriteoFranceAdapter,
    DeelRemoteAdapter,
    DuckDuckGoAdapter,
    PersonioGermanyAdapter,
    SapGermanyAdapter,
    SnowflakeAdapter,
    SupabaseRemoteAdapter,
    VenmoAdapter,
    ZalandoGermanyAdapter,
)
from src.adapters.percona import PerconaAdapter
from src.adapters.smartrecruiters import SMARTRECRUITERS_ADAPTERS
from src.adapters.yahoo import YahooAdapter
from src.config import COMPANIES, ConfigurationError, Settings
from src.notifications import TelegramResult, build_telegram_message, send_telegram_message
from src.scoring import score_job
from src.storage import LocalStorage, dedupe_jobs, utc_timestamp
from src.utils.dates import filter_recent_jobs
from src.utils.http import PoliteHttpClient, RobotsDeniedError

try:
    from rich.console import Console
    from rich.table import Table
except Exception:
    Console = None
    Table = None


ADAPTERS: dict[str, type[BaseAdapter]] = {

    "apple": AppleAdapter,
    "microsoft": MicrosoftAdapter,
    "nvidia": NvidiaAdapter,
    "amazon_eu": AmazonEuropeAdapter,
    "sap": SapGermanyAdapter,
    "zalando": ZalandoGermanyAdapter,
    "booking": BookingAdapter,
    "personio": PersonioGermanyAdapter,
    "bolt": BoltEstoniaAdapter,
    "deel": DeelRemoteAdapter,
    "supabase": SupabaseRemoteAdapter,
    "criteo": CriteoFranceAdapter,
    "percona": PerconaAdapter,
    "snowflake": SnowflakeAdapter,
    "duckduckgo": DuckDuckGoAdapter,
    "venmo": VenmoAdapter,
    "yahoo": YahooAdapter,
    "remoteok": RemoteOkAdapter,
    "remotive": RemotiveAdapter,
    "arbeitnow": ArbeitnowAdapter,
    "weworkremotely": WeWorkRemotelyAdapter,
    "himalayas": HimalayasAdapter,
    "airbnb": AirbnbAdapter,
    "gitlab": GitLabAdapter,
    "automattic": AutomatticAdapter,
    "canonical": CanonicalAdapter,
    "elastic": ElasticAdapter,
    **BESPOKE_ADAPTERS,
    **ASHBY_ADAPTERS,
    **LEVER_ADAPTERS,
    **SMARTRECRUITERS_ADAPTERS,
    **WORKDAY_ADAPTERS,
    **GREENHOUSE_ADAPTERS,
}


@dataclass
class CompanyRun:
    company: str
    scraped: int
    fresh: int
    matched: int
    old_excluded: int = 0
    unknown_date_excluded: int = 0
    error: str = ""


def _select_companies(values: list[str] | None) -> list[str]:
    if not values or "all" in values:
        return list(COMPANIES)
    return values


def run_once(
    settings: Settings,
    companies: list[str] | None = None,
    max_jobs: int | None = None,
    max_pages: int | None = None,
) -> tuple[list[CompanyRun], dict[str, str], TelegramResult]:
    storage = LocalStorage(settings.root_dir)
    client = PoliteHttpClient(
        user_agent=settings.user_agent,
        delay_seconds=settings.delay_seconds,
        timeout_seconds=settings.timeout_seconds,
        respect_robots=settings.respect_robots,
    )
    context = AdapterContext(client=client, storage=storage, settings=settings)
    timestamp = utc_timestamp()
    all_jobs = []
    runs: list[CompanyRun] = []
    try:
        for company in _select_companies(companies):
            adapter_class = ADAPTERS[company]
            adapter = adapter_class(context)
            try:
                raw_jobs = adapter.fetch_jobs(max_jobs=max_jobs, max_pages=max_pages)
                scored = [score_job(job) for job in raw_jobs]
                fresh_result = filter_recent_jobs(
                    scored,
                    max_age_days=settings.max_job_age_days,
                    include_unknown_posted_at=settings.include_unknown_posted_at,
                    max_age_hours=settings.max_job_age_hours,
                )
                storage.save_adapter_sample(company, fresh_result.jobs, timestamp)
                all_jobs.extend(fresh_result.jobs)
                runs.append(
                    CompanyRun(
                        company=company,
                        scraped=len(scored),
                        fresh=len(fresh_result.jobs),
                        matched=sum(job.matched for job in fresh_result.jobs),
                        old_excluded=fresh_result.old_count,
                        unknown_date_excluded=(
                            0 if settings.include_unknown_posted_at else fresh_result.unknown_count
                        ),
                    )
                )
            except RobotsDeniedError as exc:
                storage.save_raw(company, "robots_denied", {"error": str(exc)})
                runs.append(CompanyRun(company=company, scraped=0, fresh=0, matched=0, error=str(exc)))
            except Exception as exc:
                logging.exception("Adapter failed: %s", company)
                storage.save_raw(company, "error", {"error": repr(exc)})
                runs.append(CompanyRun(company=company, scraped=0, fresh=0, matched=0, error=repr(exc)))
    finally:
        client.close()

    deduped = dedupe_jobs(all_jobs)
    matched = [job for job in deduped if job.matched]
    normalized_path = storage.save_normalized(deduped, timestamp)
    matched_paths = storage.save_matched(matched, timestamp)
    paths = {"normalized": str(normalized_path), **{key: str(value) for key, value in matched_paths.items()}}
    notification_candidates = matched if settings.notify_matched_only else deduped
    notification_jobs = storage.filter_new_jobs(notification_candidates)
    telegram_message = build_telegram_message(
        notification_jobs,
        max_age_days=settings.max_job_age_days,
        matched_only=settings.notify_matched_only,
        max_age_hours=settings.max_job_age_hours,
    )
    telegram_result = send_telegram_message(
        enabled=settings.telegram_enabled,
        bot_token=settings.telegram_bot_token,
        chat_id=settings.telegram_chat_id,
        message=telegram_message,
        send_empty=settings.telegram_send_empty,
        jobs=notification_jobs,
        timeout_seconds=settings.timeout_seconds,
    )
    if telegram_result.sent and notification_jobs:
        storage.mark_jobs_notified(notification_jobs, timestamp)
    report = build_run_report(runs, paths, settings, telegram_result)
    paths["report"] = str(storage.save_run_report(timestamp, report))
    return runs, paths, telegram_result


def _freshness_rule_text(settings: Settings) -> str:
    if settings.max_job_age_hours is not None:
        return f"posted within {settings.max_job_age_hours} hour(s)"
    return f"posted within {settings.max_job_age_days} day(s)"


def build_run_report(
    runs: list[CompanyRun],
    paths: dict[str, str],
    settings: Settings,
    telegram_result: TelegramResult,
) -> str:
    lines = [
        "# Job Scraper Run Report",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        f"Freshness rule: {_freshness_rule_text(settings)}",
        f"Unknown posted dates included: {settings.include_unknown_posted_at}",
        f"Notification mode: {'matched jobs only' if settings.notify_matched_only else 'all fresh jobs'}",
        "",
        "## Counts",
        "",
        "| Company | Scraped | Fresh | Matched | Old excluded | Unknown-date excluded | Error |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for run in runs:
        lines.append(
            "| {company} | {scraped} | {fresh} | {matched} | {old} | {unknown} | {error} |".format(
                company=run.company,
                scraped=run.scraped,
                fresh=run.fresh,
                matched=run.matched,
                old=run.old_excluded,
                unknown=run.unknown_date_excluded,
                error=run.error.replace("|", "\\|"),
            )
        )
    lines.extend(["", "## Outputs", ""])
    for label, path in paths.items():
        lines.append(f"- {label}: `{path}`")
    lines.extend(
        [
            "",
            "## Telegram",
            "",
            f"- Enabled: {telegram_result.enabled}",
            f"- Sent: {telegram_result.sent}",
            f"- Message count: {telegram_result.message_count}",
            f"- Error: {telegram_result.error or 'None'}",
            "",
        ]
    )
    return "\n".join(lines)


def print_runs(runs: list[CompanyRun], paths: dict[str, str]) -> None:
    if Console and Table:
        console = Console()
        table = Table(title="Job Scraper Run")
        table.add_column("Company")
        table.add_column("Scraped", justify="right")
        table.add_column("Fresh", justify="right")
        table.add_column("Matched", justify="right")
        table.add_column("Old", justify="right")
        table.add_column("Unknown Date", justify="right")
        table.add_column("Error")
        for run in runs:
            table.add_row(
                run.company,
                str(run.scraped),
                str(run.fresh),
                str(run.matched),
                str(run.old_excluded),
                str(run.unknown_date_excluded),
                run.error,
            )
        console.print(table)
        for label, path in paths.items():
            console.print(f"{label}: {path}")
        return
    for run in runs:
        suffix = f" error={run.error}" if run.error else ""
        print(
            f"{run.company}: scraped={run.scraped} fresh={run.fresh} matched={run.matched} "
            f"old={run.old_excluded} unknown_date={run.unknown_date_excluded}{suffix}"
        )
    for label, path in paths.items():
        print(f"{label}: {path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Vismay job scraper.")
    parser.add_argument("--company", action="append", choices=("all", *ADAPTERS), help="Company to run. Repeatable.")
    parser.add_argument("--max-jobs", type=int, help="Max jobs per company for this run.")
    parser.add_argument("--max-pages", type=int, help="Max pages per company for this run.")
    parser.add_argument("--max-age-days", type=int, help="Only keep jobs posted within this many days.")
    parser.add_argument("--max-age-hours", type=int, help="Only keep jobs posted within this many hours.")
    parser.add_argument(
        "--include-unknown-posted-at",
        action="store_true",
        help="Keep jobs whose portal does not expose a posted date.",
    )
    parser.add_argument(
        "--ignore-robots",
        action="store_true",
        help="Disable robots.txt checks for this explicit run.",
    )
    parser.add_argument(
        "--notify-all-fresh",
        action="store_true",
        help="Send all fresh job links to Telegram instead of matched jobs only.",
    )
    parser.add_argument("--no-telegram", action="store_true", help="Disable Telegram for this run.")
    parser.add_argument("--log-level", default="WARNING", help="Python log level.")
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO))
    settings = Settings.from_env()
    overrides = {}
    if args.max_age_days is not None:
        overrides["max_job_age_days"] = args.max_age_days
    if args.max_age_hours is not None:
        overrides["max_job_age_hours"] = args.max_age_hours
    if args.include_unknown_posted_at:
        overrides["include_unknown_posted_at"] = True
    if args.ignore_robots:
        overrides["respect_robots"] = False
    if args.notify_all_fresh:
        overrides["notify_matched_only"] = False
    if args.no_telegram:
        overrides["telegram_enabled"] = False
    if overrides:
        settings = replace(settings, **overrides)
    try:
        settings.validate()
    except ConfigurationError as exc:
        logging.error("%s", exc)
        raise SystemExit(2) from exc
    runs, paths, telegram_result = run_once(
        settings=settings,
        companies=_select_companies(args.company),
        max_jobs=args.max_jobs,
        max_pages=args.max_pages,
    )
    print_runs(runs, paths)
    report_path = paths.get("report")
    report_hint = f" See run report: {report_path}" if report_path else ""
    if any(run.error for run in runs):
        logging.warning("One or more adapters failed.%s", report_hint)
    if settings.telegram_enabled:
        # Fail here so cron/systemd surfaces real notification errors.
        if telegram_result.error:
            logging.error("Telegram notification was enabled but was not sent.%s", report_hint)
            raise SystemExit(1)


if __name__ == "__main__":
    main()
