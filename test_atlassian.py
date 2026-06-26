import httpx
r = httpx.get("https://careers.atlassian.com/search-jobs", follow_redirects=True)
print(r.url)
print("smartrecruiters" in r.text.lower())
print("workday" in r.text.lower())
print("greenhouse" in r.text.lower())
print("phenom" in r.text.lower())
