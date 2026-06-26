import httpx
from bs4 import BeautifulSoup

url = "https://www.shopify.com/careers/search"
r = httpx.get(url, follow_redirects=True, timeout=10)
soup = BeautifulSoup(r.text, 'html.parser')

print("H2s:")
for h2 in soup.find_all('h2')[:5]:
    print("-", h2.get_text(strip=True))

print("\nH3s:")
for h3 in soup.find_all('h3')[:5]:
    print("-", h3.get_text(strip=True))

# Jobs container?
job_divs = soup.find_all('div', class_=lambda x: x and 'job' in x.lower())
print(f"Found {len(job_divs)} divs with 'job' in class")
