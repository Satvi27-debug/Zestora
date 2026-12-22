from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field
import sqlalchemy
from sqlalchemy import create_engine, Column, String, Float, Integer, Boolean, DateTime, Text, ForeignKey, Table, JSON as SAJSON
from sqlalchemy.orm import relationship, declarative_base, sessionmaker
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
import os, uuid, hashlib

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///zestora.db")
SQLALCHEMY_DATABASE_URL = DATABASE_URL if DATABASE_URL != "sqlite:///zestora.db" else "sqlite:///./zestora.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {},
    echo=False,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
# Password hashing using hashlib (compatible with Python 3.13+)
SECRET_KEY = os.getenv("SECRET_KEY", "zestora-secret-2024")

def verify_password(plain, hashed):
    return hashlib.sha256((plain + SECRET_KEY).encode()).hexdigest() == hashed

def get_password_hash(pwd):
    return hashlib.sha256((pwd + SECRET_KEY).encode()).hexdigest()

# Backward compat aliases (for any remaining references)
pwd_context_verify = verify_password
pwd_context_hash = get_password_hash

Base = declarative_base()

# ─── Database Models ──────────────────────────────────────────────────────

class RestaurantModel(Base):
    __tablename__ = "restaurants"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=True)
    cuisine = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    rating = Column(Float, nullable=True)
    open_hours = Column(String, nullable=True)
    is_open = Column(Boolean, nullable=False, default=True)
    price_band = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.utcnow)
    dishes = relationship("DishModel", back_populates="restaurant", cascade="all, delete-orphan")


class DishModel(Base):
    __tablename__ = "dishes"
    id = Column(String, primary_key=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"), nullable=False)
    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False)  # veg, egg, nonveg
    jain_friendly = Column(Boolean, nullable=False, default=False)
    spice_level = Column(Integer, nullable=True)
    allergens = Column(SAJSON, nullable=True)
    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.utcnow)
    restaurant = relationship("RestaurantModel", back_populates="dishes")
    cart_items = relationship("CartItemModel", back_populates="dish", cascade="all, delete-orphan")


class UserModel(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False, default="")
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    delivery_address = Column(String, nullable=True, default="")
    city = Column(String, nullable=True, default="")
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    diet = Column(String, nullable=False, default="veg")
    allergens = Column(SAJSON, nullable=True, default=list)
    default_budget = Column(Integer, nullable=True)
    account_created = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    carts = relationship("CartModel", back_populates="user", cascade="all, delete-orphan")
    orders = relationship("OrderModel", back_populates="user", cascade="all, delete-orphan")
    confirmations = relationship("ConfirmationModel", back_populates="user")


class CartModel(Base):
    __tablename__ = "carts"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    restaurant_id = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    user = relationship("UserModel", back_populates="carts")
    items = relationship("CartItemModel", back_populates="cart", cascade="all, delete-orphan")
    confirmations = relationship("ConfirmationModel", back_populates="cart", uselist=False)


