import httpx
from bs4 import BeautifulSoup
import re

url = "https://www.atlassian.com/company/careers"
r = httpx.get(url, headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True)
print("Status:", r.status_code)
text = r.text

# Look for known ATS patterns
if "greenhouse" in text: print("Has Greenhouse")
if "lever" in text: print("Has Lever")
if "smartrecruiters" in text: print("Has SmartRecruiters")
if "workday" in text.lower(): print("Has Workday")

# Look for Next.js data
if "__NEXT_DATA__" in text:
    print("Has __NEXT_DATA__")

# Extract any API endpoint that looks like it fetches jobs
urls = re.findall(r'https?://[^"\'\s<>]+', text)
apis = [u for u in urls if 'api' in u.lower() or 'jobs' in u.lower() or 'graphql' in u.lower()]
print("Potential API URLs:", set(apis))

