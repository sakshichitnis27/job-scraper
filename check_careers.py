import requests
from bs4 import BeautifulSoup
import urllib.parse
import warnings
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

companies = [
    "Byborg Enterprises", "Creative Fabrica", "enmacc", "epilot", "Eurowings Digital", 
    "Exness", "Freeletics", "grape", "HAWK:AI", "HelloBetter", "The Honest Company", 
    "ICEYE", "Insify", "IO Interactive", "limehome", "Money Forward", "Nimble", 
    "Novo Nordisk", "Odoo", "Outreach", "Oxa", "Protolabs", "Splash Damage", 
    "Stockly", "SYBO", "TOPIC Embedded Systems", "Volvo Cars", 
    "Tiket", "Buffer", "Doist", "Canva", "HubSpot", "Yelp", "Shopify", "Atlassian", "GitHub"
]

boards = ["greenhouse.io", "lever.co", "ashbyhq.com", "smartrecruiters.com", "workday.com", "myworkdayjobs.com", "phenompeople", "icims.com"]

for c in companies:
    # First search for the careers page using DuckDuckGo HTML
    q = urllib.parse.quote_plus(f"{c} careers")
    try:
        r = requests.get(f"https://html.duckduckgo.com/html/?q={q}", headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        soup = BeautifulSoup(r.text, 'html.parser')
        links = soup.find_all('a', class_='result__url')
        if links:
            url = links[0].get('href', '')
            if 'http' in url:
                if 'duckduckgo' in url:
                    url = urllib.parse.unquote(url.split("uddg=")[1].split("&")[0])
                
                # Check if URL itself is an ATS
                ats_found = [b for b in boards if b in url]
                if ats_found:
                    print(f"{c}: {ats_found[0]} ({url})")
                    continue
                
                # Fetch the page and look for ATS links
                try:
                    r2 = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5, verify=False)
                    page_html = r2.text.lower()
                    ats_found = [b for b in boards if b in page_html]
                    if ats_found:
                        print(f"{c}: {ats_found[0]} ({url})")
                    else:
                        print(f"{c}: Custom/Other ({url})")
                except:
                    print(f"{c}: Error fetching ({url})")
    except Exception as e:
        print(f"{c}: Error {e}")
