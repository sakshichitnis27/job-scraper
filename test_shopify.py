import httpx
from bs4 import BeautifulSoup
import json

url = "https://www.shopify.com/careers/search"
try:
    r = httpx.get(url, follow_redirects=True, timeout=10)
    print("Status:", r.status_code)
    soup = BeautifulSoup(r.text, 'html.parser')
    
    # Let's check for __NEXT_DATA__
    script = soup.find('script', id='__NEXT_DATA__')
    if script:
        data = json.loads(script.string)
        print("Found __NEXT_DATA__!")
        print("Keys:", data.keys())
    else:
        # Check Remix data
        remix = soup.find('script', string=lambda s: s and 'window.__remixContext' in s)
        if remix:
            print("Found Remix context!")
        else:
            print("No next/remix found.")
            links = [a['href'] for a in soup.find_all('a', href=True) if 'role' in a['href'] or 'job' in a['href']]
            print(f"Found {len(links)} job links: {list(set(links))[:3]}")
except Exception as e:
    print(e)
