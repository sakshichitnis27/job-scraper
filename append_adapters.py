import sys

companies = [
    "byborgenterprises", "creativefabrica", "enmacc", "epilot", "eurowings", 
    "exness", "freeletics", "grape", "hawkai", "hellobetter", "honestcompany", 
    "iceye", "insify", "iointeractive", "limehome", "moneyforward", "nimble", 
    "novonordisk", "odoo", "outreach", "oxa", "protolabs", "splashdamage", 
    "stockly", "sybo", "topic", "volvocars", "tiket", "doist", "canva", "hubspot", "yelp", "shopify", "atlassian", "github"
]

with open("src/adapters/official_pages.py", "a") as f:
    for c in companies:
        class_name = c.capitalize() + "Adapter"
        if class_name.startswith("Hawk"): class_name = "HawkaiAdapter"
        if class_name.startswith("Io"): class_name = "IointeractiveAdapter"
        if class_name.startswith("Topic"): class_name = "TopicAdapter"
        f.write(f"""

class {class_name}(StatusOnlyOfficialAdapter):
    company = "{c}"
    start_url = "https://example.com/careers"
    reason = "Added to Watchlist pending custom integration."
""")