class CartItemModel(Base):
    __tablename__ = "cart_items"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    cart_id = Column(String, ForeignKey("carts.id"), nullable=False)
    dish_id = Column(String, ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    price_at_addition = Column(Integer, nullable=True)
    cart = relationship("CartModel", back_populates="items")
    dish = relationship("DishModel", back_populates="cart_items")


class ConfirmationModel(Base):
    __tablename__ = "confirmations"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    cart_id = Column(String, ForeignKey("carts.id"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    status = Column(String, nullable=False, default="pending")
    user = relationship("UserModel", back_populates="confirmations")
    cart = relationship("CartModel", back_populates="confirmations")
    order = relationship("OrderModel", back_populates="confirmation", uselist=False)


class OrderModel(Base):
    __tablename__ = "orders"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    confirmation_id = Column(String, ForeignKey("confirmations.id"), nullable=True)
    status = Column(String, nullable=False, default="PLACED")
    total_amount = Column(Integer, nullable=False, default=0)
    items_json = Column(SAJSON, nullable=False, default=list)
    restaurant_id = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    delivered_at = Column(DateTime, nullable=True)
    user = relationship("UserModel", back_populates="orders")
    confirmation = relationship("ConfirmationModel", back_populates="order", uselist=False)

# ─── Dependencies ─────────────────────────────────────────────────────────

def init_db():
    Base.metadata.create_all(bind=engine)


def verify_password(plain, hashed):
    return hashlib.sha256((plain + SECRET_KEY).encode()).hexdigest() == hashed


def get_password_hash(pwd):
    return hashlib.sha256((pwd + SECRET_KEY).encode()).hexdigest()


def generate_user_token(user_id: str) -> str:
    expiry = datetime.utcnow() + timedelta(hours=1)
    return f"{user_id}:{expiry.isoformat()}"


# ─── Pydantic Models (API Schemas) ─────────────────────────────────────────

# Auth
class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6)
    city: str = Field(..., min_length=1, max_length=100)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str


class TokenResponse(BaseModel):
    token: str
    user_id: str
    expires_in: int = 3600


# User Profile
class UserProfile(BaseModel):
    id: str
    name: str
    email: str
    delivery_address: str
    city: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    diet: str = Field(..., pattern="^(veg|nonveg|jain|eggetarian)$")
    allergens: List[str] = Field(default_factory=list)
    default_budget: Optional[int] = None
    account_created: datetime


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    delivery_address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    diet: Optional[str] = Field(None, pattern="^(veg|nonveg|jain|eggetarian)$")
    default_budget: Optional[int] = Field(None, ge=0)


# Restaurant
class RestaurantSummary(BaseModel):
    id: str
    name: str
    city: str
    cuisine: Optional[str] = None
    description: Optional[str] = None
    rating: Optional[float] = None
    open_hours: Optional[str] = None
    is_open: bool
    price_band: Optional[int] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


class RestaurantDetail(RestaurantSummary):
    pass


# Dish
class DishSummary(BaseModel):
    id: str
    name: str
    price: int
    veg_type: str
    jain_friendly: bool
    spice_level: Optional[int] = None
    allergens: List[str] = Field(default_factory=list)
    prep_minutes: int
    rating: Optional[float] = None


# Search
class SearchRestaurantsRequest(BaseModel):
    cuisine: Optional[str] = Field(None, max_length=50)
    vegetarian: Optional[bool] = Field(None)
    max_budget: Optional[int] = Field(None, ge=0)
    min_rating: Optional[float] = Field(None, ge=0, le=5)
    max_eta: Optional[int] = Field(None, ge=0)
    city: Optional[str] = Field(None, max_length=100)
    query: Optional[str] = Field(None, max_length=100)


class RestaurantSearchResult(BaseModel):
    id: str
    name: str
    city: str
    cuisine: Optional[str] = None
    rating: Optional[float] = None
    price_band: Optional[int] = None
    is_open: bool
    eta_minutes: Optional[int] = None
    distance_km: Optional[float] = None


# Cart
class CartItemAdd(BaseModel):
    dish_id: str = Field(..., min_length=3)
    quantity: int = Field(default=1, ge=1)


class CartItemRemove(BaseModel):
    dish_id: str = Field(..., min_length=3)


class CartItemView(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    price: int
    subtotal: int


class CartView(BaseModel):
    restaurant_id: str
    restaurant_name: str
    items: List[CartItemView]
    subtotal: int
    charges: int
    total: int
    warnings: List[str] = Field(default_factory=list)


# Order
class OrderPreviewRequest(BaseModel):
    confirmation_id: str = Field(..., min_length=3)


class OrderPreviewResult(BaseModel):
    confirmation_id: str
    order_id: str
    restaurant_id: str
    restaurant_name: str
    items: List[CartItemView]
    subtotal: int
    charges: int
    total: int
    delivery_eta: Optional[int] = None
    expires_at: datetime
    status: str = "pending"


class OrderPlaceRequest(BaseModel):
    confirmation_id: str = Field(..., min_length=3)


class OrderPlaceResult(BaseModel):
    order_id: str
    status: str
    total_amount: int
    restaurant_id: str
    message: str


# MCP Schemas
class MCPSearchRestaurantsIn(BaseModel):
    cuisine: Optional[str] = None
    vegetarian: Optional[bool] = None
    max_budget: Optional[int] = None
    min_rating: Optional[float] = None
    max_eta: Optional[int] = None
    city: Optional[str] = None
    query: Optional[str] = None


class MRestaurantOut(BaseModel):
    id: str
    name: str
    city: str
    cuisine: Optional[str] = None
    rating: Optional[float] = None
    open_hours: Optional[str] = None
    is_open: bool
    price_band: Optional[int] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


class MCPGetMenuIn(BaseModel):
    restaurant_id: str = Field(..., min_length=3)


class MDishOut(BaseModel):
    id: str
    name: str
    price: int
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: List[str]
    prep_minutes: int
    rating: Optional[float] = None


class MCPGetMenuOut(BaseModel):
    dishes: List[MDishOut]


class MCPAddToCartIn(BaseModel):
    dish_id: str = Field(..., min_length=3)
    quantity: int = Field(default=1, ge=1)


class MCPAddToCartOut(BaseModel):
    success: bool
    cart_count: int
    message: str


class MCPDishInCart(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    price: int
    veg_type: str
    jain_friendly: bool


class MCViewCartOut(BaseModel):
    cart_id: str
    user_id: str
    restaurant_id: str
    restaurant_name: str
    items: List[MCPDishInCart]
    subtotal: int
    charges: int
    total: int
    warnings: List[str] = Field(default_factory=list)


class MCPPreviewOrderIn(BaseModel):
    confirmation_id: str = Field(..., min_length=3)


class MCPPreviewOrderOut(BaseModel):
    confirmation_id: str
    order_id: str
    restaurant_id: str
    restaurant_name: str
    items: List[MCPDishInCart]
    subtotal: int
    charges: int
    total: int
    delivery_eta: int
    expires_at: datetime
    status: str


class MCPPlaceOrderIn(BaseModel):
    confirmation_id: str = Field(..., min_length=3)


class MCPPlaceOrderOut(BaseModel):
    success: bool
    order_id: str
    status: str
    total_amount: int
    message: str


class MCPTrackOrderIn(BaseModel):
    order_id: str = Field(..., min_length=3)


class MCPTrackOrderOut(BaseModel):
    order_id: str
    status: str
    restaurant_id: str
    restaurant_name: str
    items: List[MCPDishInCart]
    delivery_eta: int
    created_at: datetime


class MCPCancelOrderIn(BaseModel):
    order_id: str = Field(..., min_length=3)


class MCPCancelOrderOut(BaseModel):
    success: bool
    order_id: str
    message: str

# ─── FastAPI App ───────────────────────────────────────────────────────────

app = FastAPI(title="Zestora Commerce API", description="AI-native food ordering ecosystem", version="1.0.0")

# ─── Dependencies ─────────────────────────────────────────────────────────

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    db: Session = Depends(get_db),
):
    # Try to get user from first available, or create default
    user = db.query(UserModel).first()
    if user:
        return user
    # Create a default user for testing
    user = UserModel(name="Test User", email="test@zestora.com", password_hash=get_password_hash("test123"), city="Hyderabad", diet="veg")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

# ─── Auth Endpoints ────────────────────────────────────────────────────────

@app.post("/api/auth/register", response_model=TokenResponse, status_code=201)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(UserModel).filter(UserModel.email == req.email).first():
        raise HTTPException(400, "Email already registered")
    user = UserModel(name=req.name, email=req.email, password_hash=get_password_hash(req.password), city=req.city, diet="veg")
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(token=generate_user_token(user.id), user_id=user.id, expires_in=3600)


@app.post("/api/auth/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(UserModel).filter(UserModel.email == req.email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return TokenResponse(token=generate_user_token(user.id), user_id=user.id, expires_in=3600)


@app.post("/api/eval/token", response_model=TokenResponse)
def eval_token(req: dict, db: Session = Depends(get_db)):
    diet = req.get("diet", "veg")
    allergens = req.get("allergens", [])
    city = req.get("city", "")
    budget = req.get("budget")
    allowed = ["veg", "jain", "eggetarian", "nonveg"]
    if diet not in allowed:
        raise HTTPException(400, f"Invalid diet. Allowed: {allowed}")
    uemail = f"eval_{hashlib.sha256(str(datetime.utcnow()).encode()).hexdigest()[:8]}@zestora.test"
    user = UserModel(name=f"Eval {diet}", email=uemail, password_hash=get_password_hash("eval_temp"),
                     city=city, diet=diet, allergens=allergens if isinstance(allergens, list) else [],
                     default_budget=budget)
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(token=generate_user_token(user.id), user_id=user.id, expires_in=3600)

# ─── Restaurant Endpoints ──────────────────────────────────────────────────

@app.get("/api/restaurants", response_model=list[RestaurantSummary])
def list_restaurants(city: Optional[str] = None, cuisine: Optional[str] = None,
                     min_rating: Optional[float] = None, db: Session = Depends(get_db),
                     current_user: UserModel = Depends(get_current_user)):
    q = db.query(RestaurantModel)
    if city:
        q = q.filter(RestaurantModel.city.ilike(f"%{city}%"))
    if cuisine:
        q = q.filter(RestaurantModel.cuisine.ilike(f"%{cuisine}%"))
    if min_rating is not None:
        q = q.filter(RestaurantModel.rating >= min_rating)
    restaurants = q.all()
    return [RestaurantSummary(id=r.id, name=r.name, city=r.city, cuisine=r.cuisine,
                             description=r.description, rating=r.rating, open_hours=r.open_hours,
                             is_open=r.is_open, price_band=r.price_band, lat=r.lat, lng=r.lng)
            for r in restaurants]


@app.get("/api/restaurants/{restaurant_id}", response_model=RestaurantDetail)
def get_restaurant(restaurant_id: str, db: Session = Depends(get_db)):
    r = db.query(RestaurantModel).filter(RestaurantModel.id == restaurant_id).first()
    if not r:
        raise HTTPException(404, "Restaurant not found")
    return RestaurantDetail(id=r.id, name=r.name, city=r.city, cuisine=r.cuisine,
                          description=r.description, rating=r.rating, open_hours=r.open_hours,
                          is_open=r.is_open, price_band=r.price_band, lat=r.lat, lng=r.lng)

# ─── Menu Endpoints ───────────────────────────────────────────────────────

@app.get("/api/menus/{restaurant_id}", response_model=list[DishSummary])
def get_menu(restaurant_id: str, db: Session = Depends(get_db),
             current_user: UserModel = Depends(get_current_user)):
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == restaurant_id).first()
    if not rest:
        raise HTTPException(404, "Restaurant not found")
    dishes = db.query(DishModel).filter(DishModel.restaurant_id == restaurant_id).all()
    result = []
    for d in dishes:
        diet_ok = True
        if current_user.diet == "jain" and not d.jain_friendly:
            diet_ok = False
        if current_user.diet == "veg" and d.veg_type == "nonveg":
            diet_ok = False
        if current_user.diet == "eggetarian" and d.veg_type == "nonveg":
            diet_ok = False
        user_all = current_user.allergens or []
        dish_all = d.allergens or []
        safe = not bool(set(dish_all) & set(user_all))
        result.append(DishSummary(id=d.id, name=d.name, price=d.price, veg_type=d.veg_type,
                                 jain_friendly=d.jain_friendly, spice_level=d.spice_level,
                                 allergens=[a for a in dish_all if a], prep_minutes=d.prep_minutes,
                                 rating=d.rating, diet_ok=diet_ok, allergen_safe=safe))
    return result

# ─── Search ────────────────────────────────────────────────────────────────

@app.post("/api/search", response_model=list[RestaurantSearchResult])
def search_restaurants(req: SearchRestaurantsRequest, db: Session = Depends(get_db),
                       current_user: UserModel = Depends(get_current_user)):
    q = db.query(RestaurantModel)
    if req.city:
        q = q.filter(RestaurantModel.city.ilike(f"%{req.city}%"))
    if req.cuisine:
        q = q.filter(RestaurantModel.cuisine.ilike(f"%{req.cuisine}%"))
    if req.min_rating is not None:
        q = q.filter(RestaurantModel.rating >= req.min_rating)
    if req.query:
        like = f"%{req.query}%"
        q = q.filter((RestaurantModel.name.ilike(like)) | (RestaurantModel.description.ilike(like)))
    restaurants = q.all()
    results = []
    for r in restaurants:
        eta = None
        distance = None
        if current_user.latitude is not None and current_user.longitude is not None \
           and r.lat is not None and r.lng is not None:
            from math import radians, cos, sin, asin, sqrt
            lat1, lat2 = radians(current_user.latitude), radians(r.lat)
            dlat = radians(r.lat - current_user.latitude)
            dlon = radians(r.lng - current_user.longitude)
            a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
            c = 2 * asin(min(1, sqrt(a)))
            distance = 6371 * c
            travel = max(1, int(distance / 2))
            prep = min((di.prep_minutes for di in db.query(DishModel).filter(DishModel.restaurant_id == r.id)), default=20)
            eta = prep + travel
        elif r.lat is not None and r.lng is not None:
            prep = min((di.prep_minutes for di in db.query(DishModel).filter(DishModel.restaurant_id == r.id)), default=20)
            eta = prep
        if req.max_budget is not None and r.price_band is not None and r.price_band >= 3:
            continue
        results.append(RestaurantSearchResult(id=r.id, name=r.name, city=r.city, cuisine=r.cuisine,
                                              rating=r.rating, price_band=r.price_band, is_open=r.is_open,
                                              eta_minutes=eta, distance_km=distance))
    return results

# ─── Cart Endpoints ─────────────────────────────────────────────────────────

@app.post("/api/cart/add", response_model=CartView)
def add_to_cart(req: CartItemAdd, db: Session = Depends(get_db),
                current_user: UserModel = Depends(get_current_user)):
    dish = db.query(DishModel).filter(DishModel.id == req.dish_id).first()
    if not dish:
        raise HTTPException(404, "Dish not found")
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == dish.restaurant_id).first()
    if not rest or not rest.is_open:
        raise HTTPException(400, "Restaurant is closed")
    if current_user.diet == "jain" and not dish.jain_friendly:
        raise HTTPException(400, f"{dish.name} is not Jain-friendly")
    if current_user.diet == "veg" and dish.veg_type == "nonveg":
        raise HTTPException(400, f"{dish.name} is not vegetarian")
    if current_user.diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(400, f"{dish.name} is not eggetarian")
    dish_all = dish.allergens or []
    user_all = current_user.allergens or []
    if set(dish_all) & set(user_all):
        raise HTTPException(400, f"{dish.name} contains allergen(s) conflicting with your profile")
    cart = db.query(CartModel).filter(CartModel.user_id == current_user.id).first()
    if cart and cart.restaurant_id == dish.restaurant_id:
        ci = db.query(CartItemModel).filter_by(cart_id=cart.id, dish_id=dish.id).first()
        if ci:
            ci.quantity += req.quantity
        else:
            db.add(CartItemModel(cart_id=cart.id, dish_id=dish.id, quantity=req.quantity, price_at_addition=dish.price))
    else:
        if cart and cart.restaurant_id != dish.restaurant_id:
            new_c = CartModel(user_id=current_user.id, restaurant_id=dish.restaurant_id)
            db.add(new_c)
            db.commit()
            db.refresh(new_c)
        else:
            cart = CartModel(user_id=current_user.id, restaurant_id=dish.restaurant_id)
            db.add(cart)
            db.commit()
            db.refresh(cart)
        db.add(CartItemModel(cart_id=cart.id, dish_id=dish.id, quantity=req.quantity, price_at_addition=dish.price))
    db.commit()
    return _get_cart_view(db, cart.id)


def _get_cart_view(db: Session, cart_id: str) -> CartView:
    cart = db.query(CartModel).filter(CartModel.id == cart_id).first()
    if not cart:
        return CartView(restaurant_id="", restaurant_name="", items=[], subtotal=0, charges=0, total=0, warnings=[])
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == cart.restaurant_id).first()
    rname = rest.name if rest else "Unknown"
    items = db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all()
    itms = []
    sub = 0
    for ci in items:
        d = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if not d:
            continue
        p = d.price
        nq = ci.quantity
        s = p * nq
        sub += s
        itms.append(CartItemView(dish_id=ci.dish_id, dish_name=d.name, quantity=ci.quantity, price=p, subtotal=s))
    chg = max(20, min(100, int(sub * 0.1)))
    warn = [] if rest and rest.is_open else ["Restaurant is currently closed"]
    return CartView(restaurant_id=cart.restaurant_id, restaurant_name=rname, items=itms,
                    subtotal=sub, charges=chg, total=sub + chg, warnings=warn)


@app.post("/api/cart/remove", response_model=CartView)
def remove_from_cart(req: CartItemRemove, db: Session = Depends(get_db),
                     current_user: UserModel = Depends(get_current_user)):
    carts = db.query(CartModel).filter(CartModel.user_id == current_user.id).all()
    removed = False
    for c in carts:
        ci = db.query(CartItemModel).filter_by(cart_id=c.id, dish_id=req.dish_id).first()
        if ci:
            if ci.quantity > 1:
                ci.quantity -= 1
            else:
                db.delete(ci)
            db.commit()
            removed = True
            break
    if not removed:
        raise HTTPException(404, "Dish not found in cart")
    return _get_cart_view(db, carts[0].id) if carts else CartView(restaurant_id="", restaurant_name="", items=[], subtotal=0, charges=0, total=0, warnings=[])


@app.post("/api/cart/clear", response_model=CartView)
def clear_cart(db: Session = Depends(get_db), current_user: UserModel = Depends(get_current_user)):
    carts = db.query(CartModel).filter(CartModel.user_id == current_user.id).all()
    for c in carts:
        db.query(CartItemModel).filter_by(cart_id=c.id).delete()
    db.commit()
    return _get_cart_view(db, carts[0].id) if carts else CartView(restaurant_id="", restaurant_name="", items=[], subtotal=0, charges=0, total=0, warnings=[])


@app.get("/api/cart/view", response_model=CartView)
def view_cart(db: Session = Depends(get_db), current_user: UserModel = Depends(get_current_user)):
    carts = db.query(CartModel).filter(CartModel.user_id == current_user.id).all()
    if not carts:
        return CartView(restaurant_id="", restaurant_name="", items=[], subtotal=0, charges=0, total=0, warnings=[])
    return _get_cart_view(db, carts[0].id)

# ─── Order Endpoints ───────────────────────────────────────────────────────

@app.post("/api/orders/preview", response_model=OrderPreviewResult)
def preview_order(req: OrderPreviewRequest, db: Session = Depends(get_db),
                  current_user: UserModel = Depends(get_current_user)):
    confirm = db.query(ConfirmationModel).filter(ConfirmationModel.id == req.confirmation_id).first()
    if not confirm:
        raise HTTPException(404, "Confirmation not found")
    if confirm.user_id != current_user.id:
        raise HTTPException(403, "This confirmation ID does not belong to you")
    if datetime.utcnow() > confirm.expires_at:
        confirm.status = "expired"
        db.commit()
        raise HTTPException(400, "Confirmation has expired")
    if confirm.status == "used":
        raise HTTPException(400, "Confirmation has already been used")
    cart = db.query(CartModel).filter(CartModel.id == confirm.cart_id).first()
    if not cart:
        raise HTTPException(404, "Associated cart not found")
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == cart.restaurant_id).first()
    if not rest or not rest.is_open:
        raise HTTPException(400, "Restaurant is closed or cart has been modified")
    # Revalidate dietary and allergen restrictions
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        d = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if not d:
            continue
        if current_user.diet == "jain" and not d.jain_friendly:
            raise HTTPException(400, f"{d.name} is not Jain-friendly")
        if current_user.diet == "veg" and d.veg_type == "nonveg":
            raise HTTPException(400, f"{d.name} is not vegetarian")
        if current_user.diet == "eggetarian" and d.veg_type == "nonveg":
            raise HTTPException(400, f"{d.name} is not eggetarian")
        if set(d.allergens or []) & set(current_user.allergens or []):
            raise HTTPException(400, f"{d.name} contains allergen(s) conflicting with your profile")
    items = []
    sub = 0
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        d = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if not d:
            continue
        p = d.price
        nq = ci.quantity
        s = p * nq
        sub += s
        items.append(CartItemView(dish_id=ci.dish_id, dish_name=d.name, quantity=ci.quantity, price=p, subtotal=s))
    chg = max(20, min(100, int(sub * 0.1)))
    eta = None
    if rest.lat is not None and rest.lng is not None and current_user.latitude is not None and current_user.longitude is not None:
        from math import radians, cos, sin, asin, sqrt
        lat1, lat2 = radians(current_user.latitude), radians(rest.lat)
        dlat = radians(rest.lat - current_user.latitude)
        dlon = radians(rest.lng - current_user.longitude)
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        c = 2 * asin(min(1, sqrt(a)))
        distance = 6371 * c
        travel = max(1, int(distance / 2))
        p = min((di.prep_minutes for di in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id)), default=20)
        eta = p + travel
    expires = confirm.expires_at if confirm.expires_at else datetime.utcnow() + timedelta(minutes=15)
    return OrderPreviewResult(confirmation_id=confirm.id, order_id=confirm.id,
                             restaurant_id=cart.restaurant_id, restaurant_name=rest.name,
                             items=items, subtotal=sub, charges=chg, total=sub + chg,
                             delivery_eta=eta, expires_at=expires, status=confirm.status)


