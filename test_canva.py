import httpx
from bs4 import BeautifulSoup
import json

url = "https://www.canva.com/careers/jobs/"
try:
    r = httpx.get(url, follow_redirects=True, timeout=10)
    print("Status:", r.status_code)
    
    # Check for __NEXT_DATA__ or similar JSON blob
    soup = BeautifulSoup(r.text, 'html.parser')
    scripts = soup.find_all('script')
    for s in scripts:
        if s.string and 'job' in s.string.lower():
            if len(s.string) > 1000:
                print("Found large script block with jobs!")
                
    # Also find basic job links
    links = soup.find_all('a', href=True)
    jobs = [l['href'] for l in links if '/jobs/' in l['href']]
    print(f"Found {len(set(jobs))} job links. Example:", list(set(jobs))[:3])
except Exception as e:
    print(e)
