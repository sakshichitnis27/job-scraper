import re

companies = [
    "byborgenterprises", "creativefabrica", "enmacc", "epilot", "eurowings", 
    "exness", "freeletics", "grape", "hawkai", "hellobetter", "honestcompany", 
    "iceye", "insify", "iointeractive", "limehome", "moneyforward", "nimble", 
    "novonordisk", "odoo", "outreach", "oxa", "protolabs", "splashdamage", 
    "stockly", "sybo", "topic", "volvocars", "tiket", "doist", "canva", "hubspot", "yelp", "shopify", "atlassian", "github"
]

classes = []
for c in companies:
    cn = c.capitalize() + "Adapter"
    if cn.startswith("Hawk"): cn = "HawkaiAdapter"
    if cn.startswith("Io"): cn = "IointeractiveAdapter"
    if cn.startswith("Topic"): cn = "TopicAdapter"
    classes.append((c, cn))

with open("src/main.py", "r") as f:
    content = f.read()

# Add to imports from official_pages
import_str = "from src.adapters.official_pages import (\n"
new_imports = ",\n    ".join(cn for _, cn in classes) + ",\n"

content = content.replace("from src.adapters.official_pages import (", import_str + "    " + new_imports)

# Add to ADAPTERS dict
adapters_dict = "ADAPTERS: dict[str, type[BaseAdapter]] = {\n"
new_adapters = "".join([f'    "{c}": {cn},\n' for c, cn in classes])

content = content.replace("ADAPTERS: dict[str, type[BaseAdapter]] = {", adapters_dict + new_adapters)

with open("src/main.py", "w") as f:
    f.write(content)
