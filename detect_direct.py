import asyncio
import httpx
from urllib.parse import unquote
import re

urls = {
    "github": "https://www.github.careers/",
    "shopify": "https://www.shopify.com/careers",
    "exness": "https://exness-careers.com/",
    "epilot": "https://www.epilot.cloud/en/company/careers",
    "volvocars": "https://jobs.volvocars.com/",
    "hawkai": "https://hawk.ai/careers",
    "limehome": "https://career.limehome.de/",
    "hubspot": "https://www.hubspot.com/careers",
    "moneyforward": "https://recruit.moneyforward.com/en",
    "iointeractive": "https://ioi.dk/careers",
    "iceye": "https://www.iceye.com/careers",
    "honestcompany": "https://www.honest.com/pages/careers",
    "odoo": "https://www.odoo.com/jobs",
    "atlassian": "https://www.atlassian.com/company/careers",
    "yelp": "https://www.yelp.careers/",
    "splashdamage": "https://careers.splashdamage.com/",
    "oxa": "https://oxa.tech/careers/",
    "novonordisk": "https://www.novonordisk.com/careers/find-a-job.html",
    "topic": "https://workatht.com/"
}

ATS_PATTERNS = {
    "workday": r'myworkdayjobs\.com',
    "greenhouse": r'boards\.greenhouse\.io',
    "lever": r'jobs\.lever\.co',
    "ashby": r'jobs\.ashbyhq\.com',
    "smartrecruiters": r'careers\.smartrecruiters\.com|jobs\.smartrecruiters\.com',
    "icims": r'icims\.com',
    "breezy": r'breezy\.hr',
    "workable": r'workable\.com'
}

async def extract_ats(client, company, url):
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/111.0"}, follow_redirects=True, timeout=10)
        text = r.text
        found = set()
        for name, pat in ATS_PATTERNS.items():
            if re.search(pat, text):
                matches = re.findall(r'https?://[^"\'\s<>]+' + pat.replace('\\.', '.') + r'[^"\'\s<>]*', text)
                if matches:
                    found.add((name, matches[0]))
                else:
                    found.add((name, "found"))
        if found:
            print(f"{company}: {found}")
        else:
            print(f"{company}: No standard ATS detected")
    except Exception as e:
        print(f"{company}: Failed {type(e).__name__}")

async def main():
    async with httpx.AsyncClient(verify=False) as client:
        tasks = [extract_ats(client, c, u) for c, u in urls.items()]
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    asyncio.run(main())
