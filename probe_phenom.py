import json
import requests

url = "https://careers.snowflake.com/widgets"
payload = {
    "lang": "en_us",
    "deviceType": "desktop",
    "country": "us",
    "pageName": "search-results",
    "ddoKey": "refineSearch",
    "from": 0,
    "jobs": True,
    "counts": True,
    "all_fields": ["category", "country", "city", "state", "postalCode", "location", "type", "jobId", "phLocSlider"],
    "size": 1,
    "clearAll": False,
    "jdsource": "facets",
    "isSliderEnable": False,
    "pageId": "page8-wanGSi",
    "siteType": "external",
    "global": True,
    "selected_fields": {}
}
headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}

response = requests.post(url, json=payload, headers=headers)
try:
    job = response.json()["refineSearch"]["data"]["jobs"][0]
    print(json.dumps(job, indent=2))
except Exception as e:
    print("Error:", e)

