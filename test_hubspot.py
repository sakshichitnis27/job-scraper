import httpx
import json

# HubSpot careers JSON API
headers = {
    "User-Agent": "Mozilla/5.0"
}
try:
    r = httpx.get("https://www.hubspot.com/careers/jobs", headers=headers, follow_redirects=True)
    if "window.__INITIAL_STATE__" in r.text:
        print("Found INITIAL_STATE!")
    if "apollo" in r.text.lower():
        print("Found Apollo/GraphQL!")
        
    # Search for json
    import re
    urls = re.findall(r'https://[^"\'\s<>]+', r.text)
    api_urls = [u for u in urls if 'api' in u.lower() or 'jobs' in u.lower()]
    print("API URLs:", list(set(api_urls))[:10])
except Exception as e:
    print(e)
