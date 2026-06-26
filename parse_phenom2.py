import httpx
from bs4 import BeautifulSoup

text = httpx.get("https://www.yelp.careers/us/en/search-results", headers={"User-Agent":"Mozilla"}).text
soup = BeautifulSoup(text, 'html.parser')

for script in soup.find_all('script'):
    content = script.string or ""
    if "jobs" in content.lower() and len(content) > 100:
        print(f"--- Script tag ---")
        print(content[:500])
