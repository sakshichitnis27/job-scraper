import httpx
from bs4 import BeautifulSoup
import json

headers = {"User-Agent": "Mozilla/5.0"}
for url in ["https://www.yelp.careers/us/en/search-results", "https://github.careers/jobs"]:
    text = httpx.get(url, headers=headers).text
    soup = BeautifulSoup(text, 'html.parser')
    
    # Look for any script tags with JSON
    for script in soup.find_all('script'):
        if script.string and 'jobs' in script.string:
            # Let's see if we can parse it as JSON
            try:
                data = json.loads(script.string)
                if 'eagerLoadRefineSearch' in data:
                    jobs = data['eagerLoadRefineSearch']['data']['jobs']
                    print(f"Found {len(jobs)} jobs in {url}!")
                    break
            except Exception:
                pass
                
    # Also check ph-refine-search or similar
    print(f"Checked {url}")
