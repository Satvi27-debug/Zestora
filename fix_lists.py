#!/usr/bin/env python3
import re

content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()

# Fix: List["ClassName] -> List[ClassName] (remove extra quote)
content = re.sub(r'List\["([^"]+)"\]', r'List[\1]', content)

# Fix: List["str] -> List[str]
content = content.replace('List["str"]', 'List[str]')

open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Fixed List patterns')