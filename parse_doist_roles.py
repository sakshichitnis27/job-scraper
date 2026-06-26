import httpx
import json
from bs4 import BeautifulSoup

text = httpx.get("https://doist.com/careers").text
soup = BeautifulSoup(text, 'html.parser')
script = soup.find('script', id='__NEXT_DATA__')
data = json.loads(script.string)
pageProps = data.get('props', {}).get('pageProps', {})
roles = pageProps.get('roles', [])

print(f"Found {len(roles)} roles")
for r in roles:
    print(r)
