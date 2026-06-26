import httpx
from bs4 import BeautifulSoup

url = "https://careers.tiket.com/jobs"
r = httpx.get(url, follow_redirects=True, timeout=5)
print("Status:", r.status_code, r.url)
soup = BeautifulSoup(r.text, 'html.parser')

jobs = soup.find_all('a', class_='job-list-item')
if not jobs:
    jobs = soup.find_all('a')
    
for j in jobs:
    href = j.get('href', '')
    if 'job' in href.lower() or 'detail' in href.lower():
        print("Link:", href)
        print("Text:", j.get_text(strip=True)[:50])

