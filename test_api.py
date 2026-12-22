#!/usr/bin/env python3
import sys
sys.path.insert(0, r"C:\Users\badam giridhar\Desktop\Zestora")

from fastapi.testclient import TestClient
from backend.api.app import app, init_db

init_db()
client = TestClient(app)

# Test registration
resp = client.post("/api/auth/register", json={"name": "Test User", "email": "test@zestora.com", "password": "password123", "city": "Hyderabad"})
print(f"Register: {resp.status_code} - {resp.json()}")

# Test login
resp = client.post("/api/auth/login", json={"email": "test@zestora.com", "password": "password123"})
print(f"Login: {resp.status_code} - {resp.json()}")

# Test eval token
resp = client.post("/api/eval/token", json={"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500})
print(f"Eval token: {resp.status_code} - {resp.json()}")

# Test listing restaurants (no auth needed for basic list)
resp = client.get("/api/restaurants")
print(f"Restaurants: {resp.status_code} - {len(resp.json())} restaurants")

# Test getting menu
if resp.status_code == 200 and len(resp.json()) > 0:
    first_r = resp.json()[0]
    resp2 = client.get(f"/api/menus/{first_r['id']}")
    print(f"Menu for {first_r['name']}: {resp2.status_code} - {len(resp2.json())} dishes")

# Test search
resp = client.post("/api/search", json={"city": "Bengaluru", "cuisine": "South Indian"})
print(f"Search: {resp.status_code} - {len(resp.json())} results")

# Test cart operations with eval token
token_resp = client.post("/api/eval/token", json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000})
token = token_resp.json()["token"]
client.headers = {"Authorization": f"Bearer {token}"}

# Add dish to cart - need a dish ID from the data import
# Let's first check what restaurants/dishes exist
resp = client.get("/api/restaurants")
if resp.status_code == 200 and len(resp.json()) > 0:
    # Try adding a dish - we need to know dish IDs
    # Let's view the first restaurant's menu
    first_r = resp.json()[0]
    menu_resp = client.get(f"/api/menus/{first_r['id']}")
    if menu_resp.status_code == 200 and len(menu_resp.json()) > 0:
        first_dish = menu_resp.json()[0]
        print(f"First dish: {first_dish}")
        # Add dish to cart
        resp = client.post("/api/cart/add", json={"dish_id": first_dish['id'], "quantity": 1})
        print(f"Add to cart: {resp.status_code} - {resp.json()}")
    
    # View cart
    resp = client.get("/api/cart/view")
    print(f"View cart: {resp.status_code} - {resp.json()}")

# Test profile update (no auth needed in simplified mode)
resp = client.post("/api/profile", json={"name": "Updated User", "city": "Chennai"})
print(f"Profile: {resp.status_code} - {resp.json()}")

print("\nAll basic tests completed!")