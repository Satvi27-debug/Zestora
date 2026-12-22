import React, { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Link, useNavigate } from 'react-router-dom'
import './App.css'

// API backend base URL
const API_BASE = 'http://localhost:8000'

// Types
type Diet = 'veg' | 'nonveg' | 'jain' | 'eggetarian'
type User = {
  id: string
  name: string
  email: string
  diet: Diet
  allergens: string[]
  budget: number
  login: (email: string, password: string) => void
  logout: () => void
}

// ─── API Helper ────────────────────────────────────────────────────────────
async function api(endpoint: string, options: RequestInit = {}) {
  const url = new URL(`${API_BASE}${endpoint}`)
  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })
  if (!response.ok) {
    const err = await response.json().catch(() => ({}))
    throw new Error(err.detail || `HTTP ${response.status}`)
  }
  return response.json()
}

// ─── Auth Context ──────────────────────────────────────────────────────────
type AuthContextValue = {
  user: User | null
  login: (email: string, password: string) => void
  logout: () => void
  registering: boolean
  register: (email: string, password: string, name: string) => void
}

const AuthContext = React.createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [registering, setRegistering] = useState(false)

  const login = async (email: string, password: string) => {
    try {
      const data = await api('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      })
      localStorage.setItem('zestora_user', JSON.stringify({ id: data.user_id, token: data.token }))
      setUser({ id: data.user_id, name: data.user_id.split('-')[0] || 'User', email, diet: 'veg' as Diet, allergens: [], budget: 500 })
    } catch (e) {
      alert('Login failed: ' + (e as Error).message)
    }
  }

  const register = async (email: string, password: string, name: string) => {
    setRegistering(true)
    try {
      await api('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({ name, email, password, city: 'Hyderabad' }),
      })
      alert('Registration successful! Please login.')
    } catch (e) {
      alert('Registration failed: ' + (e as Error).message)
    } finally {
      setRegistering(false)
    }
  }

  const logout = () => {
    localStorage.removeItem('zestora_user')
    setUser(null)
  }

  // Check stored user on mount
  useEffect(() => {
    const stored = localStorage.getItem('zestora_user')
    if (stored) {
      const parsed = JSON.parse(stored)
      setUser({ id: parsed.id, name: 'User', email: parsed.email || '', diet: 'veg' as Diet, allergens: [], budget: 500 })
    }
  }, [])

  return (
    <AuthContext.Provider value={{ user, login, logout, registering, register }}>
      {children}
    </AuthContext.Provider>
  )
}

export useAuth = () => React.useContext(AuthContext)

// ─── Pages ─────────────────────────────────────────────────────────────────

function HomePage() {
  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-8">
      <div className="text-center">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">Zestora</h1>
        <p className="text-lg text-gray-600">
          AI-native food ordering ecosystem
        </p>
        <Link to="/restaurants" className="mt-6 px-6 py-3 bg-primary text-white rounded-md text-sm font-medium">
          Browse Restaurants
        </Link>
      </div>
    </div>
  )
}

