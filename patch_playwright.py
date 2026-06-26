import re

with open("src/adapters/bespoke.py", "r") as f:
    content = f.read()

playwright_code = """
class PlaywrightAdapter(BaseAdapter):
    company = "placeholder"
    start_url = "placeholder"
    
    def fetch_jobs(self, max_jobs: int | None = None, max_pages: int | None = None) -> list[JobRecord]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.save_raw("error", {"error": "playwright not installed"}, "json")
            return []
            
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(self.start_url, timeout=30000, wait_until="networkidle")
                
                # Small wait to ensure React finishes rendering
                page.wait_for_timeout(3000)
                
                html = page.content()
                browser.close()
                
            self.save_raw("homepage", html, "html")
            
            parsed = parse_bespoke_jobs(html, self.start_url)
            jobs = []
            for fields in parsed:
                if len(jobs) >= self.cap(max_jobs):
                    break
                jobs.append(self.make_job(raw={"url": fields.get("source_url")}, **fields))
            return jobs
        except Exception as e:
            self.save_raw("error", {"error": str(e)}, "json")
            return []

def make_playwright_adapter(company: str, start_url: str) -> type[PlaywrightAdapter]:
    class_name = "".join(part.capitalize() for part in company.split("-")) + "PlaywrightAdapter"
    return type(
        class_name,
        (PlaywrightAdapter,),
        {
            "company": company,
            "start_url": start_url,
        },
    )
"""

if "class PlaywrightAdapter" not in content:
    content = content.replace("class OdooAdapter(BaseAdapter):", playwright_code + "\nclass OdooAdapter(BaseAdapter):")

# Now update the mapping
content = content.replace(
    'BESPOKE_ADAPTERS["odoo"] = OdooAdapter',
    'BESPOKE_ADAPTERS["odoo"] = OdooAdapter\nBESPOKE_ADAPTERS["shopify"] = make_playwright_adapter("shopify", BESPOKE_SOURCES["shopify"])\nBESPOKE_ADAPTERS["atlassian"] = make_playwright_adapter("atlassian", BESPOKE_SOURCES["atlassian"])\nBESPOKE_ADAPTERS["github"] = make_playwright_adapter("github", BESPOKE_SOURCES["github"])'
)

with open("src/adapters/bespoke.py", "w") as f:
    f.write(content)
