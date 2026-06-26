import httpx
import re
import json

text = httpx.get("https://www.hubspot.com/careers/jobs", headers={"User-Agent": "Mozilla/5.0"}).text

match = re.search(r'window\.__INITIAL_STATE__\s*=\s*({.*?});', text)
if match:
    data = json.loads(match.group(1))
    print(data.keys())
    # find where jobs are
    def find_jobs(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "jobs" or k == "openings" or k == "positions":
                    print("Found at", path + "." + k)
                    if isinstance(v, list) and len(v) > 0:
                        print("Sample job:", v[0])
                find_jobs(v, path + "." + str(k))
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                find_jobs(item, path + f"[{i}]")
                
    find_jobs(data)
