from src.adapters.bespoke import BESPOKE_ADAPTERS
from src.adapters.base import ScraperContext

context = ScraperContext(max_age_days=365)
adapter = BESPOKE_ADAPTERS["shopify"](context)
jobs = adapter.fetch_jobs(10, 1)
print(f"Shopify jobs: {len(jobs)}")
if jobs:
    print(jobs[0].title, jobs[0].apply_url)