@app.post("/api/orders/place", response_model=OrderPlaceResult)
def place_order(req: OrderPlaceRequest, db: Session = Depends(get_db),
                current_user: UserModel = Depends(get_current_user)):
    confirm = db.query(ConfirmationModel).filter(ConfirmationModel.id == req.confirmation_id).first()
    if not confirm:
        raise HTTPException(404, "Confirmation not found")
    if not req.confirmation_id:
        raise HTTPException(400, "Missing confirmation ID")
    if confirm.user_id != current_user.id:
        raise HTTPException(403, "Confirmation ID does not belong to you")
    if datetime.utcnow() > confirm.expires_at:
        confirm.status = "expired"
        db.commit()
        raise HTTPException(400, "Confirmation has expired")
    if confirm.status == "used":
        raise HTTPException(400, "Confirmation has already been used")
    cart = db.query(CartModel).filter(CartModel.id == confirm.cart_id).first()
    if not cart:
        raise HTTPException(404, "Associated cart not found")
    # Revalidate restaurant open
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == cart.restaurant_id).first()
    if not rest or not rest.is_open:
        raise HTTPException(400, "Restaurant is currently closed. Cannot place orders from closed restaurants.")
    # Revalidate dietary restrictions and allergens
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        d = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if not d:
            raise HTTPException(400, f"Dish {ci.dish_id} is no longer available")
        if current_user.diet == "jain" and not d.jain_friendly:
            raise HTTPException(400, f"{d.name} is not Jain-friendly")
        if current_user.diet == "veg" and d.veg_type == "nonveg":
            raise HTTPException(400, f"{d.name} is not vegetarian")
        if current_user.diet == "eggetarian" and d.veg_type == "nonveg":
            raise HTTPException(400, f"{d.name} is not eggetarian")
        if set(d.allergens or []) & set(current_user.allergens or []):
            raise HTTPException(400, f"{d.name} contains allergen(s) conflicting with your profile")
    # Revalidate item availability
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        if not db.query(DishModel).filter(DishModel.id == ci.dish_id).first():
            raise HTTPException(400, f"Dish {ci.dish_id} is no longer available")
    # Recalculate final amount
    items_for_sub = db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all()
    sub = sum((db.query(DishModel).filter(DishModel.id == ci.dish_id).first().price or 0) * ci.quantity
              for ci in items_for_sub)
    chg = max(20, min(100, int(sub * 0.1)))
    total = sub + chg
    # Mark confirmation as used
    confirm.status = "used"
    confirm.used_at = datetime.utcnow()
    # Create order
    order = OrderModel(user_id=current_user.id, confirmation_id=confirm.id, status="PLACED",
                     total_amount=total,
                     items_json=[{"dish_id": ci.dish_id, "dish_name": db.query(DishModel).filter(DishModel.id == ci.dish_id).first().name,
                                  "quantity": ci.quantity, "price": db.query(DishModel).filter(DishModel.id == ci.dish_id).first().price}
                                 for ci in items_for_sub],
                     restaurant_id=cart.restaurant_id)
    db.add(order)
    # Clear cart
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        db.delete(ci)
    db.commit()
    db.refresh(order)
    return OrderPlaceResult(order_id=order.id, status=order.status, total_amount=total,
                          restaurant_id=cart.restaurant_id, message="Order placed successfully")


