import json

from src.adapters.airbnb import parse_airbnb_listings
from src.adapters.amazon import parse_amazon_job
from src.adapters.apple import parse_apple_jobs
from src.adapters.ashby import parse_ashby_jobs
from src.adapters.automattic import parse_automattic_jobs
from src.adapters.booking import parse_booking_jobs
from src.adapters.bespoke import (
    blocked_page_reason,
    parse_atlassian_jobs,
    parse_bespoke_jobs,
    parse_github_job_cards,
    parse_github_job_detail,
    parse_shopify_job_detail,
    parse_shopify_jobs,
)
from src.adapters.canonical import parse_canonical_jobs
from src.adapters.eightfold import parse_eightfold_position
from src.adapters.elastic import parse_elastic_results
from src.adapters.greenhouse import parse_greenhouse_job
from src.adapters.job_portals import (
    parse_arbeitnow_jobs,
    parse_remoteok_jobs,
    parse_remotive_jobs,
    parse_weworkremotely_jobs,
)
from src.adapters.lever import parse_lever_posting
from src.adapters.gitlab import parse_gitlab_jobs
from src.adapters.official_pages import (
    _parse_criteo_cards,
    parse_personio_position,
    SapGermanyAdapter,
    ZalandoGermanyAdapter,
)
from src.adapters.percona import parse_percona_jobs
from src.adapters.smartrecruiters import parse_smartrecruiters_posting
from src.adapters.yahoo import parse_yahoo_jobs
from src.config import COMPANIES
from src.main import ADAPTERS
from src.source_registry import WATCHLIST_SOURCE_NAMES
import xml.etree.ElementTree as ET


def test_apple_parser_from_json_parse_payload() -> None:
    payload = {
        "searchResults": [
            {
                "reqId": "2001-1234",
                "postingTitle": "Backend Software Engineer",
                "jobSummary": "Python APIs",
                "locations": [{"name": "Cupertino", "countryName": "United States"}],
                "team": {"teamName": "Software and Services"},
                "transformedPostingTitle": "backend-software-engineer",
                "postDateInGMT": "2026-01-01T00:00:00Z",
            }
        ],
        "totalRecords": 1,
    }
    encoded = json.dumps(payload).encode("unicode_escape").decode("ascii").replace('"', '\\"')
    html = f'<script>window.x = JSON.parse("{encoded}");</script>'
    jobs = parse_apple_jobs(html)
    assert jobs[0]["title"] == "Backend Software Engineer"


def test_eightfold_parser() -> None:
    fields = parse_eightfold_position(
        "microsoft",
        {"id": "p1", "displayJobId": "123", "name": "Software Engineer", "locations": ["Remote"]},
        {"data": {"jobDescription": "<p>Python APIs</p>", "publicUrl": "https://example.test/job"}},
        "https://example.test",
    )
    assert fields["job_id"] == "123"
    assert fields["description_text"] == "Python APIs"


def test_airbnb_parser() -> None:
    html = '<ul class="job-list"><li><a href="/positions/123/">Backend Software Engineer</a><span>Live and Work Anywhere</span></li></ul>'
    jobs = parse_airbnb_listings(html)
    assert jobs[0]["job_id"] == "123"
    assert jobs[0]["remote_type"] == "Live and Work Anywhere"




