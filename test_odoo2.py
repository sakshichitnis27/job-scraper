import httpx
from bs4 import BeautifulSoup
import re

text = httpx.get("https://www.odoo.com/jobs").text
soup = BeautifulSoup(text, 'html.parser')

links = soup.find_all('a', href=True)
job_links = set([l['href'] for l in links if 'job' in l['href'].lower()])
print(list(job_links)[:10])
