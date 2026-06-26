import httpx
import re

url = "https://www.shopify.com/careers/search"
try:
    r = httpx.get(url, follow_redirects=True, timeout=10)
    text = r.text
    # look for json blobs
    matches = re.findall(r'<script id="__remixContext"[^>]*>(.*?)</script>', text, re.DOTALL)
    if matches:
        print("Found Remix context")
    else:
        # maybe it's under window.initialState
        matches2 = re.findall(r'window\.__INITIAL_STATE__\s*=\s*(\{.*?\});', text, re.DOTALL)
        if matches2:
            print("Found __INITIAL_STATE__")
        else:
            print("No state found. length of html:", len(text))
            
            # extract all URLs that end with .json
            jsons = re.findall(r'https?://[^"\'\s]+\.json', text)
            print("JSON urls:", set(jsons))
except Exception as e:
    print(e)