def test_atlassian_parser_reads_public_listings_payload() -> None:
    payload = [
        {
            "portalJobPost": {
                "portalUrl": "https://careers-apac-atlassian.icims.com/jobs/25282/infrastructure-engineer/job",
                "updatedDate": "2026-06-02 10:22 AM",
            },
            "id": 25282,
            "title": "Infrastructure Engineer",
            "type": "Full-Time",
            "locations": ["Remote - India - Remote", "Remote - Remote"],
            "category": "Engineering",
            "overview": "<p>Build infrastructure.</p>",
            "responsibilities": "<p>Write Python services.</p>",
            "qualifications": "<p>Kubernetes and AWS.</p>",
            "applyUrl": "https://careers-apac-atlassian.icims.com/jobs/25282/infrastructure-engineer/job?mode=apply",
        }
    ]
    jobs = parse_atlassian_jobs(payload)
    assert jobs[0]["job_id"] == "25282"
    assert jobs[0]["team"] == "Engineering"
    assert jobs[0]["remote_type"] == "remote"
    assert jobs[0]["posted_at"] == "2026-06-02 10:22 AM"
    assert jobs[0]["source_url"] == "https://www.atlassian.com/company/careers/details/25282"
    assert "Kubernetes and AWS" in jobs[0]["description_text"]

def test_bespoke_parser_joins_root_relative_urls() -> None:
    html = '<a href="/careers/backend-engineer_123">Backend Engineer</a>'
    jobs = parse_bespoke_jobs(html, "https://www.shopify.com/careers/search")
    assert jobs[0]["source_url"] == "https://www.shopify.com/careers/backend-engineer_123"


def test_shopify_parser_reads_react_router_payload() -> None:
    values = [
        {"_1": 2},
        "loaderData",
        {"_3": 4},
        "($locale)/careers",
        {"_5": 6},
        "jobPostingsWithJobs",
        [7],
        {"_8": 9},
        "jobPosting",
        {
            "_10": 11,
            "_12": 13,
            "_14": 15,
            "_16": 17,
            "_18": 19,
            "_20": 21,
            "_22": 23,
            "_24": 25,
            "_26": 27,
            "_28": 29,
            "_30": 31,
        },
        "id",
        "abc-123",
        "title",
        "Senior Developer",
        "teamName",
        "Engineering",
        "departmentName",
        "Shopify",
        "locationName",
        "Americas",
        "locationExternalName",
        "Remote - Americas",
        "workplaceType",
        "Remote",
        "employmentType",
        "FullTime",
        "publishedDate",
        "2026-06-01",
        "applyLink",
        "https://www.shopify.com/careers?ashby_jid=abc-123",
        "isListed",
        True,
    ]
    html = f'<script>window.__reactRouterContext.streamController.enqueue({json.dumps(json.dumps(values))});</script>'
    jobs = parse_shopify_jobs(html, "https://www.shopify.com/careers/search")
    assert jobs[0]["job_id"] == "abc-123"
    assert jobs[0]["posted_at"] == "2026-06-01"
    assert jobs[0]["source_url"] == "https://www.shopify.com/careers/senior-developer_abc-123"
    assert jobs[0]["remote_type"] == "remote"


def test_shopify_detail_parser_reads_description_payload() -> None:
    values = [
        {"_1": 2},
        "loaderData",
        {"_3": 4},
        "($locale)/careers/$posting",
        {"_5": 6},
        "jobPosting",
        {"_7": 8, "_9": 10, "_11": 12},
        "title",
        "Senior Developer",
        "descriptionPlain",
        "Build Python APIs with PostgreSQL.",
        "publishedDate",
        "2026-06-02",
    ]
    html = f'<script>window.__reactRouterContext.streamController.enqueue({json.dumps(json.dumps(values))});</script>'
    fields = parse_shopify_job_detail(html, {"title": "Senior Developer", "description_text": "", "posted_at": ""})
    assert fields["description_text"] == "Build Python APIs with PostgreSQL."
    assert fields["posted_at"] == "2026-06-02"


