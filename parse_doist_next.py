import httpx
import json
from bs4 import BeautifulSoup

text = httpx.get("https://doist.com/careers").text
soup = BeautifulSoup(text, 'html.parser')

script = soup.find('script', id='__NEXT_DATA__')
if script:
    data = json.loads(script.string)
    print("Found NEXT_DATA. Keys:", data.keys())
    print("Props:", data.get('props', {}).keys())
    
    # Try to find jobs in props
    pageProps = data.get('props', {}).get('pageProps', {})
    print("pageProps keys:", pageProps.keys())
    jobs = pageProps.get('jobs', [])
    print(f"Found {len(jobs)} jobs in NEXT_DATA")
    for j in jobs[:2]:
        print(j.get('text'), j.get('hostedUrl'))
else:
    print("No NEXT_DATA found.")
