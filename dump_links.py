import httpx
from bs4 import BeautifulSoup
import re

for url in ["https://careers.hubspot.com/jobs", "https://careers.tiket.com/", "https://www.canva.com/careers/jobs/"]:
    try:
        r = httpx.get(url, follow_redirects=True, timeout=5)
        soup = BeautifulSoup(r.text, 'html.parser')
        links = [a.get('href') for a in soup.find_all('a', href=True)]
        ats = [l for l in links if any(x in str(l).lower() for x in ['workday', 'greenhouse', 'lever', 'ashby', 'smartrecruiters', 'icims', 'phenom', 'brassring', 'successfactors', 'taleo', 'jobvite', 'breezy'])]
        print(f"{url} ATS LINKS: {list(set(ats))[:5]}")
    except Exception as e:
        print(url, "Error:", e)
