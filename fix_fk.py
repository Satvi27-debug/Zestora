#!/usr/bin/env python3
content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()
# Fix CartItemModel: add ForeignKey to dish_id
old = 'dish_id = Column(String, nullable=False)'
new = 'dish_id = Column(String, ForeignKey("dishes.id"), nullable=False)'
content = content.replace(old, new)
open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Fixed FK')