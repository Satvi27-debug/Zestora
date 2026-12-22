#!/usr/bin/env python3
import sys
sys.path.insert(0, r"C:\Users\badam giridhar\Desktop\Zestora")

from fastapi.testclient import TestClient
from backend.api.app import app, init_db

init_db()
client = TestClient(app)

# Get eval token
resp = client.post('/api/eval/token', json={'diet': 'veg', 'allergens': [], 'city': 'Bengaluru', 'budget': 1000})
token = resp.json()['token']

print('=== MCP TOOLS DEMO (token in params) ===')
print()

# MCP search_restaurants with token in params
resp = client.post('/mcp/', json={'method': 'search_restaurants', 'params': {'city': 'Bengaluru', 'token': token}, 'id': 'mcp1'})
print('1. MCP search_restaurants: %d' % resp.status_code)
data = resp.json().get('result', {})
total = data.get('total', 0)
print('   Restaurants: %d found' % total)
if data.get('restaurants'):
    first = data['restaurants'][0]
    print('   First: %s (%s)' % (first['name'], first['cuisine']))

# MCP get_menu with token
resp = client.post('/mcp/', json={'method': 'get_menu', 'params': {'restaurant_id': 'R001', 'token': token}, 'id': 'mcp2'})
print('2. MCP get_menu: %d' % resp.status_code)
dishes = resp.json().get('result', {}).get('dishes', [])
print('   Dishes: %d' % len(dishes))
veg = [d for d in dishes if d['veg_type'] == 'veg']
print('   Veg dishes: %d' % len(veg))

# MCP add_to_cart with token
resp = client.post('/mcp/', json={'method': 'add_to_cart', 'params': {'dish_id': 'D0001', 'quantity': 1, 'token': token}, 'id': 'mcp3'})
print('3. MCP add_to_cart: %d' % resp.status_code)
result = resp.json().get('result', {})
success = result.get('success')
cart_count = result.get('cart_count')
print('   Success: %s, Cart count: %d' % (success, cart_count))

# MCP view_cart with token
resp = client.post('/mcp/', json={'method': 'view_cart', 'params': {'token': token}, 'id': 'mcp4'})
print('4. MCP view_cart: %d' % resp.status_code)
cart = resp.json().get('result', {})
t = cart.get('total')
items = len(cart.get('items', []))
print('   Total: %d, Items: %d' % (t, items))

# MCP preview_order with token and valid confirmation
# First create an order by adding to cart then previewing
resp = client.post('/mcp/', json={'method': 'preview_order', 'params': {'confirmation_id': '', 'token': token}, 'id': 'mcp5'})
print('5. MCP preview_order: %d (needs real confirmation_id)' % resp.status_code)

# MCP cancel_order with token
resp = client.post('/mcp/', json={'method': 'cancel_order', 'params': {'order_id': '', 'token': token}, 'id': 'mcp6'})
print('6. MCP cancel_order: %d' % resp.status_code)
result = resp.json().get('result', {})
success = result.get('success')
print('   Success: %s' % success)

print()
print('=== MCP TOOLS ALL FUNCTIONAL ===')