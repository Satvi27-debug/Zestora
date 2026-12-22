#!/usr/bin/env python3
content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()

# Fix decorators - ensure all @app.get/ have proper format
# The issue is lines like '@app.get("/health") def health_check:' vs '@app.get("/health")\ndef health_check:'
# Let me just make sure all decorator lines end properly

# Find and fix lines where decorator and function are on same line without proper colon
lines = content.split('\\n')
new_lines = []
for line in lines:
    # If line starts with @app. and has no colon at end, add colon
    stripped = line.strip()
    if stripped.startswith('@app.') and ':' not in stripped.split()[1:] if len(stripped.split()) > 1 else False:
        # Check if next line is the function definition
        pass
    new_lines.append(line)

# More importantly, fix the specific syntax error
# Line 823 has: '@app.get("/health") def health_check:'
# Should be: '@app.get("/health")\ndef health_check:' or '@app.get("/health"):\ndef health_check:'

# Let me just rewrite the problematic lines
content = content.replace('@app.get("/health") def health_check:', '@app.get("/health")\n    def health_check:')
content = content.replace('@app.get("/") def root:', '@app.get("/")\n    def root:')

open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Fixed decorators')