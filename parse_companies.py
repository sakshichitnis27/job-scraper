import re

with open("/Users/vismay/.gemini/antigravity-ide/brain/64e8639c-a1e5-45c0-a86d-302392d6adc6/.system_generated/steps/104/content.md", "r") as f:
    html = f.read()

# Let's find all lines containing '<h' or 'strong>' and see if they have numbers
from bs4 import BeautifulSoup
soup = BeautifulSoup(html, "html.parser")
for tag in soup.find_all(['h2', 'h3', 'h4']):
    text = tag.get_text(strip=True)
    if text:
        print(tag.name, text)
