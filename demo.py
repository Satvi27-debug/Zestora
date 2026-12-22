#!/usr/bin/env python3
import sys
sys.path.insert(0, r"C:\Users\badam giridhar\Desktop\Zestora")

from fastapi.testclient import TestClient
from backend.api.app import app, init_db

init_db()
client = TestClient(app)

print('=== ZESTORA BACKEND LIVE DEMO ===')
print()

# 1. Register
resp = client.post('/api/auth/register', json={'name': 'Alice', 'email': 'alice@zestora.com', 'password': 'password123', 'city': 'Hyderabad'})
print(f'1. Register: {resp.status_code} -> {resp.json()}')

# 2. Login
resp = client.post('/api/auth/login', json={'email': 'alice@zestora.com', 'password': 'password123'})
token = resp.json()['token']
print(f'2. Login: {resp.status_code} -> Got token')

# 3. Eval token
resp = client.post('/api/eval/token', json={'diet': 'jain', 'allergens': ['peanuts'], 'city': 'Bengaluru', 'budget': 500})
eval_token = resp.json()['token']
print(f'3. Eval token: {resp.status_code} -> diet=jain, allergens=[peanuts]')

# 4. Restaurants list (using eval token)
client.headers = {'Authorization': f'Bearer {eval_token}'}
resp = client.get('/api/restaurants')
print(f'4. Restaurants list: {resp.status_code} -> {len(resp.json())} restaurants')

# 5. Menu for first restaurant
if resp.status_code == 200 and len(resp.json()) > 0:
    first_r = resp.json()[0]
    rid = first_r["id"]
    rname = first_r["name"]
    resp2 = client.get(f'/api/menus/{rid}')
    dishes = resp2.json()
    veg_dishes = [d for d in dishes if d['veg_type'] == 'veg']
    jain_safe = [d for d in dishes if d['jain_friendly']]
    print(f'5. Menu for {rname}: {len(dishes)} dishes ({len(veg_dishes)} veg, {len(jain_safe)} Jain-safe)')
    if jain_safe:
        print(f'   Jain-safe dish: {jain_safe[0]["name"]} ({jain_safe[0]["price"]})')

# 6. Search
resp3 = client.post('/api/search', json={'city': 'Bengaluru', 'cuisine': 'South Indian', 'max_budget': 3})
print(f'6. Search (South Indian, max_budget=3): {resp3.status_code} -> {len(resp3.json())} results (budget-filtered)')

# 7. Cart add
if resp2.status_code == 200 and len(dishes) > 0:
    veg_dish = veg_dishes[0]
    did = veg_dish["id"]
    resp4 = client.post('/api/cart/add', json={'dish_id': did, 'quantity': 2})
    print(f'7. Add to cart: {resp4.status_code} -> {resp4.json()[ "restaurant_name"]}, {resp4.json()[ "total"]} total')

# 8. View cart
resp5 = client.get('/api/cart/view')
print(f'8. View cart: {resp5.status_code} -> {resp5.json()[ "total"]} total, {len(resp5.json()[ "items"])} items')

# 9. Health check
resp6 = client.get('/health')
print(f'9. Health: {resp6.status_code} -> {resp6.json()}')

# 10. Root
resp7 = client.get('/')
print(f'10. Root: {resp7.status_code} -> {resp7.json()}')

print()
print('=== ALL DEMO COMPLETE ===')