import httpx
import re
text = httpx.get("https://www.atlassian.com/company/careers").text
lever_links = re.findall(r'https://jobs\.lever\.co/[^/\"\']+', text)
if lever_links:
    print(set(lever_links))
else:
    print("No direct lever links found")
