from bs4 import BeautifulSoup
import glob
import os

def check_dir(dname):
    files = glob.glob(f"data/raw/{dname}/*.html")
    if not files: return
    latest = max(files, key=os.path.getmtime)
    with open(latest, "r") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
        
    print(f"\n--- {dname} ---")
    links = soup.find_all("a", href=True)
    job_links = []
    for a in links:
        t = a.get_text(strip=True)
        if len(t) > 5 and len(job_links) < 10:
            job_links.append((t, a["href"]))
    for t, h in job_links:
        print(f"[{t}]({h})")

check_dir("shopify")
check_dir("github")
