import asyncio
import httpx

remaining = [
    "byborgenterprises", "epilot", "eurowings", "exness", "freeletics", "grape", "hawkai", 
    "hellobetter", "honestcompany", "iceye", "iointeractive", "limehome", "moneyforward", 
    "nimble", "novonordisk", "odoo", "oxa", "splashdamage", "stockly", "sybo", "topic", 
    "volvocars", "doist", "hubspot", "yelp", "shopify", "atlassian", "github"
]

def generate_slugs(c):
    s = c.lower().replace(' ', '').replace(':', '')
    slugs = [s]
    if s.endswith('inc'): slugs.append(s[:-3])
    if s.endswith('hq'): slugs.append(s[:-2])
    if s == "honestcompany": slugs.extend(["honest", "thehonestcompany"])
    if s == "volvocars": slugs.append("volvo")
    if s == "hawkai": slugs.extend(["hawk-ai", "hawkai"])
    if s == "iointeractive": slugs.append("io-interactive")
    if s == "eurowings": slugs.append("eurowingsdigital")
    if s == "byborgenterprises": slugs.append("byborg")
    if s == "splashdamage": slugs.append("splash-damage")
    if s == "novonordisk": slugs.append("novo-nordisk")
    return list(set(slugs))

async def check_ashby(client, company, slug):
    try:
        r = await client.get(f"https://jobs.ashbyhq.com/api/non-auth/active-job-boards/{slug}")
        if r.status_code == 200:
            data = r.json()
            if data.get("success"):
                return (company, "ASHBY_SOURCES", slug)
    except Exception: pass
    return None

async def check_workday(client, company, slug):
    # Try common workday subdomains (wd1, wd3, wd5)
    for wd in ["wd1", "wd3", "wd5"]:
        try:
            # We can just try to fetch the main page to see if it resolves and returns 200
            # or try to fetch the job search endpoint
            url = f"https://{slug}.{wd}.myworkdayjobs.com/wday/cxs/{slug}/Careers/jobs"
            payload = {"appliedFacets":{},"limit":1,"offset":0,"searchText":""}
            r = await client.post(url, json=payload, headers={"Accept": "application/json"}, timeout=5.0)
            if r.status_code == 200:
                data = r.json()
                if "jobPostings" in data:
                    # we need the site name, which might be "Careers", "External", etc. Let's return the URL format
                    return (company, "WORKDAY_SOURCES", (f"https://{slug}.{wd}.myworkdayjobs.com", slug, "Careers"))
            
            # Try site = External
            url = f"https://{slug}.{wd}.myworkdayjobs.com/wday/cxs/{slug}/External/jobs"
            r = await client.post(url, json=payload, headers={"Accept": "application/json"}, timeout=5.0)
            if r.status_code == 200:
                data = r.json()
                if "jobPostings" in data:
                    return (company, "WORKDAY_SOURCES", (f"https://{slug}.{wd}.myworkdayjobs.com", slug, "External"))
        except Exception:
            pass
    return None

async def main():
    async with httpx.AsyncClient(timeout=10.0, limits=httpx.Limits(max_connections=50)) as client:
        tasks = []
        for c in remaining:
            for slug in generate_slugs(c):
                tasks.append(check_ashby(client, c, slug))
                tasks.append(check_workday(client, c, slug))
        
        res = await asyncio.gather(*tasks)
        found = [r for r in res if r is not None]
        for f in found:
            print(f"FOUND: {f[0]} -> {f[1]} -> {f[2]}")

if __name__ == "__main__":
    asyncio.run(main())
