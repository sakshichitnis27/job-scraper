import httpx
import re

text = httpx.get("https://www.atlassian.com/company/careers/b/all-jobs").text
print(text[:200])
urls = re.findall(r'https?://[^"\'\s<>]+', text)
ats_urls = [u for u in urls if 'job' in u.lower() or 'lever' in u.lower()]
print("ATS URLs:", set(ats_urls))
