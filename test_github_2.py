import re
with open("artifacts/github_careers.html") as f:
    text = f.read()
    
# check if next data exists
if '__NEXT_DATA__' in text:
    print("Found NEXT_DATA")
else:
    print("NO NEXT_DATA")
    
# check for API links
apis = re.findall(r'https?://[^"\'\s<>]+api[^"\'\s<>]*', text)
print("API links found:", set(apis))

# check for jobs in html
print("Job divs:", len(re.findall(r'class="[^"]*job[^"]*"', text)))