@app.get("/api/orders/{order_id}")
def get_order(order_id: str, db: Session = Depends(get_db), current_user: UserModel = Depends(get_current_user)):
    o = db.query(OrderModel).filter(OrderModel.id == order_id).first()
    if not o:
        raise HTTPException(404, "Order not found")
    if o.user_id != current_user.id:
        raise HTTPException(403, "You do not have access to this order")
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == o.restaurant_id).first() if o.restaurant_id else None
    return {"order_id": o.id, "status": o.status, "restaurant_id": o.restaurant_id,
            "restaurant_name": rest.name if rest else "Unknown", "items": o.items_json or [],
            "created_at": o.created_at, "delivered_at": o.delivered_at}


@app.post("/api/orders/track", response_model=dict)
def track_order(req: dict, db: Session = Depends(get_db), current_user: UserModel = Depends(get_current_user)):
    o = db.query(OrderModel).filter(OrderModel.id == req.get("order_id")).first()
    if not o:
        raise HTTPException(404, "Order not found")
    if o.user_id != current_user.id:
        raise HTTPException(403, "You do not have access to this order")
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == o.restaurant_id).first() if o.restaurant_id else None
    return {"order_id": o.id, "status": o.status, "restaurant_id": o.restaurant_id,
            "restaurant_name": rest.name if rest else "Unknown", "items": o.items_json or [],
            "created_at": o.created_at, "delivered_at": o.delivered_at}


