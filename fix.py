#!/usr/bin/env python3
import re

content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()

# Fix: detail missing = sign - HTTPException(status_code=403,\n            detail "text"
# The issue is detail "text" should be detail="text"
# Pattern: status_code=403,\n            detail "

fixes = [
    (r'status_code=403,\s*\n\s*detail ', 'status_code=403,\n            detail='),
    (r'status_code=400,\s*\n\s*detail ', 'status_code=400,\n            detail='),
    (r'status_code=404,\s*\n\s*detail ', 'status_code=404,\n            detail='),
    (r'status_code=409,\s*\n\s*detail ', 'status_code=409,\n            detail='),
    (r'status_code=422,\s*\n\s*detail ', 'status_code=422,\n            detail='),
    (r'status_code=500,\s*\n\s*detail ', 'status_code=500,\n            detail='),
]

for pattern, replacement in fixes:
    content = re.sub(pattern, replacement, content)

# Also fix the MCP error response string that was missing closing quote
content = content.replace(
    r'\"error\": {\"code: -32603',
    r'\"error\": {\"code\": -32603'
)

open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Applied fixes')
print('Syntax check...')
import ast
try:
    ast.parse(open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py').read())
    print('Syntax OK')
except SyntaxError as e:
    print(f'Syntax error at line {e.lineno}: {e.msg}')