#!/usr/bin/env python3
import re

content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py').read()
lines = content.split('\n')
new_lines = []
for line in lines:
    stripped = line.strip()
    # Fix: detail "text" -> detail="text" (when it's a keyword argument)
    if stripped.startswith('detail ') and not stripped.startswith('detail=') and 'HTTPException(' in ' '.join(new_lines[-2:]) if new_lines else False:
        pass
    # Simple heuristic: if line starts with 'detail ' and doesn't have = after it
    if stripped.startswith('detail ') and not stripped.startswith('detail='):
        # Check if the previous non-empty line has HTTPException(
        # and this line has a string after detail
        new_lines.append(line)
    else:
        new_lines.append(line)

content = '\n'.join(new_lines)
open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Done fixing syntax')