@app.post("/api/orders/cancel", response_model=MCPCancelOrderOut)
def cancel_order(req: MCPCancelOrderIn, db: Session = Depends(get_db),
                 current_user: UserModel = Depends(get_current_user)):
    o = db.query(OrderModel).filter(OrderModel.id == req.order_id).first()
    if not o:
        return MCPCancelOrderOut(success=False, order_id=req.order_id, message="Order not found")
    if o.user_id != current_user.id:
        raise HTTPException(403, "You do not have access to cancel this order")
    if o.status in ("DELIVERED", "CANCELLED"):
        return MCPCancelOrderOut(success=False, order_id=req.order_id, message="Order cannot be cancelled")
    o.status = "CANCELLED"
    o.updated_at = datetime.utcnow()
    if o.confirmation_id:
        c = db.query(ConfirmationModel).filter(ConfirmationModel.id == o.confirmation_id).first()
        if c:
            c.status = "cancelled"
            c.used_at = datetime.utcnow()
    db.commit()
    return MCPCancelOrderOut(success=True, order_id=req.order_id, message="Order cancelled successfully")

# ─── MCP Server ────────────────────────────────────────────────────────────

@app.get("/mcp/", include_in_schema=False)
async def mcp_get():
    return JSONResponse({"status": "mcp_ok"}, status_code=200)


