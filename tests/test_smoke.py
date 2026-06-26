from src.smoke import SmokeResult, build_smoke_report


def test_smoke_result_statuses() -> None:
    assert SmokeResult(company="ok", scraped=1, eligible=1).status == "ok"
    assert SmokeResult(company="stale", scraped=1, eligible=0).status == "stale"
    assert SmokeResult(company="zero", scraped=0, eligible=0).status == "zero"
    assert SmokeResult(company="error", scraped=0, eligible=0, error="boom").status == "error"


def test_smoke_report_contains_counts_and_sample_link() -> None:
    report = build_smoke_report(
        [
            SmokeResult(
                company="mozilla",
                scraped=1,
                eligible=1,
                sample_title="Senior Engineer",
                sample_url="https://example.test/job",
            ),
            SmokeResult(company="snowflake", scraped=0, eligible=0),
        ],
        max_jobs=1,
        max_pages=1,
        max_age_days=365,
        include_unknown_posted_at=True,
        respect_robots=False,
    )

    assert "Sources checked: 2" in report
    assert "OK sources: 1" in report
    assert "| mozilla | ok | 1 | 1 |" in report
    assert "[Senior Engineer](https://example.test/job)" in report
    assert "| snowflake | zero | 0 | 0 |" in report