def test_github_careers_parser_reads_card_and_detail_json_ld() -> None:
    card_html = """
    <mat-expansion-panel class="search-result-item">
      <a class="job-title-link" href="/careers-home/jobs/5422?lang=en-us">Senior Software Engineer</a>
      <p class="req-id">Req ID:<span>5422</span></p>
      <span class="label-value location">United States</span>
      <span class="telecommute">Remote</span>
      <span class="categories label-value">Engineering</span>
      <a class="apply-button" href="https://careers-githubinc.icims.com/jobs/5422/login">Apply Now</a>
    </mat-expansion-panel>
    """
    cards = parse_github_job_cards(card_html, "https://github.careers/careers-home/jobs?sortBy=posted_date")
    assert cards[0]["job_id"] == "5422"
    assert cards[0]["remote_type"] == "remote"
    assert cards[0]["source_url"] == "https://github.careers/careers-home/jobs/5422?lang=en-us"

    detail_html = """
    <script type="application/ld+json">
      {"@type":"JobPosting","title":"Senior Software Engineer","datePosted":"2026-06-02T16:00:00+0000","employmentType":"FULL_TIME","description":"<p>Build Python APIs.</p>","jobLocation":{"@type":"Place","address":{"@type":"PostalAddress","addressCountry":"United States"}}}
    </script>
    """
    fields = parse_github_job_detail(detail_html, cards[0])
    assert fields["posted_at"] == "2026-06-02T16:00:00+0000"
    assert fields["team"] == "Engineering"
    assert fields["description_text"] == "Build Python APIs."


def test_blocked_page_reason_detects_cloudflare_rate_limit() -> None:
    html = "<title>Access denied | Cloudflare</title><main>Error 1015: You are being rate limited</main>"
    assert "Cloudflare" in blocked_page_reason("shopify", html)


def test_gitlab_parser() -> None:
    payload = {"jobs": [{"title": "Backend Engineer", "location": "Remote", "url": "/jobs/backend/"}]}
    jobs = parse_gitlab_jobs(payload)
    assert jobs[0]["title"] == "Backend Engineer"


def test_automattic_parser() -> None:
    html = 'const ghJobsData = [{"id":1,"title":"Backend Engineer","type":"job","href":"https://automattic.com/work-with-us/job/backend/","content":"<p>Python</p>","metadata":{"Team":["Engineering"]}}];'
    jobs = parse_automattic_jobs(html)
    assert jobs[0]["team"] == "Engineering"


def test_canonical_parser() -> None:
    html = 'const vacancies = [{"id":"1","title":"Python Engineer","location":"Home Based - Worldwide","employment":"Full-time","description":"Build APIs"}];'
    jobs = parse_canonical_jobs(html)
    assert jobs[0]["remote_type"] == "remote"


def test_elastic_parser() -> None:
    payload = {
        "results": [
            {
                "id": {"raw": "1"},
                "title": {"raw": "Backend Engineer"},
                "category": {"raw": "Engineering"},
                "location": {"raw": "United States"},
                "url": {"raw": "engineering/us/backend/1"},
                "created_at": {"raw": "2026-05-31T00:00:00Z"},
                "content": {"snippet": "Python APIs"},
            }
        ]
    }
    jobs = parse_elastic_results(payload)
    assert jobs[0]["team"] == "Engineering"
    assert jobs[0]["posted_at"] == "2026-05-31T00:00:00Z"


def test_greenhouse_parser() -> None:
    fields = parse_greenhouse_job(
        {
            "id": 1,
            "title": "Backend Engineer",
            "absolute_url": "https://example.test/jobs/1",
            "location": {"name": "Amsterdam, Netherlands"},
            "departments": [{"name": "Engineering"}],
            "content": "<p>Python APIs and relocation support.</p>",
            "first_published": "2026-06-01T00:00:00Z",
        }
    )
    assert fields["location"] == "Amsterdam, Netherlands"
    assert fields["team"] == "Engineering"
    assert "relocation support" in fields["description_text"]


