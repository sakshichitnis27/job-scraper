import re

discovered = {
    "honestcompany": ("GREENHOUSE_BOARDS", "honest", ""),
    "hawkai": ("ASHBY_SOURCES", "hawk-ai", ""),
}

with open("src/source_registry.py", "r") as f:
    registry = f.read()

for company, (board_var, slug, _) in discovered.items():
    registry = re.sub(fr'\s*"{company}",\n', '\n', registry)
    if board_var in ["GREENHOUSE_BOARDS", "SMARTRECRUITERS_SOURCES"]:
        pattern = fr'({board_var} = \(\n.*?)(\n\))'
        if company not in registry:
            registry = re.sub(pattern, rf'\1\n    "{slug}",\2', registry, flags=re.DOTALL)
    elif board_var in ["LEVER_SOURCES", "ASHBY_SOURCES"]:
        pattern = fr'({board_var}: dict\[str, [^\]]+\] = {{\n.*?)(\n}})'
        entry = f'\n    "{company}": ("{slug}", "https://jobs.lever.co/{slug}"),' if board_var == "LEVER_SOURCES" else f'\n    "{company}": ("{slug}", "https://jobs.ashbyhq.com/{slug}/"),'
        if f'"{company}":' not in registry:
            registry = re.sub(pattern, rf'\1{entry}\2', registry, flags=re.DOTALL)

with open("src/source_registry.py", "w") as f:
    f.write(registry)

with open("src/adapters/official_pages.py", "r") as f:
    pages = f.read()

for company in discovered.keys():
    class_name = "".join(part.capitalize() for part in company.split("-")) + "Adapter"
    pages = re.sub(fr'class {class_name}\(StatusOnlyOfficialAdapter\):\n    company = "{company}"\n    start_url = "https://example.com/careers"\n    reason = "Added to Watchlist pending custom integration."\n\n\n?', '', pages)

with open("src/adapters/official_pages.py", "w") as f:
    f.write(pages)

with open("src/main.py", "r") as f:
    main_code = f.read()

for company in discovered.keys():
    class_name = "".join(part.capitalize() for part in company.split("-")) + "Adapter"
    main_code = re.sub(fr'\s*{class_name},\n', '\n', main_code)
    main_code = re.sub(fr'\s*"{company}": {class_name},\n', '\n', main_code)

with open("src/main.py", "w") as f:
    f.write(main_code)
