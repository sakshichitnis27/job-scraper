import re

with open("src/main.py", "r") as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if re.match(r'^\s*"[^"]+":\s*\n', line):
        continue
    new_lines.append(line)

with open("src/main.py", "w") as f:
    f.writelines(new_lines)