def test_smartrecruiters_parser() -> None:
    fields = parse_smartrecruiters_posting(
        {
            "id": "743999",
            "name": "Backend Developer",
            "releasedDate": "2026-06-01T00:00:00Z",
            "postingUrl": "https://jobs.smartrecruiters.com/Bookingcom1/743999-backend",
            "location": {"fullLocation": "Amsterdam, Netherlands", "hybrid": True},
            "function": {"label": "Engineering"},
            "typeOfEmployment": {"label": "Full-time"},
            "customField": [{"fieldLabel": "Brand", "valueLabel": "Booking.com"}],
            "jobAd": {
                "sections": {
                    "jobDescription": {"text": "<p>Build travel systems.</p>"},
                    "qualifications": {"text": "<p>Python or Java.</p>"},
                    "additionalInformation": {"text": "<p>Relocation assistance available.</p>"},
                }
            },
        }
    )
    assert fields["location"] == "Amsterdam, Netherlands"
    assert fields["remote_type"] == "hybrid"
    assert "Relocation assistance available" in fields["description_text"]


def test_booking_parser() -> None:
    jobs = parse_booking_jobs(
        {
            "jobs": [
                {
                    "data": {
                        "slug": "28772",
                        "req_id": "28772",
                        "title": "Engineering Manager - Loyalty",
                        "description": "<p>Build high-quality software.</p>",
                        "full_location": "Amsterdam, Netherlands",
                        "categories": [{"name": "Engineering"}],
                        "employment_type": "FULL_TIME",
                        "posted_date": "2026-05-22T13:44:00+0000",
                        "apply_url": "https://external-workingatbooking.icims.com/jobs/28772/login",
                        "meta_data": {
                            "canonical_url": "https://jobs.booking.com/booking/jobs/28772?lang=en-us"
                        },
                    }
                }
            ]
        }
    )
    assert jobs[0]["title"] == "Engineering Manager - Loyalty"
    assert jobs[0]["team"] == "Engineering"
    assert jobs[0]["location"] == "Amsterdam, Netherlands"


def test_ashby_parser() -> None:
    html = """
    <script>
      window.__appData = {"jobBoard":{"jobPostings":[{
        "id":"p1",
        "jobId":"j1",
        "title":"Software Engineer",
        "departmentName":"Engineering",
        "locationName":"India",
        "workplaceType":"Remote",
        "employmentType":"FullTime",
        "publishedDate":"2026-04-27",
        "isListed":true,
        "secondaryLocations":[{"locationName":"EMEA"}]
      }]}};
    </script>
    """
    jobs = parse_ashby_jobs(html, "zapier")
    assert jobs[0]["source_url"] == "https://jobs.ashbyhq.com/zapier/p1"
    assert jobs[0]["remote_type"] == "remote"
    assert jobs[0]["location"] == "India; EMEA"


def test_criteo_card_parser() -> None:
    html = """
    <div class="card card-job">
      <h2 class="card-title"><a href="/en/jobs/r20703/fullstack-software-engineer/">Fullstack Software Engineer</a></h2>
      <ul class="list-inline job-meta">
        <li class="list-inline-item"><strong>Hybrid</strong> - <ul class="job-meta-locations"><li>Paris, France</li></ul></li>
        <li class="list-inline-item">Engineering</li>
      </ul>
      <p class="card-date">Posted Yesterday</p>
    </div>
    """
    jobs = _parse_criteo_cards(html)
    assert jobs[0]["job_id"] == "r20703"
    assert jobs[0]["location"] == "Paris, France"
    assert jobs[0]["team"] == "Engineering"


def test_amazon_europe_parser() -> None:
    fields = parse_amazon_job(
        {
            "id_icims": "123",
            "title": "Software Development Engineer",
            "job_category": "Software Development",
            "normalized_location": "Berlin, Germany",
            "country_code": "DEU",
            "job_schedule_type": "full-time",
            "description": "<p>Build AWS services.</p>",
            "basic_qualifications": "<p>Python or Java.</p>",
            "preferred_qualifications": "<p>Relocation support.</p>",
            "job_path": "/en/jobs/123/software-development-engineer",
            "url_next_step": "https://account.amazon.jobs/jobs/123/apply",
            "posted_date": "June 2, 2026",
        }
    )
    assert fields["country"] == "Germany"
    assert fields["source_url"] == "https://www.amazon.jobs/en/jobs/123/software-development-engineer"
    assert "Relocation support" in fields["description_text"]


