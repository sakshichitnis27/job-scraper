import httpx
import re

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
}

# 1. Shopify
try:
    r = httpx.get("https://www.shopify.com/careers/search", headers=headers, follow_redirects=True, timeout=10)
    print("Shopify length:", len(r.text))
    # Look for API calls in the HTML
    api_matches = re.findall(r'https://[^"\']*?api[^"\']*', r.text)
    print("Shopify API matches:", set(api_matches))
except Exception as e:
    print("Shopify error:", e)

# 2. HubSpot
try:
    r = httpx.get("https://www.hubspot.com/careers/jobs", headers=headers, follow_redirects=True, timeout=10)
    print("HubSpot length:", len(r.text))
except Exception as e:
    print("HubSpot error:", e)

# 3. Yelp
try:
    r = httpx.get("https://www.yelp.careers/us/en/search-results", headers=headers, follow_redirects=True, timeout=10)
    print("Yelp length:", len(r.text))
    if "phenom" in r.text.lower():
        print("Yelp uses Phenom!")
except Exception as e:
    print("Yelp error:", e)

