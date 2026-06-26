with open("tests/test_parsers.py", "a") as f:
    f.write("""
from src.adapters.workday import parse_workday_jobs
from src.adapters.bespoke import parse_bespoke_jobs

def test_workday_parser() -> None:
    payload = {
        "jobPostings": [
            {
                "title": "Senior Engineer",
                "externalPath": "/job/123",
                "locationsText": "Remote - US",
                "postedOn": "2026-06-01",
                "bulletFields": ["Python", "Django"]
            }
        ]
    }
    jobs = parse_workday_jobs(payload, "https://company.wd1.myworkdayjobs.com")
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Senior Engineer"
    assert jobs[0]["location"] == "Remote - US"
    assert jobs[0]["remote_type"] == "remote"
    assert jobs[0]["source_url"] == "https://company.wd1.myworkdayjobs.com/en-US/job/123"
    assert jobs[0]["posted_at"] == "2026-06-01"

def test_bespoke_parser() -> None:
    html = '''
    <html>
        <body>
            <a href="/jobs/senior-engineer">Senior Engineer</a>
            <a href="https://example.com/careers/marketing">Marketing Role</a>
            <a href="/jobs">View Jobs</a>
        </body>
    </html>
    '''
    jobs = parse_bespoke_jobs(html, "https://example.com")
    assert len(jobs) == 2
    assert jobs[0]["title"] == "Senior Engineer"
    assert jobs[0]["job_id"] == "/jobs/senior-engineer"
    assert jobs[0]["source_url"] == "https://example.com/jobs/senior-engineer"
    
    assert jobs[1]["title"] == "Marketing Role"
    assert jobs[1]["source_url"] == "https://example.com/careers/marketing"
""")
