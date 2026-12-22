#!/usr/bin/env python3
import re

content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()
# Find all response_model= patterns
matches = re.findall(r'response_model=(\w+)', content)
from collections import Counter
c = Counter(matches)
print("Top response models:")
for k, v in c.most_common(20):
    print(f"  {k}: {v}")