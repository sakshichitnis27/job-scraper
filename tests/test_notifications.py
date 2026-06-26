from datetime import datetime, timezone

from src.models import JobRecord
from src.notifications import build_telegram_message, send_telegram_message


def test_telegram_message_is_concise_links_company_and_age() -> None:
    job = JobRecord(
        company="apple",
        job_id="1",
        title="Backend Engineer",
        location="Berlin, Germany",
        apply_url="https://jobs.example.test/1",
        posted_at="2026-05-31T10:00:00Z",
        match_score=99,
    )

    message = build_telegram_message(
        [job],
        max_age_days=7,
        matched_only=False,
        max_age_hours=26,
        generated_at=datetime(2026, 6, 1, tzinfo=timezone.utc),
    )

    assert message.startswith("🔮 Oracle has found jobs for you")
    assert "⏱️ Window: posted within 26 hour(s)" in message
    assert "🎯 Results: 1 fresh job links" in message
    assert "1. Backend Engineer" in message
    assert "Company: Apple" in message
    assert "Location: Berlin, Germany" in message
    assert "Posted: 2026-05-31T10:00:00Z (1 day old)" in message
    assert "Apply: https://jobs.example.test/1" in message
    assert "Score:" not in message


def test_send_telegram_message_posts_to_bot_api(monkeypatch) -> None:
    calls = []

    class Response:
        status_code = 200

        def json(self) -> dict[str, bool]:
            return {"ok": True}

    def fake_post(url, json, timeout):
        calls.append((url, json, timeout))
        return Response()

    monkeypatch.setattr("src.notifications.httpx.post", fake_post)

    job = JobRecord(company="test", job_id="1", title="Backend Engineer", apply_url="https://example.test")
    result = send_telegram_message(
        enabled=True,
        bot_token="123:abc",
        chat_id="456",
        message="hello",
        send_empty=False,
        jobs=[job],
        timeout_seconds=10,
    )

    assert result.sent is True
    assert result.message_count == 1
    assert calls == [
        (
            "https://api.telegram.org/bot123:abc/sendMessage",
            {"chat_id": "456", "text": "hello", "disable_web_page_preview": True},
            10,
        )
    ]