def test_percona_parser() -> None:
    html = """
    <div class="bde-div-42914-109">
      <div class="bde-text-42914-100">Senior PostgreSQL Database Engineer - EMEA (Remote)</div>
      <div class="bde-text-42914-101">Support Services</div>
      <div class="bde-text-42914-102">Location: Remote</div>
      <div class="bde-text-42914-103">Work Type FullTime</div>
    </div>
    """
    jobs = parse_percona_jobs(html)
    assert jobs[0]["title"] == "Senior PostgreSQL Database Engineer - EMEA (Remote)"
    assert jobs[0]["location"] == "Remote"
    assert jobs[0]["remote_type"] == "remote"


def test_remoteok_parser() -> None:
    jobs = parse_remoteok_jobs(
        [
            {"last_updated": 1780327560, "legal": "link back"},
            {
                "id": "1132665",
                "date": "2026-05-31T17:41:58+00:00",
                "company": "ExampleCo",
                "position": "Senior Backend Engineer",
                "tags": ["python", "aws"],
                "description": "<p>Build APIs.</p>",
                "location": "Anywhere",
                "apply_url": "https://remoteOK.com/remote-jobs/example",
                "url": "https://remoteOK.com/remote-jobs/example",
                "salary_min": 100000,
                "salary_max": 140000,
            },
        ]
    )
    assert jobs[0]["team"] == "ExampleCo"
    assert jobs[0]["remote_type"] == "remote"
    assert "python" in jobs[0]["description_text"]


def test_remotive_parser() -> None:
    jobs = parse_remotive_jobs(
        {
            "jobs": [
                {
                    "id": 2090899,
                    "url": "https://remotive.com/remote-jobs/product/staff-product-engineer-2090899",
                    "title": "Staff Product Engineer",
                    "company_name": "LawnStarter",
                    "category": "Product Management",
                    "tags": ["AWS", "backend"],
                    "job_type": "full_time",
                    "publication_date": "2026-05-27T12:32:53",
                    "candidate_required_location": "Brazil",
                    "description": "<p>Remote product engineering.</p>",
                }
            ]
        }
    )
    assert jobs[0]["team"] == "LawnStarter"
    assert jobs[0]["location"] == "Brazil"


def test_arbeitnow_parser() -> None:
    jobs = parse_arbeitnow_jobs(
        {
            "data": [
                {
                    "slug": "android-engineer-kmp-berlin-461816",
                    "company_name": "SumUp",
                    "title": "Android Engineer - KMP",
                    "description": "<p>On-site in Berlin.</p>",
                    "remote": False,
                    "url": "https://www.arbeitnow.com/jobs/companies/sumup/android-engineer-kmp-berlin-461816",
                    "tags": ["Kotlin"],
                    "job_types": ["Full-time permanent"],
                    "location": "Berlin, Germany",
                    "created_at": 1780382726,
                }
            ]
        }
    )
    assert jobs[0]["team"] == "SumUp"
    assert jobs[0]["employment_type"] == "Full-time permanent"
    assert jobs[0]["posted_at"] == "1780382726"


def test_weworkremotely_parser() -> None:
    jobs = parse_weworkremotely_jobs(
        """
        <rss version="2.0">
          <channel>
            <item>
              <title>LawnStarter: Staff Software Engineer, Product</title>
              <region>Anywhere in the World</region>
              <category>All Other Remote</category>
              <type>Full-Time</type>
              <description>&lt;p&gt;Build marketplace systems.&lt;/p&gt;</description>
              <pubDate>Mon, 01 Jun 2026 03:14:30 +0000</pubDate>
              <guid>https://weworkremotely.com/remote-jobs/example</guid>
              <link>https://weworkremotely.com/remote-jobs/example</link>
            </item>
          </channel>
        </rss>
        """
    )
    assert jobs[0]["team"] == "LawnStarter"
    assert jobs[0]["title"] == "Staff Software Engineer, Product"
    assert jobs[0]["posted_at"] == "2026-06-01T03:14:30+00:00"


