import httpx
from bs4 import BeautifulSoup
import re

text = httpx.get("https://www.odoo.com/jobs").text
soup = BeautifulSoup(text, 'html.parser')

jobs = soup.find_all('a', href=re.compile(r'/jobs/detail/'))
print(f"Found {len(jobs)} jobs")
for j in jobs[:5]:
    title = j.find(['h3', 'h4', 'span', 'div'])
    title_text = title.get_text(strip=True) if title else j.get_text(strip=True)
    print("-", title_text, "->", j['href'])
