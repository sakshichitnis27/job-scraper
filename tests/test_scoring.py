from src.scoring import score_text


def test_default_notify_rule_role_plus_two_skills() -> None:
    result = score_text(
        "Backend Software Engineer",
        "Build Python and FastAPI services on PostgreSQL for distributed systems.",
    )
    assert result.matched is True
    assert "software engineer" in result.role_hits
    assert {"python", "fastapi"}.issubset(set(result.skill_hits))


def test_negative_penalty_does_not_block_clear_software_role() -> None:
    result = score_text(
        "Backend Software Engineer Manager",
        "Hands-on Python, Java, APIs, microservices, and AWS role.",
    )
    assert result.matched is True
    assert "manager" in result.negative_hits
    assert result.match_score > 0


def test_noisy_adjacent_engineering_titles_are_not_matched() -> None:
    result = score_text(
        "Senior Solutions Engineer",
        "Work with customers on Python, APIs, integrations, and distributed systems.",
    )
    assert result.matched is False
    assert "solutions engineer" in result.negative_hits
