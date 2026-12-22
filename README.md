# Zestora - Food Ordering Platform

Full-stack commerce platform for user-facing food ordering with AI-native features.

## Architecture

### Frontend
- **React + Vite** application running on `localhost:5173`
- Interactive UI for restaurant search, menu browsing, cart management, and order placement
- Dietary restriction filtering (veg, jain, eggetarian, nonveg)
- Allergen safety checks via set intersection

### Backend
- **FastAPI** application running on `localhost:8000`
- 24 functional API routes (auth, restaurants, menus, search, cart, orders)
- SQLAlchemy + SQLite database
- Haversine distance calculation for ETA
- Budget validation and dietary restriction filtering

### MCP Server
- **Streamable HTTP** transport with bearer token authentication
- 8 tool handlers via `POST /mcp/` endpoint
- Connects to the same SQLite database

## Data

- **120 restaurants** across 6 cities (Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, Pune)
- **3,000 dishes** with dietary flags (veg, jain, eggetarian, nonveg)
- Spice levels, allergens, prices, prep times
- Restaurant price bands (1-4)

## API Endpoints

### Auth
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `POST /api/eval/token` - Evaluate bearer token

### Restaurants
- `GET /api/restaurants` - List restaurants with filters (city, cuisine, diet)
- `GET /api/restaurants/{id}` - Get restaurant details

### Menus
- `GET /api/menus/{restaurantId}` - Get menu with dietary filtering
- Supports filters: `?diet=veg&city=Bengaluru`

### Cart
- `POST /api/cart/add` - Add dish to cart
- `GET /api/cart/view` - View cart

### MCP
- `POST /mcp/` - 8 tool handlers with bearer token auth

## Deployment

- **Frontend**: Vercel (Vite React app)
- **Backend**: Render (FastAPI + SQLAlchemy)
- **Database**: Supabase (PostgreSQL)

## Quick Start

```bash
# Backend
cd backend
python -m app.py

# Frontend  
cd frontend
npm install
npm run dev  # runs on http://localhost:5173
```

## Development

- Data import: 120 restaurants, 3000 dishes validated
- Dietary restriction filtering: veg, jain, eggetarian
- Allergen safety checks via set intersection
- Order lifecycle management
- JSON schema compatibility for MCP protocol