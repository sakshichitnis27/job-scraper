import re

remove = [
    "Byborgenterprises", "Epilot", "Eurowings", "Exness", "Freeletics", "Grape", "Hellobetter",
    "Iceye", "Iointeractive", "Limehome", "Moneyforward", "Nimble", "Novonordisk", "Odoo", "Oxa",
    "Splashdamage", "Stockly", "Sybo", "Topic", "Volvocars", "Doist", "Hubspot", "Yelp", "Shopify",
    "Atlassian", "Github"
]

with open("src/adapters/official_pages.py", "r") as f:
    text = f.read()

for r in remove:
    text = re.sub(fr'class {r}Adapter\(StatusOnlyOfficialAdapter\):\n    company = "[^"]+"\n    start_url = "https://example.com/careers"\n    reason = "Added to Watchlist pending custom integration."\n\n\n?', '', text)

with open("src/adapters/official_pages.py", "w") as f:
    f.write(text)

with open("src/main.py", "r") as f:
    main_text = f.read()

for r in remove:
    main_text = re.sub(fr'    {r}Adapter,\n', '', main_text)
    company = r.lower()
    if r == "Byborgenterprises": company = "byborgenterprises"
    if r == "Hellobetter": company = "hellobetter"
    if r == "Iointeractive": company = "iointeractive"
    if r == "Moneyforward": company = "moneyforward"
    if r == "Novonordisk": company = "novonordisk"
    if r == "Splashdamage": company = "splashdamage"
    main_text = re.sub(fr'    "{company}": {r}Adapter,\n', '', main_text)

# Add bespoke import
if 'from src.adapters.bespoke import BESPOKE_ADAPTERS' not in main_text:
    main_text = main_text.replace('from src.adapters.booking import BookingAdapter', 'from src.adapters.bespoke import BESPOKE_ADAPTERS\nfrom src.adapters.booking import BookingAdapter')

if '**BESPOKE_ADAPTERS' not in main_text:
    main_text = main_text.replace('**ASHBY_ADAPTERS,', '**BESPOKE_ADAPTERS,\n    **ASHBY_ADAPTERS,')

with open("src/main.py", "w") as f:
    f.write(main_text)
