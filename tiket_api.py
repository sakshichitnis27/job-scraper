import httpx
import json
url = "https://tiketdotcom.wd3.myworkdayjobs.com/wday/cxs/tiketdotcom/Tiket_Careers/jobs"
payload = {"appliedFacets":{},"limit":20,"offset":0,"searchText":""}
try:
    r = httpx.post(url, json=payload, headers={"Accept": "application/json"})
    print(r.status_code)
    data = r.json()
    print("Found jobs:", len(data.get('jobPostings', [])))
    print("Keys:", data.keys())
except Exception as e:
    print(e)
