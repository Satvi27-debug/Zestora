#!/usr/bin/env python3
content = open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'r').read()
# Add restaurant relationship to DishModel after restaurant_id line
old = 'restaurant_id = Column(String, ForeignKey(\"restaurants.id\"), nullable=False)'
new = '''restaurant_id = Column(String, ForeignKey(\"restaurants.id\"), nullable=False)
    restaurant = relationship(\"RestaurantModel\", back_populates=\"dishes\")'''
content = content.replace(old, new)
open('C:\\Users\\badam giridhar\\Desktop\\Zestora\\backend\\api\\app.py', 'w').write(content)
print('Fixed')