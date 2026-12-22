#!/usr/bin/env python3
content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()
old = '    restaurant = relationship(\"RestaurantModel\", back_populates=\"dishes\")'
new = '''    restaurant = relationship(\"RestaurantModel\", back_populates=\"dishes\")
    cart_items = relationship(\"CartItemModel\", back_populates=\"dish\")'''
content = content.replace(old, new)
open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Added cart_items relationship')