def test_yahoo_parser() -> None:
    jobs = parse_yahoo_jobs(
        {
            "data": [
                {"id": "ExampleHit", "fields": {"message": "Hello from application config"}},
                {
                    "id": "id:oathcareers:oathcareers::JR0026899",
                    "fields": {
                        "ReqNo": "JR0026899",
                        "JobTitle": "Senior Data Engineer",
                        "PrimaryLocation": "United States of America",
                        "OtherLocations": "India - Remote",
                        "JobDescription": "<p>Build data pipelines with Python.</p>",
                        "JobCategory": "Software Development",
                        "Brand": "Yahoo Mail",
                        "ApplyLink": "https://ouryahoo.wd5.myworkdayjobs.com/careers/job/United-States-of-America/Senior-Data-Engineer_JR0026899",
                        "PostingDate": "2026-04-27",
                        "JobLevel": "Individual Contributor",
                    },
                },
            ]
        }
    )
    assert len(jobs) == 1
    assert jobs[0]["team"] == "Yahoo Mail"
    assert jobs[0]["remote_type"] == "remote"
    assert jobs[0]["posted_at"] == "2026-04-27"


def test_all_configured_companies_have_adapters() -> None:
    missing = sorted(set(COMPANIES) - set(ADAPTERS))
    assert missing == []


def test_watchlist_companies_have_adapters() -> None:
    watchlist = set(WATCHLIST_SOURCE_NAMES)
    assert sorted(watchlist - set(ADAPTERS)) == []


def test_lever_parser() -> None:
    fields = parse_lever_posting(
        {
            "id": "abc",
            "text": "Analytics Engineer II",
            "hostedUrl": "https://jobs.lever.co/spotify/abc",
            "applyUrl": "https://jobs.lever.co/spotify/abc/apply",
            "createdAt": 1778685832322,
            "categories": {"team": "Engineering", "location": "Stockholm", "commitment": "Full-time"},
            "descriptionPlain": "Build data systems.",
        }
    )
    assert fields["location"] == "Stockholm"
    assert fields["team"] == "Engineering"


def test_personio_xml_parser() -> None:
    position = ET.fromstring(
        """
        <position>
          <id>1834171</id>
          <office>Munich</office>
          <department>Product and Tech</department>
          <recruitingCategory>Engineering</recruitingCategory>
          <name>Staff Software Engineer, Data Platform</name>
          <employmentType>permanent</employmentType>
          <schedule>full-time</schedule>
          <createdAt>2024-11-13T14:10:41+00:00</createdAt>
        </position>
        """
    )
    fields = parse_personio_position(position)
    assert fields["country"] == "Germany"
    assert fields["location"] == "Munich"


def test_sap_and_zalando_html_parsers() -> None:
    sap_jobs = SapGermanyAdapter.parse_jobs(
        SapGermanyAdapter,
        '<a class="jobTitle-link" href="/job/Berlin-IT-Change-Manager-%28fmd%29-10557/1369980533/">IT Change Manager (f/m/d)</a>',
    )
    assert sap_jobs[0]["country"] == "Germany"
    assert sap_jobs[0]["location"] == "Berlin, Germany"

    zalando_jobs = ZalandoGermanyAdapter.parse_jobs(
        ZalandoGermanyAdapter,
        '<a href="/en/jobs/2723947-Senior-Enterprise-Automation-Engineer---Logistics-">Senior Enterprise Automation Engineer - Logistics Development (all genders) Software Engineering Berlin View job</a>',
    )
    assert zalando_jobs[0]["country"] == "Germany"
    assert "Senior Enterprise" in zalando_jobs[0]["title"]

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
