import httpx
from bs4 import BeautifulSoup
import re
import urllib.parse
import json

targets = ["github", "hubspot", "canva", "atlassian", "shopify", "tiket"]
results = {}

client = httpx.Client(timeout=5.0, follow_redirects=True)
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"}

def search_ddg(query):
    try:
        q = urllib.parse.quote_plus(query)
        r = client.get(f"https://html.duckduckgo.com/html/?q={q}", headers=headers)
        soup = BeautifulSoup(r.text, 'html.parser')
        links = soup.find_all('a', class_='result__url')
        if links:
            url = links[0].get('href', '')
            if 'duckduckgo' in url:
                url = urllib.parse.unquote(url.split("uddg=")[1].split("&")[0])
            return url
    except Exception as e:
        print(f"Error DDG {query}: {e}")
    return None

for t in targets:
    url = search_ddg(f"{t} careers")
    if not url:
        results[t] = "Not found via DDG"
        continue
        
    try:
        r = client.get(url, headers=headers)
        page_html = r.text
        # Look for ATS patterns
        ats_links = []
        soup = BeautifulSoup(page_html, 'html.parser')
        for a in soup.find_all('a', href=True):
            href = a['href']
            if any(x in href.lower() for x in ['greenhouse.io', 'lever.co', 'ashbyhq.com', 'smartrecruiters.com', 'workday.com', 'myworkdayjobs.com', 'icims.com', 'phenom', 'eightfold']):
                ats_links.append(href)
        
        # Deduplicate
        ats_links = list(set([re.sub(r'\?.*$', '', l) for l in ats_links]))
        results[t] = {"url": url, "ats_links": ats_links}
    except Exception as e:
        results[t] = {"url": url, "error": str(e)}

print(json.dumps(results, indent=2))