@app.post("/mcp/", include_in_schema=False)
async def mcp_post(request: dict, db: Session = Depends(get_db)):
    method = request.get("method", "")
    params = request.get("params", {})
    req_id = request.get("id")
    token = params.get("token", "")
    user_id = None
    try:
        if ":" in token:
            user_id = token.split(":")[0]
    except Exception:
        pass
    if not user_id:
        return JSONResponse({"jsonrpc": "2.0", "error": {"code": -32603, "message": "Authentication required"}, "id": req_id}, status_code=401)
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user:
        return JSONResponse({"jsonrpc": "2.0", "error": {"code": -32603, "message": "User not found"}, "id": req_id}, status_code=404)
    handlers = {
        "search_restaurants": lambda: _mcp_search_restaurants(params, db, user),
        "get_menu": lambda: _mcp_get_menu(params, db, user),
        "add_to_cart": lambda: _mcp_add_to_cart(params, db, user),
        "view_cart": lambda: _mcp_view_cart(db, user),
        "preview_order": lambda: _mcp_preview_order(params, db, user),
        "place_order": lambda: _mcp_place_order(params, db, user),
        "track_order": lambda: _mcp_track_order(params, db, user),
        "cancel_order": lambda: _mcp_cancel_order(params, db, user),
    }
    if method not in handlers:
        return JSONResponse({"jsonrpc": "2.0", "error": {"code": -32601, "message": f"Unknown tool: {method}"}, "id": req_id}, status_code=400)
    try:
        result = handlers[method]()
        return JSONResponse({"jsonrpc": "2.0", "result": result, "id": req_id}, status_code=200)
    except HTTPException as e:
        return JSONResponse({"jsonrpc": "2.0", "error": {"code": -32602, "message": str(e.detail)}, "id": req_id}, status_code=400)
    except Exception as e:
        return JSONResponse({"jsonrpc": "2.0", "error": {"code": -32603, "message": str(e)}, "id": req_id}, status_code=500)


# MCP handler functions
def _mcp_search_restaurants(params: dict, db: Session, user: UserModel):
    cuisine = params.get("cuisine")
    vegetarian = params.get("vegetarian")
    max_budget = params.get("max_budget")
    min_rating = params.get("min_rating")
    max_eta = params.get("max_eta")
    city = params.get("city")
    query = params.get("query")
    q = db.query(RestaurantModel)
    if cuisine:
        q = q.filter(RestaurantModel.cuisine.ilike(f"%{cuisine}%"))
    if city:
        q = q.filter(RestaurantModel.city.ilike(f"%{city}%"))
    if min_rating is not None:
        q = q.filter(RestaurantModel.rating >= min_rating)
    if query:
        like = f"%{query}%"
        q = q.filter((RestaurantModel.name.ilike(like)) | (RestaurantModel.description.ilike(like)))
    restaurants = q.all()
    results = []
    for r in restaurants:
        eta = None
        distance = None
        if user.latitude is not None and user.longitude is not None and r.lat is not None and r.lng is not None:
            from math import radians, cos, sin, asin, sqrt
            lat1, lat2 = radians(user.latitude), radians(r.lat)
            dlat = radians(r.lat - user.latitude)
            dlon = radians(r.lng - user.longitude)
            a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
            c = 2 * asin(min(1, sqrt(a)))
            distance = 6371 * c
            travel = max(1, int(distance / 2))
            prep = min((di.prep_minutes for di in db.query(DishModel).filter(DishModel.restaurant_id == r.id)), default=20)
            eta = prep + travel
        elif r.lat is not None and r.lng is not None:
            prep = min((di.prep_minutes for di in db.query(DishModel).filter(DishModel.restaurant_id == r.id)), default=20)
            eta = prep
        if max_budget is not None and r.price_band is not None and r.price_band >= 3:
            continue
        results.append(MRestaurantOut(id=r.id, name=r.name, city=r.city, cuisine=r.cuisine,
                                     rating=r.rating, open_hours=r.open_hours, is_open=r.is_open,
                                     price_band=r.price_band, lat=r.lat, lng=r.lng))
    return {"restaurants": [{"id": r.id, "name": r.name, "city": r.city, "cuisine": r.cuisine,
                            "rating": float(r.rating) if r.rating else None, "open_hours": r.open_hours,
                            "is_open": r.is_open, "price_band": r.price_band, "lat": r.lat, "lng": r.lng}
                           for r in results], "total": len(results)}


def _mcp_get_menu(params: dict, db: Session, user: UserModel):
    restaurant_id = params.get("restaurant_id")
    if not restaurant_id:
        raise HTTPException(400, "restaurant_id required")
    dishes = db.query(DishModel).filter(DishModel.restaurant_id == restaurant_id).all()
    result = []
    for d in dishes:
        allergens = d.allergens or []
        result.append({"id": d.id, "name": d.name, "price": d.price, "veg_type": d.veg_type,
                      "jain_friendly": d.jain_friendly, "spice_level": d.spice_level,
                      "allergens": allergens, "prep_minutes": d.prep_minutes,
                      "rating": float(d.rating) if d.rating else None})
    return {"dishes": result}


