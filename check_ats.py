import requests

boards = [
    ("greenhouse", "https://boards-api.greenhouse.io/v1/boards/{}/jobs"),
    ("lever", "https://api.lever.co/v0/postings/{}"),
    ("ashby", "https://api.ashbyhq.com/posting-api/job-board/{}")
]

companies = ["buffer", "canva", "hubspot", "yelp", "shopify", "tiket", "doist", "atlassian", "github", "reddit", "remote", "deel"]

for ats, url_tmpl in boards:
    for c in companies:
        url = url_tmpl.format(c)
        try:
            r = requests.get(url, timeout=2)
            if r.status_code == 200:
                data = r.json()
                # For greenhouse it returns a dict with 'jobs', lever returns a list
                if isinstance(data, dict) and "jobs" in data and len(data["jobs"]) > 0:
                    print(f"FOUND {c} on {ats}")
                elif isinstance(data, list) and len(data) > 0:
                    print(f"FOUND {c} on {ats}")
        except:
            pass
