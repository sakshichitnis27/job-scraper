import httpx
from bs4 import BeautifulSoup

url = "https://globalcareers-githubinc.icims.com/jobs/search?ss=1&in_iframe=1"
try:
    r = httpx.get(url, follow_redirects=True, timeout=10)
    print("Status:", r.status_code)
    soup = BeautifulSoup(r.text, 'html.parser')
    jobs = soup.find_all('div', class_='row')
    
    # Or check if there are <a> tags with '/jobs/'
    links = soup.find_all('a', href=True)
    job_links = [l for l in links if '/jobs/' in l['href'] and 'login' not in l['href'].lower()]
    print(f"Found {len(job_links)} job links")
    for l in job_links[:3]:
        print(l.get_text(strip=True), l['href'])
except Exception as e:
    print(e)
