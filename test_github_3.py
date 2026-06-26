import httpx
import re
text = httpx.get("https://github.careers/jobs", follow_redirects=True).text
blobs = re.findall(r'({[^<]+jobs[^<]+})', text)
print(len(blobs))
if blobs:
    print(blobs[0][:200])
