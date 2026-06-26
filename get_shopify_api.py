import httpx
from bs4 import BeautifulSoup
import re
import json

url = "https://www.shopify.com/careers/search"
text = httpx.get(url, follow_redirects=True).text

# Let's search for .js bundles that might contain API URLs
js_urls = re.findall(r'src="(/_next/static/chunks/pages/[^"]+)"', text)
print("JS Bundles:", js_urls)

# Shopify uses SmartRecruiters! Wait, do they? Let's check for sr_
if "smartrecruiters" in text.lower():
    print("Found SmartRecruiters in Shopify!")

# What about greenhouse?
if "greenhouse" in text.lower():
    print("Found Greenhouse in Shopify!")
    
# What about workday?
if "workday" in text.lower():
    print("Found Workday in Shopify!")

# Is there any hidden json?
blobs = re.findall(r'({[^<]*"jobs"[^<]*})', text)
if blobs:
    print(f"Found {len(blobs)} JSON blobs containing 'jobs'")
    print(blobs[0][:200])
