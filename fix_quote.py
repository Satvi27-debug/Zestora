#!/usr/bin/env python3
content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()

# Fix: List[CartItemView"] -> List[CartItemView] (remove trailing quote)
content = content.replace('List[CartItemView]"', 'List[CartItemView]')

open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Fixed quote')