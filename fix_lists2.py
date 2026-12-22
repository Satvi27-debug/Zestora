#!/usr/bin/env python3
import re

content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()

# Change List[\" back to List[ (revert the earlier quote additions)
# But keep List[str] as is (it's already correct)
# The pattern List[\"ClassName] should become List[ClassName]
# But List[str] should stay List[str]

# Actually, let me just change ALL List[\" to List[ and then fix the ones that should have quotes
content = content.replace('List[\"', 'List[')

# Now fix any List["..."] that need to stay as string forward references
# Withing model classes, we need List[ClassName] (no quotes) since we removed future imports
# But pydantic might need string annotations

open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Done')