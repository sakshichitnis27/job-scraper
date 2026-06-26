import asyncio
import httpx
import json

companies = [
    "byborgenterprises", "creativefabrica", "enmacc", "epilot", "eurowings", 
    "exness", "freeletics", "grape", "hawkai", "hellobetter", "honestcompany", 
    "iceye", "insify", "iointeractive", "limehome", "moneyforward", "nimble", 
    "novonordisk", "odoo", "outreach", "oxa", "protolabs", "splashdamage", 
    "stockly", "sybo", "topic", "volvocars", "doist", "canva", "hubspot", "yelp", "shopify", "atlassian", "github"
]

boards = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "lever": "https://api.lever.co/v0/postings/{}",
    "smartrecruiters": "https://api.smartrecruiters.com/v1/companies/{}/postings"
}

def generate_slugs(c):
    s = c.lower().replace(' ', '').replace(':', '')
    slugs = [s]
    if s.endswith('inc'): slugs.append(s[:-3])
    if s.endswith('hq'): slugs.append(s[:-2])
    if s == "honestcompany": slugs.append("honest")
    if s == "volvocars": slugs.append("volvo")
    if s == "creativefabrica": slugs.append("creative-fabrica")
    if s == "hawkai": slugs.append("hawk-ai")
    if s == "moneyforward": slugs.append("money-forward")
    if s == "iointeractive": slugs.append("io-interactive")
    if s == "eurowings": slugs.append("eurowingsdigital")
    return list(set(slugs))

results = {}

async def check_board(client, company, board, url_tmpl, slug):
    url = url_tmpl.format(slug)
    try:
        r = await client.get(url)
        if r.status_code == 200:
            data = r.json()
            if board == "greenhouse" and "jobs" in data and len(data["jobs"]) > 0:
                return (company, board, slug)
            if board == "lever" and isinstance(data, list) and len(data) > 0:
                return (company, board, slug)
            if board == "smartrecruiters" and "content" in data and len(data["content"]) > 0:
                return (company, board, slug)
    except Exception:
        pass
    return None

async def main():
    async with httpx.AsyncClient(timeout=10.0, limits=httpx.Limits(max_connections=50)) as client:
        tasks = []
        for c in companies:
            slugs = generate_slugs(c)
            for slug in slugs:
                for b, url_tmpl in boards.items():
                    tasks.append(check_board(client, c, b, url_tmpl, slug))
        
        res = await asyncio.gather(*tasks)
        
        found = [r for r in res if r is not None]
        for f in found:
            print(f"FOUND: {f[0]} -> {f[1]} -> {f[2]}")
            
if __name__ == "__main__":
    asyncio.run(main())
