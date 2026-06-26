import asyncio
import httpx
from bs4 import BeautifulSoup
import re

remaining = [
    "byborgenterprises", "epilot", "eurowings", "exness", "freeletics", "grape", "hawkai", 
    "hellobetter", "honestcompany", "iceye", "iointeractive", "limehome", "moneyforward", 
    "nimble", "novonordisk", "odoo", "oxa", "splashdamage", "stockly", "sybo", "topic", 
    "volvocars", "doist", "hubspot", "yelp", "shopify", "atlassian", "github"
]

ATS_PATTERNS = {
    "workday": r'myworkdayjobs\.com',
    "greenhouse": r'boards\.greenhouse\.io',
    "lever": r'jobs\.lever\.co',
    "ashby": r'jobs\.ashbyhq\.com',
    "smartrecruiters": r'careers\.smartrecruiters\.com|jobs\.smartrecruiters\.com',
    "icims": r'icims\.com'
}

async def search_duckduckgo(client, company):
    url = f"https://html.duckduckgo.com/html/?q={company}+careers"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, 'html.parser')
            for a in soup.find_all('a', class_='result__url'):
                href = a.get('href', '')
                if 'http' in href:
                    return href.strip()
    except Exception:
        pass
    return None

async def extract_ats(client, company, careers_url):
    try:
        r = await client.get(careers_url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            text = r.text
            found = []
            for name, pat in ATS_PATTERNS.items():
                if re.search(pat, text):
                    # extract the exact URL matching the pattern to get the tenant/slug
                    matches = re.findall(r'https?://[^"\'\s<>]+' + pat.replace('\\.', '.') + r'[^"\'\s<>]*', text)
                    if matches:
                        found.append((name, matches[0]))
                    else:
                        found.append((name, "found string but no url"))
            return found
    except Exception:
        pass
    return []

async def process_company(client, c):
    url = await search_duckduckgo(client, c)
    if url:
        ats_list = await extract_ats(client, c, url)
        if ats_list:
            print(f"{c}: {ats_list}")
        else:
            print(f"{c}: No standard ATS found on {url}")
    else:
        print(f"{c}: Search failed")

async def main():
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, limits=httpx.Limits(max_connections=50)) as client:
        tasks = [process_company(client, c) for c in remaining]
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    asyncio.run(main())
