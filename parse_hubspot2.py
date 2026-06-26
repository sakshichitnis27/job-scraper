import httpx
from bs4 import BeautifulSoup
import re

text = httpx.get("https://www.hubspot.com/careers/jobs", headers={"User-Agent": "Mozilla/5.0"}).text
soup = BeautifulSoup(text, 'html.parser')

scripts = soup.find_all('script')
for s in scripts:
    content = s.string or ""
    if "jobs" in content.lower() and len(content) > 500:
        print(content[:500])
        print("===")
