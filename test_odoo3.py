import httpx
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin

text = httpx.get("https://www.odoo.com/jobs").text
soup = BeautifulSoup(text, 'html.parser')

# They have a ton of jobs
jobs = []
for a in soup.find_all('a', href=re.compile(r'^/jobs/[a-zA-Z0-9-]+-[0-9]+$')):
    title_elem = a.find(['h3', 'h4', 'h5', 'span'])
    if not title_elem:
        continue
    title = title_elem.get_text(strip=True)
    if not title:
        continue
    url = urljoin("https://www.odoo.com", a['href'])
    
    # Try to find location. Usually it's in the same container
    container = a.find_parent('div', class_=re.compile(r'col|row|card|mb'))
    location = "Unknown"
    if container:
        loc_elem = container.find(string=re.compile(r'Gandhinagar|Dubai|Brussels|Louvain|San Francisco|New York|Buffalo'))
        if loc_elem:
            location = loc_elem.strip()
    
    jobs.append({"title": title, "url": url, "location": location})

print(f"Found {len(jobs)} jobs")
for j in jobs[:5]:
    print(j)
