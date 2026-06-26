import httpx
import re

text = httpx.get("https://doist.com/careers").text
print("Has Lever:", "lever" in text.lower())
print("Has Greenhouse:", "greenhouse" in text.lower())
print("Has SmartRecruiters:", "smartrecruiters" in text.lower())
print("Has Workable:", "workable" in text.lower())
print("Has Breezy:", "breezy" in text.lower())

urls = re.findall(r'https?://[^"\'\s<>]+', text)
ats_urls = [u for u in urls if 'jobs' in u.lower() or 'careers' in u.lower() or 'lever' in u.lower() or 'workable' in u.lower() or 'breezy' in u.lower()]
print("ATS URLs:", set(ats_urls))
