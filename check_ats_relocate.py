import requests
import json

companies_str = """Byborg Enterprises, Creative Fabrica, enmacc, epilot GmbH, Eurowings Digital, Exness, Freeletics, grape, HAWK:AI, HelloBetter, The Honest Company, ICEYE, Insify, IO Interactive, limehome, Money Forward, Nimble, Novo Nordisk, Odoo, Outreach, Oxa, Protolabs, Splash Damage, Stockly, SYBO, TOPIC Embedded Systems, Volvo Cars, tiket, doist, atlassian, canva, hubspot"""

company_names = [c.strip() for c in companies_str.split(",")]

boards = [
    ("greenhouse", "https://boards-api.greenhouse.io/v1/boards/{}/jobs"),
    ("lever", "https://api.lever.co/v0/postings/{}"),
    ("ashby", "https://api.ashbyhq.com/posting-api/job-board/{}"),
    ("smartrecruiters", "https://api.smartrecruiters.com/v1/companies/{}/postings")
]

def slugify(name):
    s = name.lower()
    for char in [' ', ':', ',', '.']:
        s = s.replace(char, '')
    return s

found = []
for name in company_names:
    slugs = [slugify(name), slugify(name).replace("gmbh", ""), slugify(name) + "hq", name.lower().split()[0]]
    slugs = list(dict.fromkeys(slugs))
    
    company_found = False
    for slug in slugs:
        if company_found: break
        for ats, url_tmpl in boards:
            url = url_tmpl.format(slug)
            try:
                r = requests.get(url, timeout=2)
                if r.status_code == 200:
                    data = r.json()
                    if ats == "greenhouse" and isinstance(data, dict) and "jobs" in data and len(data["jobs"]) > 0:
                        found.append(f"{name}: {ats} -> {slug}")
                        company_found = True
                        break
                    elif ats == "lever" and isinstance(data, list) and len(data) > 0:
                        found.append(f"{name}: {ats} -> {slug}")
                        company_found = True
                        break
                    elif ats == "ashby":
                        # Not all ashby boards return list natively unless via POST, but some might. Let's assume OK.
                        pass
                    elif ats == "smartrecruiters" and isinstance(data, dict) and "content" in data and len(data["content"]) > 0:
                        found.append(f"{name}: {ats} -> {slug}")
                        company_found = True
                        break
            except:
                pass

print("FOUND:")
for f in found:
    print(f)
