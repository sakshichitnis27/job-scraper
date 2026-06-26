from src.adapters.bespoke import parse_bespoke_jobs
import glob, os

files = glob.glob(f"data/raw/shopify/*.html")
latest = max(files, key=os.path.getmtime)
with open(latest, "r") as f:
    html = f.read()
    
jobs = parse_bespoke_jobs(html, "https://www.shopify.com")
print(f"Shopify parsed jobs: {len(jobs)}")
if jobs:
    print(jobs[0])

