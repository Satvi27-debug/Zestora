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
client.headers = {'Authorization': f'Bearer {token}'}

# Test restaurants list
resp = client.get('/api/restaurants')
print(f'Restaurants: {resp.status_code} - {len(resp.json())} restaurants')

first_r = None
first_dish = None
# Test menu for first restaurant
if resp.status_code == 200 and len(resp.json()) > 0:
    first_r = resp.json()[0]
    resp2 = client.get(f'/api/menus/{first_r["id"]}')
    print(f'Menu for {first_r["name"]}: {resp2.status_code} - {len(resp2.json())} dishes')
    
    # Test search
    resp3 = client.post('/api/search', json={'city': 'Bengaluru', 'cuisine': 'South Indian'})
    print(f'Search: {resp3.status_code} - {len(resp3.json())} results')
    
    # Test cart add
    if len(resp2.json()) > 0:
        first_dish = resp2.json()[0]
        resp4 = client.post('/api/cart/add', json={'dish_id': first_dish['id'], 'quantity': 1})
        print(f'Add to cart: {resp4.status_code} - {resp4.json()}')
    
    # View cart
    resp5 = client.get('/api/cart/view')
    print(f'View cart: {resp5.status_code} - {resp5.json()}')

# Test MCP endpoint with auth
if first_r:
    resp6 = client.post('/mcp/', json={'method': 'search_restaurants', 'params': {'city': 'Bengaluru'}, 'id': 'test'})
    print(f'MCP search (with auth): {resp6.status_code} - {resp6.json()}')

    resp7 = client.post('/mcp/', json={'method': 'get_menu', 'params': {'restaurant_id': first_r['id']}, 'id': 'test'})
    print(f'MCP get_menu (with auth): {resp7.status_code} - {resp7.json()}')

    # Test add_to_cart via MCP
    if first_dish:
        resp8 = client.post('/mcp/', json={'method': 'add_to_cart', 'params': {'dish_id': first_dish['id'], 'quantity': 1}, 'id': 'test'})
        print(f'MCP add_to_cart: {resp8.status_code} - {resp8.json()}')

    # View cart via MCP
    resp9 = client.post('/mcp/', json={'method': 'view_cart', 'params': {}, 'id': 'test'})
    print(f'MCP view_cart: {resp9.status_code} - {resp9.json()}')

    # Test preview_order via MCP
    resp10 = client.post('/mcp/', json={'method': 'preview_order', 'params': {'confirmation_id': ''}, 'id': 'test'})
    print(f'MCP preview_order: {resp10.status_code} - {resp10.json()}')

    # Test cancel_order via MCP
    resp11 = client.post('/mcp/', json={'method': 'cancel_order', 'params': {'order_id': ''}, 'id': 'test'})
    print(f'MCP cancel_order: {resp11.status_code} - {resp11.json()}')

print('\nAll MCP tests completed!')