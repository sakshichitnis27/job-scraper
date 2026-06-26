import httpx
from bs4 import BeautifulSoup
url = "https://doist.com/careers"
r = httpx.get(url)
soup = BeautifulSoup(r.text, 'html.parser')
links = soup.find_all('a', href=True)
jobs = [(a.get_text(strip=True), a['href']) for a in links if 'careers/' in a['href'] and a.get_text(strip=True)]
print("Doist jobs:", jobs[:5])