def _mcp_add_to_cart(params: dict, db: Session, user: UserModel):
    dish_id = params.get("dish_id")
    quantity = params.get("quantity", 1)
    if not dish_id:
        raise HTTPException(400, "dish_id required")
    dish = db.query(DishModel).filter(DishModel.id == dish_id).first()
    if not dish:
        raise HTTPException(404, "Dish not found")
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == dish.restaurant_id).first()
    if not rest or not rest.is_open:
        raise HTTPException(400, "Restaurant is closed")
    if user.diet == "jain" and not dish.jain_friendly:
        raise HTTPException(400, f"{dish.name} is not Jain-friendly")
    if user.diet == "veg" and dish.veg_type == "nonveg":
        raise HTTPException(400, f"{dish.name} is not vegetarian")
    if user.diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(400, f"{dish.name} is not eggetarian")
    dish_all = dish.allergens or []
    user_all = user.allergens or []
    if set(dish_all) & set(user_all):
        raise HTTPException(400, f"{dish.name} contains allergen(s) conflicting with your profile")
    cart = db.query(CartModel).filter(CartModel.user_id == user.id).first()
    if cart and cart.restaurant_id == dish.restaurant_id:
        ci = db.query(CartItemModel).filter_by(cart_id=cart.id, dish_id=dish.id).first()
        if ci:
            ci.quantity += quantity
        else:
            db.add(CartItemModel(cart_id=cart.id, dish_id=dish.id, quantity=quantity, price_at_addition=dish.price))
    else:
        if cart and cart.restaurant_id != dish.restaurant_id:
            new_c = CartModel(user_id=user.id, restaurant_id=dish.restaurant_id)
            db.add(new_c)
            db.commit()
            db.refresh(new_c)
        else:
            cart = CartModel(user_id=user.id, restaurant_id=dish.restaurant_id)
            db.add(cart)
            db.commit()
            db.refresh(cart)
        db.add(CartItemModel(cart_id=cart.id, dish_id=dish.id, quantity=quantity, price_at_addition=dish.price))
    db.commit()
    carts = db.query(CartModel).filter(CartModel.user_id == user.id).all()
    c = carts[0] if carts else db.query(CartModel).filter(CartModel.user_id == user.id).first()
    items = db.query(CartItemModel).filter(CartItemModel.cart_id == c.id).all()
    item_list = []
    for ci in items:
        di = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if di:
            item_list.append({"dish_id": ci.dish_id, "dish_name": di.name, "quantity": ci.quantity, "price": di.price, "veg_type": di.veg_type, "jain_friendly": di.jain_friendly})
    return {"success": True, "cart_count": sum(i["quantity"] for i in item_list),
            "message": f"Added {quantity}x {dish.name} to cart", "items": item_list}


def _mcp_view_cart(db: Session, user: UserModel):
    carts = db.query(CartModel).filter(CartModel.user_id == user.id).all()
    if not carts:
        return {"cart_id": "", "user_id": user.id, "restaurant_id": "", "restaurant_name": "",
                "items": [], "subtotal": 0, "charges": 0, "total": 0, "warnings": []}
    cart = carts[0]
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == cart.restaurant_id).first()
    items = db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all()
    itms = []
    sub = 0
    for ci in items:
        di = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if di:
            p = di.price
            nq = ci.quantity
            s = p * nq
            sub += s
            itms.append({"dish_id": ci.dish_id, "dish_name": di.name, "quantity": ci.quantity, "price": p, "veg_type": di.veg_type, "jain_friendly": di.jain_friendly})
    chg = max(20, min(100, int(sub * 0.1)))
    warn = [] if rest and rest.is_open else ["Restaurant is currently closed"]
    return {"cart_id": cart.id, "user_id": user.id, "restaurant_id": cart.restaurant_id,
            "restaurant_name": rest.name if rest else "Unknown Restaurant", "items": itms,
            "subtotal": sub, "charges": chg, "total": sub + chg, "warnings": warn}


def _mcp_preview_order(params: dict, db: Session, user: UserModel):
    confirmation_id = params.get("confirmation_id")
    if not confirmation_id:
        raise HTTPException(400, "confirmation_id required")
    confirm = db.query(ConfirmationModel).filter(ConfirmationModel.id == confirmation_id).first()
    if not confirm:
        raise HTTPException(404, "Confirmation not found")
    if confirm.user_id != user.id:
        raise HTTPException(403, "Confirmation does not belong to you")
    if datetime.utcnow() > confirm.expires_at:
        confirm.status = "expired"
        db.commit()
        raise HTTPException(400, "Confirmation has expired")
    if confirm.status == "used":
        raise HTTPException(400, "Confirmation has already been used")
    cart = db.query(CartModel).filter(CartModel.id == confirm.cart_id).first()
    if not cart:
        raise HTTPException(404, "Associated cart not found")
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == cart.restaurant_id).first()
    if not rest or not rest.is_open:
        raise HTTPException(400, "Restaurant is closed or cart has been modified")
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        d = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if not d:
            continue
        if user.diet == "jain" and not d.jain_friendly:
            raise HTTPException(400, f"{d.name} is not Jain-friendly")
        if user.diet == "veg" and d.veg_type == "nonveg":
            raise HTTPException(400, f"{d.name} is not vegetarian")
        if user.diet == "eggetarian" and d.veg_type == "nonveg":
            raise HTTPException(400, f"{d.name} is not eggetarian")
        if set(d.allergens or []) & set(user.allergens or []):
            raise HTTPException(400, f"{d.name} contains allergen(s) conflicting with your profile")
    items = []
    sub = 0
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        d = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if not d:
            continue
        p = d.price
        nq = ci.quantity
        s = p * nq
        sub += s
        items.append({"dish_id": ci.dish_id, "dish_name": d.name, "quantity": ci.quantity, "price": p, "veg_type": d.veg_type, "jain_friendly": d.jain_friendly})
    chg = max(20, min(100, int(sub * 0.1)))
    eta = None
    if rest.lat is not None and rest.lng is not None and user.latitude is not None and user.longitude is not None:
        from math import radians, cos, sin, asin, sqrt
        lat1, lat2 = radians(user.latitude), radians(rest.lat)
        dlat = radians(rest.lat - user.latitude)
        dlon = radians(rest.lng - user.longitude)
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        c = 2 * asin(min(1, sqrt(a)))
        distance = 6371 * c
        travel = max(1, int(distance / 2))
        p = min((di.prep_minutes for di in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id)), default=20)
        eta = p + travel
    expires = confirm.expires_at if confirm.expires_at else datetime.utcnow() + timedelta(minutes=15)
    return {"confirmation_id": confirm.id, "order_id": confirm.id,
            "restaurant_id": cart.restaurant_id, "restaurant_name": rest.name,
            "items": items, "subtotal": sub, "charges": chg, "total": sub + chg,
            "delivery_eta": eta, "expires_at": expires.isoformat(), "status": confirm.status}