function RestaurantsPage({ navigate }: { navigate: ReturnType<typeof useNavigate> }) {
  const [diet, setDiet] = useState<Diet>('veg')
  const [city, setCity] = useState<string>('')
  const [cuisine, setCuisine] = useState<string>('')
  const [restaurants, setRestaurants] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchRestaurants()
  }, [diet, city, cuisine])

  const fetchRestaurants = async () => {
    try {
      setLoading(true)
      const response = await fetch(`${API_BASE}/api/restaurants?city=${encodeURIComponent(city)}&cuisine=${encodeURIComponent(cuisine)}`)
      const data = await response.json()
      setRestaurants(data)
      setError(null)
    } catch (e) {
      setError('Failed to load restaurants')
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="p-4">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">Restaurants</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <button onClick={() => setDiet('veg')} className={`
            px-3 py-1 rounded-md text-sm ${diet === 'veg' ? 'bg-primary text-white' : 'text-gray-600 hover:bg-gray-100'}
          `}>Veg</button>
          <button onClick={() => setDiet('jain')} className={`
            px-3 py-1 rounded-md text-sm ${diet === 'jain' ? 'bg-primary text-white' : 'text-gray-600 hover:bg-gray-100'}
          `}>Jain</button>
          <button onClick={() => setDiet('eggetarian')} className={`
            px-3 py-1 rounded-md text-sm ${diet === 'eggetarian' ? 'bg-primary text-white' : 'text-gray-600 hover:bg-gray-100'}
          `}>Egg</button>
          <button onClick={() => setDiet('nonveg')} className={`
            px-3 py-1 rounded-md text-sm ${diet === 'nonveg' ? 'bg-primary text-white' : 'text-gray-600 hover:bg-gray-100'}
          `}>Non-Veg</button>
        </div>
        <div className="mt-4 grid grid-cols-2 gap-2">
          <input
            type="text"
            placeholder="City (e.g. Bengaluru)"
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="border rounded p-2"
          />
          <input
            type="text"
            placeholder="Cuisine"
            value={cuisine}
            onChange={(e) => setCuisine(e.target.value)}
            className="border rounded p-2"
          />
        </div>
      </div>

      {loading && <p className="text-gray-500">Loading...</p>}
      {error && <p className="text-red-500 mt-2">Error: {error}</p>}
      {!loading && !error && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {restaurants.map((r) => (
            <div
              key={r.id}
              onClick={() => navigate(`/menu/${r.id}`)}
              className="group border rounded-lg p-4 hover:shadow-md transition-shadow"
            >
              <h3 className="text-xl font-medium text-gray-900">{r.name}</h3>
              <p className="text-sm text-gray-500">{r.cuisine || 'All cuisine'} • {r.price_band ? `₹${r.price_band}` : 'Price TBD'}</p>
              <p className="text-sm text-gray-500">{r.city || 'City TBD'}</p>
            </div>
          ))}
          {restaurants.length === 0 && <p className="text-gray-400 col-span-full">No restaurants found</p>}
        </div>
      )}
    </div>
  )
}

function MenuPage({ navigate, params }: { navigate: ReturnType<useNavigate>; params: { restaurantId: string } }) {
  const [dishes, setDishes] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [diet, setDiet] = useState<Diet>('veg')
  const [cartCount, setCartCount] = useState(0)

  const { user } = useAuth()

  useEffect(() => {
    fetchDishes()
  }, [params.restaurantId, diet, user])

  const fetchDishes = async () => {
    try {
      setLoading(true)
      const response = await fetch(`${API_BASE}/api/menus/${params.restaurantId}`, {
        headers: user ? { Authorization: `Bearer dummy-token` } : {},
      })
      const data = await response.json()
      setDishes(data)
      setLoading(false)
    } catch (e) {
      setError('Failed to load menu')
      console.error(e)
      setLoading(false)
    }
  }

  const addToCart = async (dishId: string, name: string, price: number) => {
    if (!user) {
      alert('Please login first')
      return
    }
    try {
      await fetch(`${API_BASE}/api/cart/add`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dish_id: dishId, quantity: 1 }),
      })
      // Update cart count from MCP or just increment
      setCartCount(prev => prev + 1)
      alert(`${name} added to cart!`)
    } catch (e) {
      alert('Failed to add to cart: ' + (e as Error).message)
    }
  }

  return (
    <div className="p-4">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">
          {error ? 'Error' : 'Menu'} for Restaurant {params.restaurantId}
        </h2>
        {error && <p className="text-red-500">Error: {error}</p>}
        {loading && <p className="text-gray-500">Loading dishes...</p>}
        {!loading && !error && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {dishes.map((d) => {
              const isJainSafe = d.jain_friendly
              const isVeg = d.veg_type === 'veg'
              const safeForDiet =
                (diet === 'veg' && isVeg) ||
                (diet === 'jain' && isJainSafe) ||
                (diet === 'eggetarian' && d.veg_type !== 'nonveg') ||
                (diet === 'nonveg')
              
              return safeForDiet ? (
                <div
                  key={d.id}
                  className="group border rounded-lg p-4 hover:shadow-md transition-shadow"
                >
                  <h3 className="text-lg font-medium text-gray-900">{d.name}</h3>
                  <p className="text-sm text-gray-500">₹{d.price} • {d.prep_minutes}min • {d.spi ce_level ? `Spice: ${d.spice_level}` : ''}</p>
                  <p className="text-xs text-gray-400">Jain-friendly: {d.jain_friendly ? 'Yes' : 'No'}</p>
                  <button
                    onClick={() => addToCart(d.id, d.name, d.price)}
                    className="mt-2 px-3 py-1 bg-primary text-white rounded-md text-sm disabled:opacity-50"
                    {disabled: !safeForDiet}
                  >
                    Add to Cart
                  </button>
                </div>
              ) : null
            })}
            {dishes.length === 0 && <p className="text-gray-400 col-span-full">No dishes found</p>}
            {!dishes.some(d => safeForDiet) && <p className="text-red-500 mt-2">No dishes available for your diet</p>}
          </div>
        )}
      </div>
    </div>
  )
}

function CartPage() {
  const [cartItems, setCartItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const { user } = useAuth()

  useEffect(() => {
    // Mock cart data - in real app would fetch from MCP or API
    const mockItems = [
      { id: 'D0001', name: 'Mysore Masala Dosa', price: 343, quantity: 1 },
    ]
    setCartItems(mockItems)
    setTotal(mockItems.reduce((sum, item) => sum + item.price * item.quantity, 0))
    setLoading(false)
  }, [user])

  return (
    <div className="p-4">
      <h2 className="text-2xl font-bold text-gray-900 mb-4">Cart</h2>
      {loading && <p className="text-gray-500">Loading cart...</p>}
      {!loading && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {cartItems.map((item) => (
            <div key={item.id} className="border rounded p-3">
              <h3 className="font-medium">{item.name}</h3>
              <p className="text-sm">₹{item.price} × {item.quantity}</p>
              <p className="font-bold">₹{item.price * item.quantity} total</p>
            </div>
          ))}
          {cartItems.length === 0 && <p>Cart is empty</p>}
        </div>
        <div className="mt-6">
          <p className="text-lg font-bold">Total: ₹{total}</p>
          <button
            onClick={() => alert('Order placement coming soon!')}
            className="mt-4 px-6 py-3 bg-primary text-white rounded-md text-lg"
          >
            Place Order
          </button>
        </div>
      )}
    </div>
  )
}

function OrdersPage() {
  return (
    <div className="p-4">
      <h2 className="text-2xl font-bold text-gray-900 mb-4">Order History</h2>
      <p className="text-gray-500">Order history coming soon!</p>
      <Link to="/restaurants" className="mt-4 btn-back">Back to Restaurants</Link>
    </div>
  )
}

function NotFoundPage() {
  return (
    <div className="p-8 text-center">
      <h1 className="text-4xl font-bold text-gray-900">404</h1>
      <p className="text-gray-500">Page not found</p>
      <Link to="/">Go Home</Link>
    </div>
  )
}

// ─── App ───────────────────────────────────────────────────────────────────
export default function App() {
  const navigate = useNavigate()
  const { user } = useAuth()

  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        <nav className="bg-white border-b shadow-sm">
          <div className="max-w-7xl mx-auto px-6 py-4">
            <div className="flex items-center justify-between">
              <Link to="/" className="text-xl font-bold text-primary">Zestora</Link>
              {user ? (
                <>
                  <span className="text-gray-600">Hello, {user.name}</span>
                  <button
                    onClick={() => {
                      localStorage.removeItem('zestora_user')
                    setUser(null)
                  } className="text-sm text-red-600 hover:underline">
                    Logout
                  </button>
                </>
              ) : (
                <>
                  <Link to="/login" className="ml-3 text-sm text-gray-600 hover:underline">Login</Link>
                  <Link to="/register" className="ml-3 text-sm text-blue-600 hover:underline">Register</Link>
                }
              )}
            </div>
          </div>
        </nav>

        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/restaurants" element={<RestaurantsPage />} />
          <Route path="/menu/:restaurantId" element={<MenuPage />} />
          <Route path="/cart" element={<CartPage />} />
          <Route path="/orders" element={<OrdersPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </div>
    </Router>
  )
}