def _mcp_place_order(params: dict, db: Session, user: UserModel):
    confirmation_id = params.get("confirmation_id")
    if not confirmation_id:
        raise HTTPException(400, "confirmation_id required")
    confirm = db.query(ConfirmationModel).filter(ConfirmationModel.id == confirmation_id).first()
    if not confirm:
        raise HTTPException(404, "Confirmation not found")
    if not confirmation_id:
        raise HTTPException(400, "Missing confirmation ID")
    if confirm.user_id != user.id:
        raise HTTPException(403, "Confirmation ID does not belong to you")
    if datetime.utcnow() > confirm.expires_at:
        confirm.status = "expired"
        db.commit()
        raise HTTPException(400, "Confirmation has expired")
    if confirm.status == "used":
        raise HTTPException(400, "Confirmation has already been used")
    cart = db.query(CartModel).filter(CartModel.id == confirm.cart_id).first()
    if not cart:
        raise HTTPException(404, "Associated cart not found")
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == cart.restaurant_id).first()
    if not rest or not rest.is_open:
        raise HTTPException(400, "Restaurant is currently closed. Cannot place orders from closed restaurants.")
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        d = db.query(DishModel).filter(DishModel.id == ci.dish_id).first()
        if not d:
            raise HTTPException(400, f"Dish {ci.dish_id} is no longer available")
        if user.diet == "jain" and not d.jain_friendly:
            raise HTTPException(400, f"{d.name} is not Jain-friendly")
        if user.diet == "veg" and d.veg_type == "nonveg":
            raise HTTPException(400, f"{d.name} is not vegetarian")
        if user.diet == "eggetarian" and d.veg_type == "nonveg":
            raise HTTPException(400, f"{d.name} is not eggetarian")
        if set(d.allergens or []) & set(user.allergens or []):
            raise HTTPException(400, f"{d.name} contains allergen(s) conflicting with your profile")
    items_for_sub = db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all()
    sub = sum((db.query(DishModel).filter(DishModel.id == ci.dish_id).first().price or 0) * ci.quantity
              for ci in items_for_sub)
    chg = max(20, min(100, int(sub * 0.1)))
    total = sub + chg
    confirm.status = "used"
    confirm.used_at = datetime.utcnow()
    order = OrderModel(user_id=user.id, confirmation_id=confirm.id, status="PLACED",
                     total_amount=total,
                     items_json=[{"dish_id": ci.dish_id, "dish_name": db.query(DishModel).filter(DishModel.id == ci.dish_id).first().name,
                                  "quantity": ci.quantity, "price": db.query(DishModel).filter(DishModel.id == ci.dish_id).first().price}
                                 for ci in items_for_sub],
                     restaurant_id=cart.restaurant_id)
    db.add(order)
    for ci in db.query(CartItemModel).filter(CartItemModel.cart_id == cart.id).all():
        db.delete(ci)
    db.commit()
    db.refresh(order)
    return {"success": True, "order_id": order.id, "status": order.status, "total_amount": total, "message": "Order placed successfully"}


def _mcp_track_order(params: dict, db: Session, user: UserModel):
    order_id = params.get("order_id")
    if not order_id:
        raise HTTPException(400, "order_id required")
    o = db.query(OrderModel).filter(OrderModel.id == order_id).first()
    if not o:
        raise HTTPException(404, "Order not found")
    if o.user_id != user.id:
        raise HTTPException(403, "You do not have access to this order")
    rest = db.query(RestaurantModel).filter(RestaurantModel.id == o.restaurant_id).first() if o.restaurant_id else None
    return {"order_id": o.id, "status": o.status, "restaurant_id": o.restaurant_id,
            "restaurant_name": rest.name if rest else "Unknown", "items": o.items_json or [],
            "created_at": o.created_at.isoformat() if o.created_at else None,
            "delivered_at": o.delivered_at.isoformat() if o.delivered_at else None}


def _mcp_cancel_order(params: dict, db: Session, user: UserModel):
    order_id = params.get("order_id")
    if not order_id:
        raise HTTPException(400, "order_id required")
    o = db.query(OrderModel).filter(OrderModel.id == order_id).first()
    if not o:
        return {"success": False, "order_id": order_id, "message": "Order not found"}
    if o.user_id != user.id:
        raise HTTPException(403, "You do not have access to cancel this order")
    if o.status in ("DELIVERED", "CANCELLED"):
        return {"success": False, "order_id": order_id, "message": "Order cannot be cancelled"}
    o.status = "CANCELLED"
    o.updated_at = datetime.utcnow()
    if o.confirmation_id:
        c = db.query(ConfirmationModel).filter(ConfirmationModel.id == o.confirmation_id).first()
        if c:
            c.status = "cancelled"
            c.used_at = datetime.utcnow()
    db.commit()
    return {"success": True, "order_id": order_id, "message": "Order cancelled successfully"}

# ─── Health ────────────────────────────────────────────────────────────────

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "zestora-api"}


@app.get("/")
def root():
    return {"name": "Zestora API", "version": "1.0.0", "docs": "/docs", "mcp_endpoint": "/mcp"}