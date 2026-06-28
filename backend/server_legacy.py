from fastapi import FastAPI, APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import base64
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Set
import uuid
import json
import asyncio
from datetime import datetime, timezone, timedelta
import jwt
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT config
JWT_SECRET = os.environ.get('JWT_SECRET', 'aquahobbyist_secret')
JWT_ALGORITHM = "HS256"
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')
ADMIN_PHONE = os.environ.get('ADMIN_PHONE', '9221802706')

# ============== ROLE CONSTANTS ==============
ROLE_CUSTOMER = "customer"
ROLE_EMPLOYEE = "employee"  
ROLE_SHOP_ADMIN = "shop_admin"
ROLE_SUPER_ADMIN = "super_admin"
ALL_ROLES = [ROLE_CUSTOMER, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]

def get_default_roles(phone: str) -> list:
    """Determine default roles for a phone number."""
    if phone == ADMIN_PHONE:
        return [ROLE_CUSTOMER, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]
    return [ROLE_CUSTOMER]

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== WEBSOCKET CONNECTION MANAGER ==============
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {
            "bookings": set(),
            "products": set()
        }
    
    async def connect(self, websocket: WebSocket, channel: str = "bookings"):
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = set()
        self.active_connections[channel].add(websocket)
        logger.info(f"WebSocket connected to {channel}. Total: {len(self.active_connections[channel])}")
    
    def disconnect(self, websocket: WebSocket, channel: str = "bookings"):
        if channel in self.active_connections:
            self.active_connections[channel].discard(websocket)
            logger.info(f"WebSocket disconnected from {channel}. Total: {len(self.active_connections[channel])}")
    
    async def broadcast(self, message: dict, channel: str = "bookings"):
        if channel in self.active_connections:
            dead_connections = set()
            for connection in self.active_connections[channel]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"WebSocket send error: {e}")
                    dead_connections.add(connection)
            # Clean up dead connections
            for conn in dead_connections:
                self.active_connections[channel].discard(conn)

ws_manager = ConnectionManager()

# ============== DYNAMIC CONFIG HELPERS ==============
async def get_app_config():
    """Get app configuration from database"""
    config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    if not config:
        # Default config
        return {
            "admin_phone": "9221802706",
            "ai_enabled": True,
            "ai_daily_limit": 3,
            "reschedule_restriction_enabled": False,
            "reschedule_restriction_hours": 24,
            "min_product_order_value": 500
        }
    return config

async def is_admin_phone(phone: str) -> bool:
    """Check if phone is admin phone (from database config)"""
    config = await get_app_config()
    return phone == config.get("admin_phone", "9221802706")

# ============== BUSINESS CONFIGURATION SYSTEM ==============
def get_default_business_config():
    """Default business configuration - used as fallback."""
    return {
        "type": "business_config",
        "tank_sizes": [
            {"key": "small", "label": "Small (up to 20 gallons)", "sort_order": 1},
            {"key": "medium", "label": "Medium (20-50 gallons)", "sort_order": 2},
            {"key": "large", "label": "Large (50+ gallons)", "sort_order": 3}
        ],
        "time_slots": [
            {"slot": "09:00 AM", "label": "9:00 AM - 11:00 AM", "active": True, "sort_order": 1},
            {"slot": "10:00 AM", "label": "10:00 AM - 12:00 PM", "active": True, "sort_order": 2},
            {"slot": "11:00 AM", "label": "11:00 AM - 1:00 PM", "active": True, "sort_order": 3},
            {"slot": "12:00 PM", "label": "12:00 PM - 2:00 PM", "active": True, "sort_order": 4},
            {"slot": "02:00 PM", "label": "2:00 PM - 4:00 PM", "active": True, "sort_order": 5},
            {"slot": "03:00 PM", "label": "3:00 PM - 5:00 PM", "active": True, "sort_order": 6},
            {"slot": "04:00 PM", "label": "4:00 PM - 6:00 PM", "active": True, "sort_order": 7},
            {"slot": "05:00 PM", "label": "5:00 PM - 7:00 PM", "active": True, "sort_order": 8}
        ],
        "working_days": {
            "monday": True, "tuesday": True, "wednesday": True,
            "thursday": True, "friday": True, "saturday": True, "sunday": False
        },
        "booking_statuses": [
            {"key": "requested", "label": "Requested", "color": "amber", "sort_order": 1},
            {"key": "confirmed", "label": "Confirmed", "color": "emerald", "sort_order": 2},
            {"key": "rescheduled", "label": "Rescheduled", "color": "sky", "sort_order": 3},
            {"key": "completed", "label": "Completed", "color": "slate", "sort_order": 4},
            {"key": "cancelled", "label": "Cancelled", "color": "red", "sort_order": 5}
        ],
        "order_statuses": [
            {"key": "requested", "label": "Requested", "color": "amber", "sort_order": 1},
            {"key": "confirmed", "label": "Confirmed", "color": "emerald", "sort_order": 2},
            {"key": "in_progress", "label": "In Progress", "color": "sky", "sort_order": 3},
            {"key": "completed", "label": "Completed", "color": "slate", "sort_order": 4},
            {"key": "cancelled", "label": "Cancelled", "color": "red", "sort_order": 5}
        ],
        "payment_methods": [
            {"key": "cod", "label": "Cash on Delivery", "active": True},
            {"key": "upi", "label": "UPI Payment", "active": True}
        ],
        "product_categories": [
            {"key": "food", "label": "Fish Food", "sort_order": 1},
            {"key": "equipment", "label": "Equipment", "sort_order": 2},
            {"key": "decor", "label": "Decorations", "sort_order": 3},
            {"key": "medicine", "label": "Medicine & Treatments", "sort_order": 4},
            {"key": "accessories", "label": "Accessories", "sort_order": 5},
            {"key": "general", "label": "General", "sort_order": 6}
        ],
        "faq_responses": {
            "cycle": "New tanks need 4-6 weeks to cycle. Add fish slowly, test water weekly. Consider booking our setup service.",
            "dying": "Check water temperature, ammonia levels, and recent changes. For serious issues, book a maintenance visit with us.",
            "feeding": "Feed 1-2 times daily, only what fish can consume in 2-3 minutes. Overfeeding is common and harmful.",
            "tank size": "General rule: 1 inch of fish per gallon for small fish. Goldfish need 20+ gallons each.",
            "water change": "Change 10-25% water weekly. Use a dechlorinator and match temperature.",
            "filter": "Clean filter media monthly in old tank water. Never use tap water directly.",
            "plants": "Live plants help water quality. Start with hardy species like Java Fern or Anubias."
        },
        "business_info": {
            "name": "Aquaworld Nature Gallery",
            "tagline": "Professional Aquarium Service",
            "location": "Hiranandani, Thane",
            "whatsapp": "",
            "instagram": "",
            "email": ""
        }
    }

async def get_business_config():
    """Get business configuration from database with defaults."""
    config = await db.settings.find_one({"type": "business_config"}, {"_id": 0})
    if not config:
        return get_default_business_config()
    # Merge with defaults to ensure all keys exist
    defaults = get_default_business_config()
    for key in defaults:
        if key not in config:
            config[key] = defaults[key]
    return config

async def get_time_slots_list():
    """Get active time slots as simple list."""
    config = await get_business_config()
    slots = config.get("time_slots", get_default_business_config()["time_slots"])
    return [s["slot"] for s in sorted(slots, key=lambda x: x.get("sort_order", 0)) if s.get("active", True)]

async def get_tank_sizes_list():
    """Get tank size keys as simple list."""
    config = await get_business_config()
    sizes = config.get("tank_sizes", get_default_business_config()["tank_sizes"])
    return [s["key"] for s in sorted(sizes, key=lambda x: x.get("sort_order", 0))]

async def get_faq_response(keyword: str):
    """Get FAQ response for a keyword from business config."""
    config = await get_business_config()
    faq = config.get("faq_responses", get_default_business_config()["faq_responses"])
    keyword_lower = keyword.lower()
    for key, response in faq.items():
        if key in keyword_lower:
            return response
    return None

# ============== MODELS ==============
class UserCreate(BaseModel):
    name: str
    phone: str
    city: str = "Thane"

class AddressUpdate(BaseModel):
    address_line1: str
    address_line2: Optional[str] = ""
    landmark: Optional[str] = ""
    city: str = "Thane"
    pincode: str

class UserResponse(BaseModel):
    id: str
    name: str
    phone: str
    city: str
    is_admin: bool
    roles: Optional[List[str]] = None
    active_role: Optional[str] = None
    created_at: str
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    landmark: Optional[str] = None
    pincode: Optional[str] = None

class RoleUpdate(BaseModel):
    roles: List[str]

class RoleSwitchRequest(BaseModel):
    role: str

# ============== ROLE REQUEST & APPROVAL MODELS ==============
class ShopCreate(BaseModel):
    """Shop/Business registration for shop_admin role request"""
    name: str
    address: str
    city: str = "Thane"
    pincode: Optional[str] = None
    gst_number: Optional[str] = None
    business_phone: str
    description: Optional[str] = ""

class ShopResponse(BaseModel):
    id: str
    name: str
    owner_id: Optional[str] = None
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    address: str
    city: str
    pincode: Optional[str] = None
    gst_number: Optional[str] = None
    business_phone: str
    description: Optional[str] = ""
    status: str  # pending, active, suspended
    created_at: str

class RoleRequestCreate(BaseModel):
    """Request for a new role"""
    requested_role: str  # "shop_admin" or "employee"
    # For shop_admin request
    shop_details: Optional[ShopCreate] = None
    # For employee request
    target_shop_id: Optional[str] = None
    request_message: Optional[str] = ""

class RoleRequestReview(BaseModel):
    """Review a role request"""
    status: str  # "approved" or "rejected"
    remarks: Optional[str] = ""

class NotificationCreate(BaseModel):
    user_id: str
    title: str
    message: str
    type: str  # "role_approved", "role_rejected", "new_request", etc.
    related_id: Optional[str] = None

class LoginResponse(BaseModel):
    token: str
    user: UserResponse

class BookingCreate(BaseModel):
    service_type: str  # "setup" or "maintenance"
    tank_size: str  # "small", "medium", "large"
    date: str
    time_slot: str
    notes: Optional[str] = ""

class BookingResponse(BaseModel):
    id: str
    user_id: str
    user_name: str
    user_phone: str
    service_address: Optional[str] = None
    service_type: str
    tank_size: str
    date: str
    time_slot: str
    notes: str
    status: str  # requested, confirmed, rescheduled, cancelled, completed
    price_range: str
    created_at: str
    updated_at: str

class BookingStatusUpdate(BaseModel):
    status: str
    reschedule_date: Optional[str] = None
    reschedule_time: Optional[str] = None

class ReviewCreate(BaseModel):
    rating: int  # 1-5
    feedback: str

class ReviewResponse(BaseModel):
    id: str
    user_id: str
    user_name: str
    booking_id: Optional[str] = None
    rating: int
    feedback: str
    status: str  # pending, approved, rejected
    created_at: str

class ChatMessage(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

# ============== SERVICE & PRICING MODELS ==============
class TankPricing(BaseModel):
    small_min: int
    small_max: int
    medium_min: int
    medium_max: int
    large_min: int
    large_max: int

class ServiceCreate(BaseModel):
    name: str
    service_key: str  # "setup" or "maintenance"
    description: str
    pricing: TankPricing
    is_active: bool = True

class ServiceResponse(BaseModel):
    id: str
    name: str
    service_key: str
    description: str
    pricing: TankPricing
    is_active: bool
    created_at: str
    updated_at: str

class ExtraChargeCreate(BaseModel):
    name: str
    description: str
    price: int
    is_active: bool = True

class ExtraChargeResponse(BaseModel):
    id: str
    name: str
    description: str
    price: int
    is_active: bool
    created_at: str

class BookingCreateWithExtras(BaseModel):
    service_type: str
    tank_size: str
    date: str
    time_slot: str
    notes: Optional[str] = ""
    extra_charges: Optional[List[str]] = []  # List of extra charge IDs

class BookingResponseWithExtras(BaseModel):
    id: str
    user_id: str
    user_name: str
    user_phone: str
    service_type: str
    tank_size: str
    date: str
    time_slot: str
    notes: str
    status: str
    price_range: str
    extra_charges: List[dict]
    estimated_total: str
    final_price: Optional[int] = None
    created_at: str
    updated_at: str

class FinalPriceUpdate(BaseModel):
    final_price: int

# ============== UNIFIED ORDER ENGINE MODELS ==============
# Order Types
ORDER_TYPE_SERVICE = "service"
ORDER_TYPE_PRODUCT = "product"
ORDER_TYPE_COMBINED = "combined"  # Service + Products

# Order Lifecycle States
ORDER_STATUS_REQUESTED = "requested"
ORDER_STATUS_CONFIRMED = "confirmed"
ORDER_STATUS_IN_PROGRESS = "in_progress"
ORDER_STATUS_COMPLETED = "completed"
ORDER_STATUS_CANCELLED = "cancelled"

ALL_ORDER_STATUSES = [ORDER_STATUS_REQUESTED, ORDER_STATUS_CONFIRMED, ORDER_STATUS_IN_PROGRESS, ORDER_STATUS_COMPLETED, ORDER_STATUS_CANCELLED]

class ProductSnapshot(BaseModel):
    """Immutable product snapshot at order time"""
    product_id: str
    name: str
    price: float
    image_url: Optional[str] = ""
    category: Optional[str] = "general"
    quantity: int
    subtotal: float

class ServiceDetails(BaseModel):
    """Service details for order"""
    service_type: str  # setup, maintenance
    tank_size: str  # small, medium, large
    date: str
    time_slot: str
    price_range: str
    extra_charges: Optional[List[dict]] = []
    estimated_total: Optional[str] = None
    final_price: Optional[int] = None

class StaffAssignment(BaseModel):
    """Staff assignment for order"""
    service_staff_id: Optional[str] = None
    service_staff_name: Optional[str] = None
    delivery_staff_id: Optional[str] = None
    delivery_staff_name: Optional[str] = None
    assigned_at: Optional[str] = None

class UnifiedOrderCreate(BaseModel):
    """Create unified order - service, product, or both"""
    # Service details (optional)
    service: Optional[ServiceDetails] = None
    # Product items (optional)
    products: Optional[List[ProductSnapshot]] = None
    # Common fields
    delivery_address: Optional[str] = None
    notes: Optional[str] = ""
    payment_method: Optional[str] = "cod"  # cod, upi

class UnifiedOrderUpdate(BaseModel):
    """Update order status with optional fields"""
    status: str
    cancellation_reason: Optional[str] = None
    # Staff assignment
    service_staff_id: Optional[str] = None
    delivery_staff_id: Optional[str] = None
    # Service reschedule
    reschedule_date: Optional[str] = None
    reschedule_time: Optional[str] = None
    # Final price
    final_price: Optional[int] = None

# ============== AUTH HELPERS ==============
def create_token(user_id: str, phone: str, is_admin: bool, roles: list = None, active_role: str = None) -> str:
    """Create JWT token with role information."""
    if roles is None:
        roles = get_default_roles(phone)
    if active_role is None:
        # Default active role: highest privilege
        if ROLE_SUPER_ADMIN in roles:
            active_role = ROLE_SUPER_ADMIN
        elif ROLE_SHOP_ADMIN in roles:
            active_role = ROLE_SHOP_ADMIN
        elif ROLE_EMPLOYEE in roles:
            active_role = ROLE_EMPLOYEE
        else:
            active_role = ROLE_CUSTOMER
    payload = {
        "user_id": user_id,
        "phone": phone,
        "is_admin": is_admin,
        "roles": roles,
        "active_role": active_role,
        "exp": datetime.now(timezone.utc).timestamp() + 86400 * 7  # 7 days
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current authenticated user from JWT with role information."""
    payload = decode_token(credentials.credentials)
    # Backward compat: if no roles in token, derive from is_admin
    if "roles" not in payload:
        if payload.get("is_admin"):
            payload["roles"] = [ROLE_CUSTOMER, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]
        else:
            payload["roles"] = [ROLE_CUSTOMER]
    if "active_role" not in payload:
        payload["active_role"] = payload["roles"][-1] if payload["roles"] else ROLE_CUSTOMER
    return payload

async def get_admin_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Require shop_admin or super_admin role."""
    payload = decode_token(credentials.credentials)
    roles = payload.get("roles", [])
    # Backward compat
    if not roles and payload.get("is_admin"):
        roles = [ROLE_CUSTOMER, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]
    if ROLE_SHOP_ADMIN not in roles and ROLE_SUPER_ADMIN not in roles:
        if not payload.get("is_admin"):
            raise HTTPException(status_code=403, detail="Admin access required")
    payload["roles"] = roles
    return payload

async def get_staff_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Require employee, shop_admin, or super_admin role."""
    payload = decode_token(credentials.credentials)
    roles = payload.get("roles", [])
    if not roles and payload.get("is_admin"):
        roles = [ROLE_CUSTOMER, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]
    if not any(r in roles for r in [ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]):
        if not payload.get("is_admin"):
            raise HTTPException(status_code=403, detail="Staff access required")
    payload["roles"] = roles
    return payload

async def get_super_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Require super_admin role only."""
    payload = decode_token(credentials.credentials)
    roles = payload.get("roles", [])
    if ROLE_SUPER_ADMIN not in roles:
        if not payload.get("is_admin"):
            raise HTTPException(status_code=403, detail="Super admin access required")
    payload["roles"] = roles
    return payload

def has_role(user: dict, role: str) -> bool:
    """Check if user has a specific role."""
    return role in user.get("roles", [])

async def get_dynamic_price_range(service_type: str, tank_size: str) -> str:
    """Get price range from database, fallback to defaults"""
    service = await db.services.find_one({"service_key": service_type, "is_active": True}, {"_id": 0})
    if service:
        pricing = service["pricing"]
        size_map = {
            "small": (pricing["small_min"], pricing["small_max"]),
            "medium": (pricing["medium_min"], pricing["medium_max"]),
            "large": (pricing["large_min"], pricing["large_max"])
        }
        min_p, max_p = size_map.get(tank_size, (0, 0))
        return f"₹{min_p:,} - ₹{max_p:,}"
    
    # Fallback defaults
    defaults = {
        "setup": {"small": "₹2,000 - ₹3,500", "medium": "₹4,000 - ₹6,500", "large": "₹7,000 - ₹12,000"},
        "maintenance": {"small": "₹500 - ₹800", "medium": "₹1,000 - ₹1,500", "large": "₹2,000 - ₹3,000"}
    }
    return defaults.get(service_type, {}).get(tank_size, "Contact for quote")

async def init_default_services():
    """Initialize default services if none exist"""
    count = await db.services.count_documents({})
    if count == 0:
        now = datetime.now(timezone.utc).isoformat()
        default_services = [
            {
                "id": str(uuid.uuid4()),
                "name": "Aquarium Setup",
                "service_key": "setup",
                "description": "New tank setup, cycling, and initial fish introduction",
                "pricing": {
                    "small_min": 2000, "small_max": 3500,
                    "medium_min": 4000, "medium_max": 6500,
                    "large_min": 7000, "large_max": 12000
                },
                "is_active": True,
                "created_at": now,
                "updated_at": now
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Aquarium Maintenance",
                "service_key": "maintenance",
                "description": "Regular cleaning, water changes, and health checks",
                "pricing": {
                    "small_min": 500, "small_max": 800,
                    "medium_min": 1000, "medium_max": 1500,
                    "large_min": 2000, "large_max": 3000
                },
                "is_active": True,
                "created_at": now,
                "updated_at": now
            }
        ]
        await db.services.insert_many(default_services)
        logger.info("Default services initialized")

# ============== UNIFIED ORDER ENGINE HELPERS ==============
async def create_product_snapshots(items: List[dict]) -> tuple:
    """
    Create immutable product snapshots and validate stock availability.
    Returns (snapshots, total, error_message)
    """
    snapshots = []
    total = 0.0
    
    for item in items:
        product = await db.products.find_one(
            {"id": item.get("product_id"), "is_active": True}, 
            {"_id": 0}
        )
        if not product:
            return None, 0, f"Product not found or inactive: {item.get('product_id')}"
        
        quantity = item.get("quantity", 1)
        if product.get("stock", 0) < quantity:
            return None, 0, f"Insufficient stock for {product['name']}. Available: {product.get('stock', 0)}, Requested: {quantity}"
        
        subtotal = product["price"] * quantity
        total += subtotal
        
        # Create immutable snapshot
        snapshots.append({
            "product_id": product["id"],
            "name": product["name"],
            "price": product["price"],
            "image_url": product.get("image_url", ""),
            "category": product.get("category", "general"),
            "quantity": quantity,
            "subtotal": subtotal
        })
    
    return snapshots, total, None

async def reserve_inventory(items: List[dict]) -> tuple:
    """
    Atomically reduce stock for all items.
    Returns (success, error_message)
    Uses findOneAndUpdate with stock >= quantity check to prevent overselling.
    """
    reserved_items = []
    
    try:
        for item in items:
            result = await db.products.find_one_and_update(
                {
                    "id": item["product_id"],
                    "stock": {"$gte": item["quantity"]}
                },
                {"$inc": {"stock": -item["quantity"]}},
                return_document=True
            )
            
            if not result:
                # Rollback already reserved items
                for reserved in reserved_items:
                    await db.products.update_one(
                        {"id": reserved["product_id"]},
                        {"$inc": {"stock": reserved["quantity"]}}
                    )
                return False, f"Insufficient stock for {item.get('name', item['product_id'])}"
            
            reserved_items.append(item)
        
        return True, None
    except Exception as e:
        # Rollback on any error
        for reserved in reserved_items:
            await db.products.update_one(
                {"id": reserved["product_id"]},
                {"$inc": {"stock": reserved["quantity"]}}
            )
        logger.error(f"Inventory reservation error: {e}")
        return False, str(e)

async def restore_inventory(items: List[dict]) -> bool:
    """Restore inventory for cancelled order items."""
    try:
        for item in items:
            await db.products.update_one(
                {"id": item["product_id"]},
                {"$inc": {"stock": item["quantity"]}}
            )
        return True
    except Exception as e:
        logger.error(f"Inventory restoration error: {e}")
        return False

async def get_staff_info(staff_id: str) -> dict:
    """Get staff member info for assignment."""
    if not staff_id:
        return None
    staff = await db.users.find_one(
        {"id": staff_id, "roles": {"$in": [ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}},
        {"_id": 0, "id": 1, "name": 1, "phone": 1}
    )
    return staff

def determine_order_type(has_service: bool, has_products: bool) -> str:
    """Determine order type based on contents."""
    if has_service and has_products:
        return ORDER_TYPE_COMBINED
    elif has_service:
        return ORDER_TYPE_SERVICE
    else:
        return ORDER_TYPE_PRODUCT

async def create_unified_order(
    user: dict,
    order_type: str,
    service_details: dict = None,
    product_snapshots: List[dict] = None,
    product_total: float = 0,
    delivery_address: str = None,
    notes: str = "",
    payment_method: str = "cod",
    legacy_booking_id: str = None,
    legacy_product_order_id: str = None
) -> dict:
    """
    Create a unified order in the orders collection.
    Returns the created order document.
    """
    now = datetime.now(timezone.utc).isoformat()
    order_id = str(uuid.uuid4())
    
    order_doc = {
        "id": order_id,
        "order_type": order_type,
        "user_id": user["id"],
        "user_name": user["name"],
        "user_phone": user["phone"],
        "delivery_address": delivery_address,
        "notes": notes or "",
        "payment_method": payment_method,
        "payment_status": "pending",
        "status": ORDER_STATUS_REQUESTED,
        "created_at": now,
        "updated_at": now,
        # Staff assignment (initially empty)
        "staff_assignment": {
            "service_staff_id": None,
            "service_staff_name": None,
            "delivery_staff_id": None,
            "delivery_staff_name": None,
            "assigned_at": None
        },
        # Cancellation info
        "cancellation_reason": None,
        "cancelled_at": None,
        # Legacy IDs for backward compatibility
        "legacy_booking_id": legacy_booking_id,
        "legacy_product_order_id": legacy_product_order_id,
        # Inventory reserved flag
        "inventory_reserved": False
    }
    
    # Add service details if present
    if service_details:
        order_doc["service"] = service_details
    
    # Add product snapshots if present
    if product_snapshots:
        order_doc["products"] = product_snapshots
        order_doc["products_total"] = product_total
    
    # Calculate overall totals
    if order_type == ORDER_TYPE_COMBINED:
        order_doc["order_total"] = f"{service_details.get('estimated_total', 'TBD')} + ₹{product_total:,.0f} products"
    elif order_type == ORDER_TYPE_PRODUCT:
        order_doc["order_total"] = product_total
    else:
        order_doc["order_total"] = service_details.get("estimated_total", "TBD")
    
    await db.orders.insert_one(order_doc)
    order_doc.pop("_id", None)
    
    return order_doc

async def update_unified_order_status(
    order_id: str,
    new_status: str,
    cancellation_reason: str = None,
    service_staff_id: str = None,
    delivery_staff_id: str = None,
    reschedule_date: str = None,
    reschedule_time: str = None,
    final_price: int = None
) -> tuple:
    """
    Update order status with proper inventory management.
    Returns (updated_order, error_message)
    """
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        return None, "Order not found"
    
    old_status = order.get("status")
    now = datetime.now(timezone.utc).isoformat()
    
    update_data = {
        "status": new_status,
        "updated_at": now
    }
    
    # Handle inventory on confirmation
    if new_status == ORDER_STATUS_CONFIRMED and old_status == ORDER_STATUS_REQUESTED:
        if order.get("products") and not order.get("inventory_reserved"):
            success, error = await reserve_inventory(order["products"])
            if not success:
                return None, error
            update_data["inventory_reserved"] = True
    
    # Handle cancellation
    if new_status == ORDER_STATUS_CANCELLED:
        if not cancellation_reason:
            return None, "Cancellation reason is required"
        update_data["cancellation_reason"] = cancellation_reason
        update_data["cancelled_at"] = now
        
        # Restore inventory if it was reserved
        if order.get("inventory_reserved") and order.get("products"):
            await restore_inventory(order["products"])
            update_data["inventory_reserved"] = False
    
    # Handle staff assignment
    if service_staff_id:
        staff = await get_staff_info(service_staff_id)
        if staff:
            update_data["staff_assignment.service_staff_id"] = staff["id"]
            update_data["staff_assignment.service_staff_name"] = staff["name"]
            update_data["staff_assignment.assigned_at"] = now
    
    if delivery_staff_id:
        staff = await get_staff_info(delivery_staff_id)
        if staff:
            update_data["staff_assignment.delivery_staff_id"] = staff["id"]
            update_data["staff_assignment.delivery_staff_name"] = staff["name"]
            if not update_data.get("staff_assignment.assigned_at"):
                update_data["staff_assignment.assigned_at"] = now
    
    # Handle service reschedule
    if reschedule_date and reschedule_time and order.get("service"):
        # Release old slot
        old_date = order["service"].get("date")
        old_time = order["service"].get("time_slot")
        if old_date and old_time:
            await release_slot(old_date, old_time)
        
        # Lock new slot
        if not await lock_slot(reschedule_date, reschedule_time, order_id):
            if not await check_slot_available(reschedule_date, reschedule_time, order_id):
                return None, "New slot is not available"
        
        update_data["service.date"] = reschedule_date
        update_data["service.time_slot"] = reschedule_time
    
    # Handle final price
    if final_price is not None and order.get("service"):
        update_data["service.final_price"] = final_price
    
    result = await db.orders.find_one_and_update(
        {"id": order_id},
        {"$set": update_data},
        return_document=True
    )
    result.pop("_id", None)
    
    return result, None

# ============== AUTH ROUTES ==============
@api_router.post("/auth/login", response_model=LoginResponse)
async def login(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"phone": user_data.phone}, {"_id": 0})
    
    # Check if this phone is admin (from database config)
    is_admin = await is_admin_phone(user_data.phone)
    
    if existing_user:
        # Update name/city and admin status if changed
        update_fields = {"name": user_data.name, "city": user_data.city, "is_admin": is_admin}
        
        # Ensure roles exist (migration for existing users)
        if "roles" not in existing_user:
            update_fields["roles"] = get_default_roles(user_data.phone)
        
        await db.users.update_one(
            {"phone": user_data.phone},
            {"$set": update_fields}
        )
        user = existing_user
        user["name"] = user_data.name
        user["city"] = user_data.city
        user["is_admin"] = is_admin
        if "roles" not in user:
            user["roles"] = get_default_roles(user_data.phone)
    else:
        # Create new user with roles
        roles = get_default_roles(user_data.phone)
        user = {
            "id": str(uuid.uuid4()),
            "name": user_data.name,
            "phone": user_data.phone,
            "city": user_data.city,
            "is_admin": is_admin,
            "roles": roles,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(user)
        
        # Auto-link any AMC plans created for this phone before registration
        unlinked_plans = await db.amc_plans.find(
            {"customer_phone": user_data.phone, "customer_id": None}
        ).to_list(50)
        if unlinked_plans:
            service_address = format_service_address(user)
            await db.amc_plans.update_many(
                {"customer_phone": user_data.phone, "customer_id": None},
                {"$set": {"customer_id": user["id"], "customer_name": user["name"]}}
            )
            await db.bookings.update_many(
                {"user_phone": user_data.phone, "is_amc": True, "linked": False},
                {"$set": {"user_id": user["id"], "user_name": user["name"], "service_address": service_address, "linked": True}}
            )
    
    # Remove _id if present
    user.pop("_id", None)
    roles = user.get("roles", get_default_roles(user["phone"]))
    token = create_token(user["id"], user["phone"], user.get("is_admin", False), roles)
    
    # Add roles to response if not present
    if "roles" not in user:
        user["roles"] = roles
    
    return LoginResponse(token=token, user=UserResponse(**user))

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # Ensure roles exist
    if "roles" not in user:
        user["roles"] = get_default_roles(user.get("phone", ""))
    # Add active_role from token
    user["active_role"] = current_user.get("active_role", ROLE_CUSTOMER)
    return UserResponse(**user)

@api_router.put("/auth/address", response_model=UserResponse)
async def update_address(address: AddressUpdate, current_user: dict = Depends(get_current_user)):
    update_data = {
        "address_line1": address.address_line1,
        "address_line2": address.address_line2 or "",
        "landmark": address.landmark or "",
        "city": address.city,
        "pincode": address.pincode
    }
    result = await db.users.find_one_and_update(
        {"id": current_user["user_id"]},
        {"$set": update_data},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    result.pop("_id", None)
    return UserResponse(**result)

# ============== ROLE MANAGEMENT ROUTES ==============
@api_router.get("/auth/roles")
async def get_my_roles(current_user: dict = Depends(get_current_user)):
    """Get current user's roles and available dashboards."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    roles = user.get("roles", [ROLE_CUSTOMER])
    active_role = current_user.get("active_role", ROLE_CUSTOMER)
    
    dashboards = []
    if ROLE_CUSTOMER in roles:
        dashboards.append({"role": ROLE_CUSTOMER, "label": "Customer", "path": "/", "icon": "user"})
    if ROLE_EMPLOYEE in roles:
        dashboards.append({"role": ROLE_EMPLOYEE, "label": "Staff", "path": "/staff", "icon": "briefcase"})
    if ROLE_SHOP_ADMIN in roles or ROLE_SUPER_ADMIN in roles:
        dashboards.append({"role": ROLE_SHOP_ADMIN, "label": "Shop Admin", "path": "/admin", "icon": "store"})
    if ROLE_SUPER_ADMIN in roles:
        dashboards.append({"role": ROLE_SUPER_ADMIN, "label": "Super Admin", "path": "/super-admin", "icon": "shield"})
    
    return {"roles": roles, "active_role": active_role, "dashboards": dashboards}

@api_router.post("/auth/switch-role")
async def switch_role(request: RoleSwitchRequest, current_user: dict = Depends(get_current_user)):
    """Switch active role and get new token."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    roles = user.get("roles", [ROLE_CUSTOMER])
    if request.role not in roles:
        raise HTTPException(status_code=403, detail=f"You don't have the '{request.role}' role")
    
    # Create new token with the selected active role
    token = create_token(
        user["id"], 
        user["phone"], 
        user.get("is_admin", False), 
        roles, 
        active_role=request.role
    )
    
    user["active_role"] = request.role
    return {"token": token, "user": UserResponse(**user), "active_role": request.role}

@api_router.patch("/admin/users/{user_id}/roles")
async def update_user_roles(user_id: str, role_update: RoleUpdate, current_user: dict = Depends(get_super_admin)):
    """Assign roles to a user (Super Admin only)."""
    for role in role_update.roles:
        if role not in ALL_ROLES:
            raise HTTPException(status_code=400, detail=f"Invalid role: {role}")
    
    # Ensure customer role is always present
    if ROLE_CUSTOMER not in role_update.roles:
        role_update.roles.insert(0, ROLE_CUSTOMER)
    
    result = await db.users.find_one_and_update(
        {"id": user_id},
        {"$set": {"roles": role_update.roles, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    result.pop("_id", None)
    return result

@api_router.get("/admin/users")
async def get_all_users(current_user: dict = Depends(get_admin_user)):
    """Get all users (admin only)."""
    users = await db.users.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    # Ensure all users have roles
    for user in users:
        if "roles" not in user:
            user["roles"] = get_default_roles(user.get("phone", ""))
    return users

@api_router.get("/admin/staff")
async def get_staff_members(current_user: dict = Depends(get_admin_user)):
    """Get all users with employee/admin roles."""
    users = await db.users.find(
        {"roles": {"$in": [ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return users

# ============== SHOPS & ROLE REQUESTS SYSTEM ==============

async def create_notification(user_id: str, title: str, message: str, notif_type: str, related_id: str = None):
    """Create an in-app notification for a user."""
    now = datetime.now(timezone.utc).isoformat()
    notif_doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "title": title,
        "message": message,
        "type": notif_type,
        "related_id": related_id,
        "read": False,
        "created_at": now
    }
    await db.notifications.insert_one(notif_doc)
    return notif_doc

# --- Shop Endpoints ---
@api_router.get("/shops")
async def get_shops(status: Optional[str] = None):
    """Get all active shops (public endpoint for staff to search)."""
    query = {"status": "active"}
    if status:
        query["status"] = status
    shops = await db.shops.find(query, {"_id": 0}).sort("name", 1).to_list(500)
    return shops

@api_router.get("/shops/search")
async def search_shops(q: str = ""):
    """Search shops by name or ID."""
    if not q or len(q) < 2:
        return []
    
    shops = await db.shops.find({
        "status": "active",
        "$or": [
            {"name": {"$regex": q, "$options": "i"}},
            {"id": {"$regex": q, "$options": "i"}}
        ]
    }, {"_id": 0, "id": 1, "name": 1, "address": 1, "city": 1}).to_list(20)
    return shops

@api_router.get("/shops/{shop_id}")
async def get_shop(shop_id: str):
    """Get shop details."""
    shop = await db.shops.find_one({"id": shop_id}, {"_id": 0})
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    return shop

@api_router.get("/my-shop")
async def get_my_shop(current_user: dict = Depends(get_current_user)):
    """Get shop owned by current user (for shop admins)."""
    shop = await db.shops.find_one({"owner_id": current_user["user_id"]}, {"_id": 0})
    return shop

# --- Role Request Endpoints ---
@api_router.post("/role-requests")
async def create_role_request(request: RoleRequestCreate, current_user: dict = Depends(get_current_user)):
    """Create a role request (shop_admin or employee)."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Validate requested role
    if request.requested_role not in [ROLE_SHOP_ADMIN, ROLE_EMPLOYEE]:
        raise HTTPException(status_code=400, detail="Invalid role. Must be 'shop_admin' or 'employee'")
    
    # Check if user already has this role
    user_roles = user.get("roles", [ROLE_CUSTOMER])
    if request.requested_role in user_roles:
        raise HTTPException(status_code=400, detail=f"You already have the '{request.requested_role}' role")
    
    # Check for existing pending request
    existing = await db.role_requests.find_one({
        "user_id": current_user["user_id"],
        "requested_role": request.requested_role,
        "status": "pending"
    })
    if existing:
        raise HTTPException(status_code=400, detail="You already have a pending request for this role")
    
    now = datetime.now(timezone.utc).isoformat()
    request_doc = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["user_id"],
        "user_name": user["name"],
        "user_phone": user["phone"],
        "requested_role": request.requested_role,
        "request_message": request.request_message or "",
        "status": "pending",
        "created_at": now,
        "reviewed_by": None,
        "reviewed_at": None,
        "remarks": None
    }
    
    if request.requested_role == ROLE_SHOP_ADMIN:
        # Shop owner request - goes to Super Admin
        if not request.shop_details:
            raise HTTPException(status_code=400, detail="Shop details required for shop_admin request")
        
        # Create pending shop
        shop_doc = {
            "id": str(uuid.uuid4()),
            "name": request.shop_details.name,
            "address": request.shop_details.address,
            "city": request.shop_details.city,
            "pincode": request.shop_details.pincode,
            "gst_number": request.shop_details.gst_number,
            "business_phone": request.shop_details.business_phone,
            "description": request.shop_details.description or "",
            "owner_id": None,  # Will be set on approval
            "owner_name": user["name"],
            "owner_phone": user["phone"],
            "status": "pending",
            "created_at": now
        }
        await db.shops.insert_one(shop_doc)
        
        request_doc["target_shop_id"] = shop_doc["id"]
        request_doc["target_shop_name"] = shop_doc["name"]
        request_doc["shop_details"] = {
            "name": request.shop_details.name,
            "address": request.shop_details.address,
            "city": request.shop_details.city,
            "pincode": request.shop_details.pincode,
            "gst_number": request.shop_details.gst_number,
            "business_phone": request.shop_details.business_phone,
            "description": request.shop_details.description
        }
        
        # Notify super admins
        super_admins = await db.users.find(
            {"roles": ROLE_SUPER_ADMIN},
            {"_id": 0, "id": 1}
        ).to_list(10)
        for admin in super_admins:
            await create_notification(
                admin["id"],
                "New Shop Registration Request",
                f"{user['name']} has requested to register a new shop: {shop_doc['name']}",
                "new_shop_request",
                request_doc["id"]
            )
    
    elif request.requested_role == ROLE_EMPLOYEE:
        # Staff request - goes to Shop Owner
        if not request.target_shop_id:
            raise HTTPException(status_code=400, detail="Target shop ID required for employee request")
        
        shop = await db.shops.find_one({"id": request.target_shop_id, "status": "active"}, {"_id": 0})
        if not shop:
            raise HTTPException(status_code=404, detail="Shop not found or not active")
        
        request_doc["target_shop_id"] = shop["id"]
        request_doc["target_shop_name"] = shop["name"]
        
        # Notify shop owner
        if shop.get("owner_id"):
            await create_notification(
                shop["owner_id"],
                "New Staff Request",
                f"{user['name']} ({user['phone']}) wants to join your shop as staff.",
                "new_staff_request",
                request_doc["id"]
            )
    
    await db.role_requests.insert_one(request_doc)
    request_doc.pop("_id", None)
    
    return request_doc

@api_router.get("/role-requests/my")
async def get_my_role_requests(current_user: dict = Depends(get_current_user)):
    """Get current user's role requests."""
    requests = await db.role_requests.find(
        {"user_id": current_user["user_id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return requests

@api_router.get("/admin/role-requests/shop")
async def get_shop_requests(current_user: dict = Depends(get_super_admin)):
    """Get all shop_admin role requests (Super Admin only)."""
    requests = await db.role_requests.find(
        {"requested_role": ROLE_SHOP_ADMIN},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return requests

@api_router.get("/shop-owner/staff-requests")
async def get_staff_requests(current_user: dict = Depends(get_admin_user)):
    """Get staff requests for shop owner's shop."""
    # Find shop owned by this user
    shop = await db.shops.find_one({"owner_id": current_user["user_id"], "status": "active"}, {"_id": 0})
    if not shop:
        return []
    
    requests = await db.role_requests.find(
        {"requested_role": ROLE_EMPLOYEE, "target_shop_id": shop["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return requests

@api_router.patch("/admin/role-requests/{request_id}")
async def review_shop_request(request_id: str, review: RoleRequestReview, current_user: dict = Depends(get_super_admin)):
    """Review a shop_admin role request (Super Admin only)."""
    if review.status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Status must be 'approved' or 'rejected'")
    
    role_request = await db.role_requests.find_one({"id": request_id, "requested_role": ROLE_SHOP_ADMIN}, {"_id": 0})
    if not role_request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    if role_request["status"] != "pending":
        raise HTTPException(status_code=400, detail="Request already reviewed")
    
    now = datetime.now(timezone.utc).isoformat()
    reviewer = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "id": 1, "name": 1})
    
    update_data = {
        "status": review.status,
        "reviewed_by": reviewer["id"] if reviewer else current_user["user_id"],
        "reviewer_name": reviewer["name"] if reviewer else "Admin",
        "reviewed_at": now,
        "remarks": review.remarks or ""
    }
    
    if review.status == "approved":
        # Add shop_admin role to user
        await db.users.update_one(
            {"id": role_request["user_id"]},
            {"$addToSet": {"roles": ROLE_SHOP_ADMIN}}
        )
        
        # Activate shop and set owner
        await db.shops.update_one(
            {"id": role_request["target_shop_id"]},
            {"$set": {
                "status": "active",
                "owner_id": role_request["user_id"],
                "activated_at": now
            }}
        )
        
        # Update user with associated shop
        await db.users.update_one(
            {"id": role_request["user_id"]},
            {"$set": {"associated_shop_id": role_request["target_shop_id"]}}
        )
        
        # Notify user
        await create_notification(
            role_request["user_id"],
            "Shop Registration Approved!",
            f"Congratulations! Your shop '{role_request['target_shop_name']}' has been approved. You can now manage your shop.",
            "role_approved",
            request_id
        )
    else:
        # Update shop status to rejected
        await db.shops.update_one(
            {"id": role_request["target_shop_id"]},
            {"$set": {"status": "rejected", "rejected_at": now}}
        )
        
        # Notify user
        await create_notification(
            role_request["user_id"],
            "Shop Registration Rejected",
            f"Your shop registration request has been rejected. Reason: {review.remarks or 'No reason provided'}",
            "role_rejected",
            request_id
        )
    
    await db.role_requests.update_one({"id": request_id}, {"$set": update_data})
    
    result = await db.role_requests.find_one({"id": request_id}, {"_id": 0})
    return result

@api_router.patch("/shop-owner/staff-requests/{request_id}")
async def review_staff_request(request_id: str, review: RoleRequestReview, current_user: dict = Depends(get_admin_user)):
    """Review a staff/employee role request (Shop Owner only)."""
    if review.status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Status must be 'approved' or 'rejected'")
    
    # Find shop owned by this user
    shop = await db.shops.find_one({"owner_id": current_user["user_id"], "status": "active"}, {"_id": 0})
    if not shop:
        raise HTTPException(status_code=403, detail="You don't own an active shop")
    
    role_request = await db.role_requests.find_one({
        "id": request_id,
        "requested_role": ROLE_EMPLOYEE,
        "target_shop_id": shop["id"]
    }, {"_id": 0})
    
    if not role_request:
        raise HTTPException(status_code=404, detail="Request not found or not for your shop")
    
    if role_request["status"] != "pending":
        raise HTTPException(status_code=400, detail="Request already reviewed")
    
    now = datetime.now(timezone.utc).isoformat()
    reviewer = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "id": 1, "name": 1})
    
    update_data = {
        "status": review.status,
        "reviewed_by": reviewer["id"] if reviewer else current_user["user_id"],
        "reviewer_name": reviewer["name"] if reviewer else "Shop Owner",
        "reviewed_at": now,
        "remarks": review.remarks or ""
    }
    
    if review.status == "approved":
        # Add employee role to user
        await db.users.update_one(
            {"id": role_request["user_id"]},
            {
                "$addToSet": {"roles": ROLE_EMPLOYEE},
                "$set": {
                    "associated_shop_id": shop["id"],
                    "employment_status": "active",
                    "employed_at": now
                }
            }
        )
        
        # Notify user
        await create_notification(
            role_request["user_id"],
            "Staff Request Approved!",
            f"Great news! {shop['name']} has approved your staff request. You can now access the staff dashboard.",
            "role_approved",
            request_id
        )
    else:
        # Notify user
        await create_notification(
            role_request["user_id"],
            "Staff Request Rejected",
            f"Your request to join {shop['name']} as staff has been rejected. Reason: {review.remarks or 'No reason provided'}",
            "role_rejected",
            request_id
        )
    
    await db.role_requests.update_one({"id": request_id}, {"$set": update_data})
    
    result = await db.role_requests.find_one({"id": request_id}, {"_id": 0})
    return result

# --- Notification Endpoints ---
@api_router.get("/notifications")
async def get_my_notifications(current_user: dict = Depends(get_current_user)):
    """Get user's notifications."""
    notifications = await db.notifications.find(
        {"user_id": current_user["user_id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return notifications

@api_router.get("/notifications/unread-count")
async def get_unread_notification_count(current_user: dict = Depends(get_current_user)):
    """Get count of unread notifications."""
    count = await db.notifications.count_documents({
        "user_id": current_user["user_id"],
        "read": False
    })
    return {"count": count}

@api_router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, current_user: dict = Depends(get_current_user)):
    """Mark a notification as read."""
    result = await db.notifications.find_one_and_update(
        {"id": notification_id, "user_id": current_user["user_id"]},
        {"$set": {"read": True, "read_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Notification not found")
    result.pop("_id", None)
    return result

@api_router.post("/notifications/mark-all-read")
async def mark_all_notifications_read(current_user: dict = Depends(get_current_user)):
    """Mark all notifications as read."""
    now = datetime.now(timezone.utc).isoformat()
    await db.notifications.update_many(
        {"user_id": current_user["user_id"], "read": False},
        {"$set": {"read": True, "read_at": now}}
    )
    return {"success": True}

def format_service_address(user: dict) -> str:
    """Format user's address into a single string"""
    parts = []
    if user.get("address_line1"):
        parts.append(user["address_line1"])
    if user.get("address_line2"):
        parts.append(user["address_line2"])
    if user.get("landmark"):
        parts.append(f"Near {user['landmark']}")
    if user.get("city"):
        parts.append(user["city"])
    if user.get("pincode"):
        parts.append(user["pincode"])
    return ", ".join(parts) if parts else None

# ============== BOOKING ROUTES ==============
async def check_slot_available(date: str, time_slot: str, exclude_booking_id: str = None) -> bool:
    """Check if a slot is available (not already booked) with atomic lock check.
    Checks both legacy bookings and V2 orders collections.
    """
    # Check legacy bookings collection
    query_bookings = {
        "date": date, 
        "time_slot": time_slot, 
        "status": {"$in": ["requested", "confirmed", "rescheduled"]}
    }
    if exclude_booking_id:
        query_bookings["id"] = {"$ne": exclude_booking_id}
    existing_booking = await db.bookings.find_one(query_bookings)
    if existing_booking:
        return False
    
    # Check V2 orders collection (service and combined orders)
    query_orders = {
        "service.date": date,
        "service.time_slot": time_slot,
        "order_type": {"$in": [ORDER_TYPE_SERVICE, ORDER_TYPE_COMBINED]},
        "status": {"$in": [ORDER_STATUS_REQUESTED, ORDER_STATUS_CONFIRMED, ORDER_STATUS_IN_PROGRESS]}
    }
    if exclude_booking_id:
        query_orders["id"] = {"$ne": exclude_booking_id}
    existing_order = await db.orders.find_one(query_orders)
    
    return existing_order is None

async def lock_slot(date: str, time_slot: str, booking_id: str) -> bool:
    """Attempt to lock a slot atomically - returns False if already locked"""
    try:
        # Create a slot lock record atomically
        result = await db.slot_locks.update_one(
            {"date": date, "time_slot": time_slot},
            {"$setOnInsert": {"booking_id": booking_id, "locked_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True
        )
        # If upserted, we got the lock
        if result.upserted_id:
            return True
        # Check if we already own this lock
        existing = await db.slot_locks.find_one({"date": date, "time_slot": time_slot})
        return existing and existing.get("booking_id") == booking_id
    except Exception as e:
        logger.error(f"Slot lock error: {e}")
        return False

async def release_slot(date: str, time_slot: str):
    """Release a slot lock"""
    await db.slot_locks.delete_one({"date": date, "time_slot": time_slot})

async def validate_user_address(user: dict) -> bool:
    """Check if user has set their service address"""
    return bool(user.get("address_line1") and user.get("pincode"))

async def broadcast_booking_update(action: str, booking_data: dict = None):
    """Broadcast booking updates to all connected clients"""
    await ws_manager.broadcast({
        "type": "booking_update",
        "action": action,
        "data": booking_data,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }, "bookings")

@api_router.post("/bookings")
async def create_booking(booking: BookingCreate, current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Validate address is set
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before booking.")
    
    # Generate booking ID first for slot locking
    booking_id = str(uuid.uuid4())
    
    # Try to lock the slot atomically
    if not await lock_slot(booking.date, booking.time_slot, booking_id):
        # Double check if slot is actually booked
        if not await check_slot_available(booking.date, booking.time_slot):
            raise HTTPException(status_code=409, detail="This slot is no longer available. Please select another time.")
    
    # Get dynamic price range
    price_range = await get_dynamic_price_range(booking.service_type, booking.tank_size)
    
    # Get user's service address
    service_address = format_service_address(user)
    
    now = datetime.now(timezone.utc).isoformat()
    booking_doc = {
        "id": booking_id,
        "user_id": current_user["user_id"],
        "user_name": user["name"],
        "user_phone": user["phone"],
        "service_address": service_address,
        "service_type": booking.service_type,
        "tank_size": booking.tank_size,
        "date": booking.date,
        "time_slot": booking.time_slot,
        "notes": booking.notes or "",
        "status": "requested",
        "price_range": price_range,
        "extra_charges": [],
        "estimated_total": price_range,
        "final_price": None,
        "created_at": now,
        "updated_at": now
    }
    await db.bookings.insert_one(booking_doc)
    # Remove MongoDB _id before returning
    booking_doc.pop("_id", None)
    
    # Broadcast update
    await broadcast_booking_update("created", booking_doc)
    
    return booking_doc

@api_router.post("/bookings/with-extras")
async def create_booking_with_extras(booking: BookingCreateWithExtras, current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Validate address is set
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before booking.")
    
    # Generate booking ID first for slot locking
    booking_id = str(uuid.uuid4())
    
    # Try to lock the slot atomically
    if not await lock_slot(booking.date, booking.time_slot, booking_id):
        if not await check_slot_available(booking.date, booking.time_slot):
            raise HTTPException(status_code=409, detail="This slot is no longer available. Please select another time.")
    
    # Get dynamic price range
    price_range = await get_dynamic_price_range(booking.service_type, booking.tank_size)
    
    # Get user's service address
    service_address = format_service_address(user)
    
    # Get extra charges details
    extra_charges_list = []
    extras_total = 0
    if booking.extra_charges:
        charges = await db.extra_charges.find(
            {"id": {"$in": booking.extra_charges}, "is_active": True},
            {"_id": 0}
        ).to_list(20)
        extra_charges_list = [{"id": c["id"], "name": c["name"], "price": c["price"]} for c in charges]
        extras_total = sum(c["price"] for c in charges)
    
    # Calculate estimated total
    service = await db.services.find_one({"service_key": booking.service_type, "is_active": True}, {"_id": 0})
    if service:
        pricing = service["pricing"]
        size_key = f"{booking.tank_size}_min"
        base_min = pricing.get(size_key, 0)
        size_key_max = f"{booking.tank_size}_max"
        base_max = pricing.get(size_key_max, 0)
        estimated_total = f"₹{base_min + extras_total:,} - ₹{base_max + extras_total:,}"
    else:
        estimated_total = price_range
    
    now = datetime.now(timezone.utc).isoformat()
    booking_doc = {
        "id": booking_id,
        "user_id": current_user["user_id"],
        "user_name": user["name"],
        "user_phone": user["phone"],
        "service_address": service_address,
        "service_type": booking.service_type,
        "tank_size": booking.tank_size,
        "date": booking.date,
        "time_slot": booking.time_slot,
        "notes": booking.notes or "",
        "status": "requested",
        "price_range": price_range,
        "extra_charges": extra_charges_list,
        "estimated_total": estimated_total,
        "final_price": None,
        "created_at": now,
        "updated_at": now
    }
    await db.bookings.insert_one(booking_doc)
    # Remove MongoDB _id before returning
    booking_doc.pop("_id", None)
    
    # Broadcast update
    await broadcast_booking_update("created", booking_doc)
    
    return booking_doc

@api_router.get("/bookings", response_model=List[BookingResponse])
async def get_user_bookings(current_user: dict = Depends(get_current_user)):
    bookings = await db.bookings.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return [BookingResponse(**b) for b in bookings]

class UserRescheduleRequest(BaseModel):
    new_date: str
    new_time: str

async def check_reschedule_restriction(booking_date: str, booking_time: str) -> tuple:
    """Check if reschedule is allowed based on admin config"""
    config = await get_app_config()
    if not config.get("reschedule_restriction_enabled", False):
        return True, ""
    
    restriction_hours = config.get("reschedule_restriction_hours", 24)
    
    # Parse booking datetime
    try:
        from datetime import datetime as dt
        booking_dt_str = f"{booking_date} {booking_time}"
        # Handle AM/PM format
        booking_dt = dt.strptime(booking_dt_str, "%Y-%m-%d %I:%M %p")
        now = dt.now()
        
        hours_until_booking = (booking_dt - now).total_seconds() / 3600
        
        if hours_until_booking < restriction_hours:
            return False, f"Cannot reschedule within {restriction_hours} hours of the booking time."
    except Exception as e:
        logger.error(f"Error checking reschedule restriction: {e}")
    
    return True, ""

@api_router.patch("/bookings/{booking_id}/reschedule", response_model=BookingResponse)
async def user_reschedule_booking(
    booking_id: str,
    reschedule: UserRescheduleRequest,
    current_user: dict = Depends(get_current_user)
):
    # Find booking and verify ownership
    booking = await db.bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized to modify this booking")
    if booking["status"] not in ["requested", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot reschedule confirmed or completed bookings")
    
    # Check user has address
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before rescheduling.")
    
    # Check reschedule restriction
    can_reschedule, restriction_msg = await check_reschedule_restriction(booking["date"], booking["time_slot"])
    if not can_reschedule:
        raise HTTPException(status_code=400, detail=restriction_msg)
    
    # Store old slot info
    old_date = booking["date"]
    old_time_slot = booking["time_slot"]
    
    # Try to lock the new slot atomically
    if not await lock_slot(reschedule.new_date, reschedule.new_time, booking_id):
        if not await check_slot_available(reschedule.new_date, reschedule.new_time, booking_id):
            raise HTTPException(status_code=409, detail="This slot is no longer available. Please select another time.")
    
    # Release the old slot
    await release_slot(old_date, old_time_slot)
    
    update_data = {
        "date": reschedule.new_date,
        "time_slot": reschedule.new_time,
        "status": "rescheduled",
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    result = await db.bookings.find_one_and_update(
        {"id": booking_id},
        {"$set": update_data},
        return_document=True
    )
    result.pop("_id", None)
    
    # Broadcast update
    await broadcast_booking_update("rescheduled", result)
    
    return BookingResponse(**result)

@api_router.patch("/bookings/{booking_id}/cancel", response_model=BookingResponse)
async def user_cancel_booking(
    booking_id: str,
    current_user: dict = Depends(get_current_user)
):
    # Find booking and verify ownership
    booking = await db.bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized to modify this booking")
    if booking["status"] not in ["requested", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot cancel confirmed or completed bookings")
    
    # Release the slot
    await release_slot(booking["date"], booking["time_slot"])
    
    update_data = {
        "status": "cancelled",
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    result = await db.bookings.find_one_and_update(
        {"id": booking_id},
        {"$set": update_data},
        return_document=True
    )
    result.pop("_id", None)
    
    # Broadcast update
    await broadcast_booking_update("cancelled", result)
    
    return BookingResponse(**result)

@api_router.get("/admin/bookings", response_model=List[BookingResponse])
async def get_all_bookings(current_user: dict = Depends(get_admin_user)):
    bookings = await db.bookings.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return [BookingResponse(**b) for b in bookings]

@api_router.patch("/admin/bookings/{booking_id}", response_model=BookingResponse)
async def update_booking_status(
    booking_id: str, 
    update: BookingStatusUpdate, 
    current_user: dict = Depends(get_admin_user)
):
    # Get the current booking
    booking = await db.bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    update_data = {
        "status": update.status,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Handle reschedule by admin
    if update.reschedule_date and update.reschedule_time:
        old_date = booking["date"]
        old_time_slot = booking["time_slot"]
        
        # Lock new slot
        if not await lock_slot(update.reschedule_date, update.reschedule_time, booking_id):
            if not await check_slot_available(update.reschedule_date, update.reschedule_time, booking_id):
                raise HTTPException(status_code=409, detail="This slot is no longer available.")
        
        # Release old slot
        await release_slot(old_date, old_time_slot)
        
        update_data["date"] = update.reschedule_date
        update_data["time_slot"] = update.reschedule_time
    
    # Handle cancellation - release slot
    if update.status in ["cancelled", "rejected"]:
        await release_slot(booking["date"], booking["time_slot"])
    
    # Handle completion - release slot lock but keep booking
    if update.status == "completed":
        await release_slot(booking["date"], booking["time_slot"])
    
    result = await db.bookings.find_one_and_update(
        {"id": booking_id},
        {"$set": update_data},
        return_document=True
    )
    result.pop("_id", None)
    
    # Broadcast update
    await broadcast_booking_update("status_changed", result)
    
    return BookingResponse(**result)

# ============== REVIEW ROUTES ==============
class BookingReviewCreate(BaseModel):
    booking_id: str
    rating: int
    feedback: str

@api_router.post("/reviews", response_model=ReviewResponse)
async def create_review(review: ReviewCreate, current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if review.rating < 1 or review.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    
    review_doc = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["user_id"],
        "user_name": user["name"],
        "rating": review.rating,
        "feedback": review.feedback,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.reviews.insert_one(review_doc)
    return ReviewResponse(**review_doc)

@api_router.post("/reviews/booking", response_model=ReviewResponse)
async def create_booking_review(review: BookingReviewCreate, current_user: dict = Depends(get_current_user)):
    """Create a review for a completed booking"""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify booking exists, belongs to user, and is completed
    booking = await db.bookings.find_one({"id": review.booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    if booking["status"] != "completed":
        raise HTTPException(status_code=400, detail="Can only review completed bookings")
    
    # Check if already reviewed
    existing = await db.reviews.find_one({"booking_id": review.booking_id})
    if existing:
        raise HTTPException(status_code=400, detail="Already reviewed this booking")
    
    if review.rating < 1 or review.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    
    review_doc = {
        "id": str(uuid.uuid4()),
        "booking_id": review.booking_id,
        "user_id": current_user["user_id"],
        "user_name": user["name"],
        "rating": review.rating,
        "feedback": review.feedback,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.reviews.insert_one(review_doc)
    return ReviewResponse(**review_doc)

@api_router.get("/reviews/approved", response_model=List[ReviewResponse])
async def get_approved_reviews():
    reviews = await db.reviews.find({"status": "approved"}, {"_id": 0}).sort("created_at", -1).to_list(50)
    return [ReviewResponse(**r) for r in reviews]

@api_router.get("/reviews/mine", response_model=List[ReviewResponse])
async def get_my_reviews(current_user: dict = Depends(get_current_user)):
    reviews = await db.reviews.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return [ReviewResponse(**r) for r in reviews]

@api_router.get("/reviews/my-reviewed-bookings")
async def get_my_reviewed_bookings(current_user: dict = Depends(get_current_user)):
    """Get list of booking IDs that the user has already reviewed"""
    reviews = await db.reviews.find(
        {"user_id": current_user["user_id"], "booking_id": {"$exists": True, "$ne": None}},
        {"_id": 0, "booking_id": 1}
    ).to_list(100)
    return [r["booking_id"] for r in reviews if r.get("booking_id")]

@api_router.get("/admin/reviews", response_model=List[ReviewResponse])
async def get_all_reviews(current_user: dict = Depends(get_admin_user)):
    reviews = await db.reviews.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return [ReviewResponse(**r) for r in reviews]

@api_router.patch("/admin/reviews/{review_id}")
async def update_review_status(
    review_id: str, 
    status: str, 
    current_user: dict = Depends(get_admin_user)
):
    if status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    result = await db.reviews.find_one_and_update(
        {"id": review_id},
        {"$set": {"status": status}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Review not found")
    
    result.pop("_id", None)
    return ReviewResponse(**result)

# ============== AI CHAT ROUTES ==============
# FAQ cache for common questions
FAQ_CACHE = {
    "feed": "Feed most fish once or twice daily, only what they finish in 30-60 seconds. Overfeeding causes dirty water.",
    "water change": "Change 20-30% water weekly for most tanks. Use dechlorinated water at similar temperature.",
    "cloudy": "Cloudy water usually means overfeeding or new tank syndrome. Reduce feeding and do a 25% water change.",
    "cycle": "New tanks need 4-6 weeks to cycle. Add fish slowly, test water weekly. Consider booking our setup service.",
    "dying": "Check water temperature, ammonia levels, and recent changes. For serious issues, book a maintenance visit with us.",
    "algae": "Reduce light to 8 hours daily, avoid overfeeding, and do regular water changes. Some algae is normal.",
    "tank size": "General rule: 1 inch of fish per gallon for small fish. Goldfish need 20+ gallons each.",
    "compatible": "Avoid mixing aggressive with peaceful fish. Research before adding new fish or ask us during a service visit.",
    "filter": "Rinse filter media in old tank water monthly. Never use tap water as it kills good bacteria.",
    "temperature": "Most tropical fish need 75-80F (24-27C). Get a reliable heater and thermometer for your tank."
}

def check_faq_cache(message: str) -> str:
    """Check if message matches FAQ cache"""
    message_lower = message.lower()
    for key, answer in FAQ_CACHE.items():
        if key in message_lower:
            return answer
    return None

async def get_daily_usage(user_id: str) -> int:
    """Get user's AI usage count for today"""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    count = await db.ai_usage.count_documents({
        "user_id": user_id,
        "date": today
    })
    return count

async def increment_daily_usage(user_id: str):
    """Increment user's AI usage for today"""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    await db.ai_usage.insert_one({
        "user_id": user_id,
        "date": today,
        "created_at": datetime.now(timezone.utc).isoformat()
    })

@api_router.get("/chat/usage")
async def get_chat_usage(current_user: dict = Depends(get_current_user)):
    """Get user's daily AI usage status"""
    config = await get_app_config()
    ai_enabled = config.get("ai_enabled", True)
    ai_limit = config.get("ai_daily_limit", 3)
    
    usage = await get_daily_usage(current_user["user_id"])
    return {
        "used": usage,
        "limit": ai_limit,
        "remaining": max(0, ai_limit - usage) if ai_limit > 0 else 999,
        "ai_enabled": ai_enabled,
        "unlimited": ai_limit == 0
    }

@api_router.get("/chat/faq")
async def get_faq():
    """Get FAQ list to display before AI chat"""
    return [
        {"question": "How often should I feed my fish?", "answer": FAQ_CACHE["feed"]},
        {"question": "How often to change water?", "answer": FAQ_CACHE["water change"]},
        {"question": "Why is my water cloudy?", "answer": FAQ_CACHE["cloudy"]},
        {"question": "How to cycle a new tank?", "answer": FAQ_CACHE["cycle"]},
        {"question": "How to control algae?", "answer": FAQ_CACHE["algae"]},
        {"question": "What tank size do I need?", "answer": FAQ_CACHE["tank size"]}
    ]

@api_router.post("/chat", response_model=ChatResponse)
async def chat_with_ai(message: ChatMessage, current_user: dict = Depends(get_current_user)):
    # Get admin config
    config = await get_app_config()
    ai_enabled = config.get("ai_enabled", True)
    ai_limit = config.get("ai_daily_limit", 3)
    
    # Check if AI is enabled
    if not ai_enabled:
        raise HTTPException(
            status_code=403, 
            detail="AI assistant is currently disabled. Please check back later."
        )
    
    # Check daily limit (0 means unlimited)
    if ai_limit > 0:
        usage = await get_daily_usage(current_user["user_id"])
        if usage >= ai_limit:
            raise HTTPException(
                status_code=429, 
                detail=f"Daily limit reached. You have {ai_limit} free AI questions per day."
            )
    
    # Check FAQ cache first
    cached_response = check_faq_cache(message.message)
    if cached_response:
        # Store in history but don't count against limit for cached responses
        chat_doc = {
            "id": str(uuid.uuid4()),
            "user_id": current_user["user_id"],
            "user_message": message.message,
            "ai_response": cached_response,
            "cached": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.chat_history.insert_one(chat_doc)
        return ChatResponse(response=cached_response)
    
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"aqua_{current_user['user_id']}",
            system_message="""You are Aqua Intelligence™ for Aquaworld Nature Gallery in Hiranandani, Thane.

CRITICAL: Keep all responses under 3 sentences unless user asks for more detail. Be brief.

Rules:
Plain text only. No markdown, bullets, or symbols.
Very short replies. One paragraph max.
Practical tips only.
For complex issues, suggest booking a service.

End with a brief follow-up question only if needed."""
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=message.message)
        response = await chat.send_message(user_message)
        
        # Increment usage count
        await increment_daily_usage(current_user["user_id"])
        
        # Store chat in database
        chat_doc = {
            "id": str(uuid.uuid4()),
            "user_id": current_user["user_id"],
            "user_message": message.message,
            "ai_response": response,
            "cached": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.chat_history.insert_one(chat_doc)
        
        return ChatResponse(response=response)
    except Exception as e:
        logger.error(f"AI Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail="Unable to process your request. Please try again.")

@api_router.get("/chat/history")
async def get_chat_history(current_user: dict = Depends(get_current_user)):
    history = await db.chat_history.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return history

# ============== AVAILABILITY ROUTES ==============
# Note: Time slots are now managed via business_config in the database
ALL_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

async def get_default_time_slots():
    """Get default time slots from business config."""
    return await get_time_slots_list()

def get_default_day_slots_sync():
    """Return default day-wise slot configuration (sync fallback)."""
    default_slots = ["09:00 AM", "10:00 AM", "11:00 AM", "12:00 PM", "02:00 PM", "03:00 PM", "04:00 PM", "05:00 PM"]
    return {day: default_slots.copy() for day in ALL_DAYS}

async def get_default_day_slots_async():
    """Return default day-wise slot configuration from business config."""
    time_slots = await get_time_slots_list()
    return {day: time_slots.copy() for day in ALL_DAYS}

async def get_slot_settings():
    """Get slot settings or return defaults"""
    settings = await db.settings.find_one({"type": "slots"}, {"_id": 0})
    default_slots = await get_default_day_slots_async()
    
    if not settings:
        # Get working days from business config
        business_config = await get_business_config()
        working_days_config = business_config.get("working_days", {})
        working_days = [day for day, is_working in working_days_config.items() if is_working]
        # Capitalize day names to match format
        working_days = [day.capitalize() for day in working_days]
        
        return {
            "working_days": working_days if working_days else ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "day_slots": default_slots,
            "disabled_dates": []
        }
    
    # Handle legacy format (time_slots as single array)
    if "time_slots" in settings and "day_slots" not in settings:
        settings["day_slots"] = {day: settings["time_slots"] for day in ALL_DAYS}
    if "day_slots" not in settings:
        settings["day_slots"] = default_slots
    return settings

@api_router.get("/availability")
async def get_availability(date: str):
    from datetime import datetime as dt
    
    # Get slot settings
    slot_settings = await get_slot_settings()
    
    # Check if date's day is a working day
    try:
        date_obj = dt.strptime(date, "%Y-%m-%d")
        day_name = date_obj.strftime("%A")
        
        if day_name not in slot_settings.get("working_days", []):
            return {"date": date, "available_slots": [], "day_off": True, "reason": "non_working_day"}
        
        # Check if date is disabled
        if date in slot_settings.get("disabled_dates", []):
            return {"date": date, "available_slots": [], "day_off": True, "reason": "blocked_date"}
    except Exception:
        return {"date": date, "available_slots": [], "day_off": True, "reason": "invalid_date"}
    
    # Get booked slots for the date (check both legacy bookings and V2 orders)
    booked = await db.bookings.find(
        {"date": date, "status": {"$in": ["requested", "confirmed"]}},
        {"_id": 0, "time_slot": 1}
    ).to_list(100)
    
    # Also check V2 orders with service
    v2_booked = await db.orders.find(
        {"service.date": date, "status": {"$in": ["requested", "confirmed", "in_progress"]}},
        {"_id": 0, "service.time_slot": 1}
    ).to_list(100)
    
    booked_slots = [b["time_slot"] for b in booked]
    booked_slots.extend([o["service"]["time_slot"] for o in v2_booked if o.get("service")])
    
    # Get day-specific time slots
    day_slots = slot_settings.get("day_slots", {})
    default_slots = await get_time_slots_list()
    all_slots = day_slots.get(day_name, default_slots)
    
    available_slots = [slot for slot in all_slots if slot not in booked_slots]
    return {"date": date, "available_slots": available_slots, "day_off": False, "day": day_name}

@api_router.get("/slot-settings")
async def get_slot_settings_public():
    """Public endpoint to get slot settings for calendar display"""
    settings = await get_slot_settings()
    return {
        "working_days": settings.get("working_days", []),
        "disabled_dates": settings.get("disabled_dates", []),
        "day_slots": settings.get("day_slots", await get_default_day_slots_async())
    }

# ============== SLOT MANAGEMENT ROUTES ==============
class DaySlotsUpdate(BaseModel):
    working_days: List[str]
    day_slots: dict  # {day_name: [slot1, slot2, ...]}
    disabled_dates: Optional[List[str]] = []

@api_router.get("/admin/slots")
async def get_slot_settings_admin(current_user: dict = Depends(get_admin_user)):
    """Get slot settings for admin"""
    settings = await get_slot_settings()
    return settings

@api_router.put("/admin/slots")
async def update_slot_settings(settings: DaySlotsUpdate, current_user: dict = Depends(get_admin_user)):
    """Update slot settings with day-wise configuration"""
    settings_doc = {
        "type": "slots",
        "working_days": settings.working_days,
        "day_slots": settings.day_slots,
        "disabled_dates": settings.disabled_dates or [],
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.settings.update_one(
        {"type": "slots"},
        {"$set": settings_doc},
        upsert=True
    )
    return settings_doc

# ============== SOCIAL LINKS ROUTES ==============
class SocialLinksUpdate(BaseModel):
    whatsapp_number: Optional[str] = None
    whatsapp_link: Optional[str] = None
    instagram_link: Optional[str] = None

@api_router.get("/settings/social")
async def get_social_links():
    """Get social links (public)"""
    settings = await db.settings.find_one({"type": "social"}, {"_id": 0})
    if not settings:
        return {
            "whatsapp_number": None,
            "whatsapp_link": None,
            "instagram_link": None,
            "whatsapp_active": False,
            "instagram_active": False
        }
    return {
        **settings,
        "whatsapp_active": bool(settings.get("whatsapp_number") or settings.get("whatsapp_link")),
        "instagram_active": bool(settings.get("instagram_link"))
    }

@api_router.put("/admin/settings/social")
async def update_social_links(links: SocialLinksUpdate, current_user: dict = Depends(get_admin_user)):
    """Update social links"""
    settings_doc = {
        "type": "social",
        "whatsapp_number": links.whatsapp_number,
        "whatsapp_link": links.whatsapp_link,
        "instagram_link": links.instagram_link,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.settings.update_one(
        {"type": "social"},
        {"$set": settings_doc},
        upsert=True
    )
    return {
        **settings_doc,
        "whatsapp_active": bool(links.whatsapp_number or links.whatsapp_link),
        "instagram_active": bool(links.instagram_link)
    }

# ============== APP CONFIG ROUTES (Admin Control Center) ==============
class AppConfigUpdate(BaseModel):
    admin_phone: Optional[str] = None
    ai_enabled: Optional[bool] = None
    ai_daily_limit: Optional[int] = None
    reschedule_restriction_enabled: Optional[bool] = None
    reschedule_restriction_hours: Optional[int] = None
    min_product_order_value: Optional[int] = None

@api_router.get("/admin/config")
async def get_admin_config(current_user: dict = Depends(get_admin_user)):
    """Get app configuration"""
    config = await get_app_config()
    return config

@api_router.put("/admin/config")
async def update_admin_config(config_update: AppConfigUpdate, current_user: dict = Depends(get_admin_user)):
    """Update app configuration"""
    current_config = await get_app_config()
    
    # Update only provided fields
    update_doc = {"type": "app_config", "updated_at": datetime.now(timezone.utc).isoformat()}
    
    if config_update.admin_phone is not None:
        update_doc["admin_phone"] = config_update.admin_phone
    else:
        update_doc["admin_phone"] = current_config.get("admin_phone", "9221802706")
    
    if config_update.ai_enabled is not None:
        update_doc["ai_enabled"] = config_update.ai_enabled
    else:
        update_doc["ai_enabled"] = current_config.get("ai_enabled", True)
    
    if config_update.ai_daily_limit is not None:
        update_doc["ai_daily_limit"] = config_update.ai_daily_limit
    else:
        update_doc["ai_daily_limit"] = current_config.get("ai_daily_limit", 3)
    
    if config_update.reschedule_restriction_enabled is not None:
        update_doc["reschedule_restriction_enabled"] = config_update.reschedule_restriction_enabled
    else:
        update_doc["reschedule_restriction_enabled"] = current_config.get("reschedule_restriction_enabled", False)
    
    if config_update.reschedule_restriction_hours is not None:
        update_doc["reschedule_restriction_hours"] = config_update.reschedule_restriction_hours
    else:
        update_doc["reschedule_restriction_hours"] = current_config.get("reschedule_restriction_hours", 24)
    
    if config_update.min_product_order_value is not None:
        update_doc["min_product_order_value"] = config_update.min_product_order_value
    else:
        update_doc["min_product_order_value"] = current_config.get("min_product_order_value", 500)
    
    await db.settings.update_one(
        {"type": "app_config"},
        {"$set": update_doc},
        upsert=True
    )
    return update_doc

# ============== PRODUCT STORE ROUTES ==============
class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
    category: str = "General"
    image_url: Optional[str] = None
    stock: int = 0
    is_active: bool = True

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    image_url: Optional[str] = None
    stock: Optional[int] = None
    is_active: Optional[bool] = None

@api_router.get("/products")
async def get_products(category: Optional[str] = None):
    """Get all active products (public)"""
    query = {"is_active": True}
    if category:
        query["category"] = category
    products = await db.products.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    return products

@api_router.get("/products/{product_id}")
async def get_product(product_id: str):
    """Get single product"""
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@api_router.get("/admin/products")
async def get_all_products(current_user: dict = Depends(get_admin_user)):
    """Get all products including inactive (admin)"""
    products = await db.products.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return products

@api_router.post("/admin/products")
async def create_product(product: ProductCreate, current_user: dict = Depends(get_admin_user)):
    """Create new product"""
    now = datetime.now(timezone.utc).isoformat()
    product_doc = {
        "id": str(uuid.uuid4()),
        **product.dict(),
        "created_at": now,
        "updated_at": now
    }
    await db.products.insert_one(product_doc)
    product_doc.pop("_id", None)
    return product_doc

@api_router.put("/admin/products/{product_id}")
async def update_product(product_id: str, product: ProductUpdate, current_user: dict = Depends(get_admin_user)):
    """Update product"""
    existing = await db.products.find_one({"id": product_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Product not found")
    
    update_data = {"updated_at": datetime.now(timezone.utc).isoformat()}
    for field, value in product.dict().items():
        if value is not None:
            update_data[field] = value
    
    result = await db.products.find_one_and_update(
        {"id": product_id},
        {"$set": update_data},
        return_document=True
    )
    result.pop("_id", None)
    return result

@api_router.delete("/admin/products/{product_id}")
async def delete_product(product_id: str, current_user: dict = Depends(get_admin_user)):
    """Delete product"""
    result = await db.products.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted"}

@api_router.get("/products/categories/list")
async def get_product_categories():
    """Get unique product categories"""
    categories = await db.products.distinct("category", {"is_active": True})
    return categories or ["General"]

# ============== STATS ROUTES ==============
@api_router.get("/admin/stats")
async def get_admin_stats(current_user: dict = Depends(get_admin_user)):
    total_bookings = await db.bookings.count_documents({})
    pending_bookings = await db.bookings.count_documents({"status": "requested"})
    confirmed_bookings = await db.bookings.count_documents({"status": "confirmed"})
    completed_bookings = await db.bookings.count_documents({"status": "completed"})
    
    total_reviews = await db.reviews.count_documents({})
    pending_reviews = await db.reviews.count_documents({"status": "pending"})
    approved_reviews = await db.reviews.count_documents({"status": "approved"})
    
    total_users = await db.users.count_documents({})
    
    return {
        "bookings": {
            "total": total_bookings,
            "pending": pending_bookings,
            "confirmed": confirmed_bookings,
            "completed": completed_bookings
        },
        "reviews": {
            "total": total_reviews,
            "pending": pending_reviews,
            "approved": approved_reviews
        },
        "users": total_users
    }

# ============== EXPORT TO EXCEL ==============
from fastapi.responses import StreamingResponse
import io
import csv

@api_router.get("/admin/export/bookings")
async def export_bookings_and_orders(current_user: dict = Depends(get_admin_user)):
    """Export all bookings AND product orders to CSV"""
    bookings = await db.bookings.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    orders = await db.product_orders.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # ---- BOOKINGS SHEET ----
    writer.writerow(["=== SERVICE BOOKINGS ==="])
    writer.writerow([
        "Type", "Customer Name", "Phone", "Service Address",
        "Service Type", "Tank Size", "Date", "Time Slot",
        "Status", "Price Range", "AMC", "Notes", "Created"
    ])
    
    for b in bookings:
        writer.writerow([
            "BOOKING",
            b.get("user_name", ""),
            b.get("user_phone", ""),
            b.get("service_address", "N/A"),
            b.get("service_type", "").capitalize(),
            b.get("tank_size", "").capitalize(),
            b.get("date", ""),
            b.get("time_slot", ""),
            b.get("status", "").capitalize(),
            b.get("price_range", ""),
            "Yes" if b.get("is_amc") else "No",
            b.get("notes", ""),
            b.get("created_at", "")[:10] if b.get("created_at") else ""
        ])
    
    writer.writerow([])
    
    # ---- ORDERS SHEET ----
    writer.writerow(["=== PRODUCT ORDERS ==="])
    writer.writerow([
        "Type", "Customer Name", "Phone", "Delivery Address",
        "Items", "Total (INR)", "Order Status", "Payment Status",
        "Payment Method", "Notes", "Created"
    ])
    
    for o in orders:
        items_str = "; ".join([f"{it.get('name','')} x{it.get('quantity','')}" for it in (o.get("items") or [])])
        writer.writerow([
            "ORDER",
            o.get("user_name", ""),
            o.get("user_phone", ""),
            o.get("delivery_address", "N/A"),
            items_str,
            o.get("total", 0),
            o.get("status", "").capitalize(),
            o.get("payment_status", "").capitalize(),
            o.get("payment_method", ""),
            o.get("notes", ""),
            o.get("created_at", "")[:10] if o.get("created_at") else ""
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=aquaworld_export_{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv"
        }
    )


@api_router.get("/admin/customer-activity")
async def get_customer_activity(current_user: dict = Depends(get_admin_user)):
    """Get bookings and orders grouped by customer phone"""
    bookings = await db.bookings.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    orders = await db.product_orders.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    
    customers = {}
    for b in bookings:
        phone = b.get("user_phone", "unknown")
        if phone not in customers:
            customers[phone] = {"name": b.get("user_name", ""), "phone": phone, "bookings": [], "orders": []}
        customers[phone]["bookings"].append(b)
        if b.get("user_name"):
            customers[phone]["name"] = b["user_name"]
    
    for o in orders:
        phone = o.get("user_phone", "unknown")
        if phone not in customers:
            customers[phone] = {"name": o.get("user_name", ""), "phone": phone, "bookings": [], "orders": []}
        customers[phone]["orders"].append(o)
        if o.get("user_name"):
            customers[phone]["name"] = o["user_name"]
    
    result = sorted(customers.values(), key=lambda c: len(c["bookings"]) + len(c["orders"]), reverse=True)
    return result

# ============== SERVICES & PRICING ROUTES ==============
@api_router.get("/services")
async def get_services():
    """Get all active services with pricing (public endpoint)"""
    await init_default_services()
    services = await db.services.find({"is_active": True}, {"_id": 0}).to_list(50)
    return services

@api_router.get("/admin/services")
async def get_all_services(current_user: dict = Depends(get_admin_user)):
    """Get all services including inactive (admin only)"""
    await init_default_services()
    services = await db.services.find({}, {"_id": 0}).to_list(50)
    return services

@api_router.post("/admin/services", response_model=ServiceResponse)
async def create_service(service: ServiceCreate, current_user: dict = Depends(get_admin_user)):
    now = datetime.now(timezone.utc).isoformat()
    service_doc = {
        "id": str(uuid.uuid4()),
        "name": service.name,
        "service_key": service.service_key,
        "description": service.description,
        "pricing": service.pricing.model_dump(),
        "is_active": service.is_active,
        "created_at": now,
        "updated_at": now
    }
    await db.services.insert_one(service_doc)
    return ServiceResponse(**service_doc)

@api_router.put("/admin/services/{service_id}", response_model=ServiceResponse)
async def update_service(service_id: str, service: ServiceCreate, current_user: dict = Depends(get_admin_user)):
    update_data = {
        "name": service.name,
        "service_key": service.service_key,
        "description": service.description,
        "pricing": service.pricing.model_dump(),
        "is_active": service.is_active,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    result = await db.services.find_one_and_update(
        {"id": service_id},
        {"$set": update_data},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Service not found")
    result.pop("_id", None)
    return ServiceResponse(**result)

@api_router.delete("/admin/services/{service_id}")
async def delete_service(service_id: str, current_user: dict = Depends(get_admin_user)):
    result = await db.services.delete_one({"id": service_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Service not found")
    return {"message": "Service deleted"}

# ============== EXTRA CHARGES ROUTES ==============
@api_router.get("/extra-charges")
async def get_extra_charges():
    """Get all active extra charges (public endpoint)"""
    charges = await db.extra_charges.find({"is_active": True}, {"_id": 0}).to_list(50)
    return charges

@api_router.get("/admin/extra-charges")
async def get_all_extra_charges(current_user: dict = Depends(get_admin_user)):
    """Get all extra charges including inactive (admin only)"""
    charges = await db.extra_charges.find({}, {"_id": 0}).to_list(50)
    return charges

@api_router.post("/admin/extra-charges", response_model=ExtraChargeResponse)
async def create_extra_charge(charge: ExtraChargeCreate, current_user: dict = Depends(get_admin_user)):
    charge_doc = {
        "id": str(uuid.uuid4()),
        "name": charge.name,
        "description": charge.description,
        "price": charge.price,
        "is_active": charge.is_active,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.extra_charges.insert_one(charge_doc)
    return ExtraChargeResponse(**charge_doc)

@api_router.put("/admin/extra-charges/{charge_id}", response_model=ExtraChargeResponse)
async def update_extra_charge(charge_id: str, charge: ExtraChargeCreate, current_user: dict = Depends(get_admin_user)):
    update_data = {
        "name": charge.name,
        "description": charge.description,
        "price": charge.price,
        "is_active": charge.is_active
    }
    result = await db.extra_charges.find_one_and_update(
        {"id": charge_id},
        {"$set": update_data},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Extra charge not found")
    result.pop("_id", None)
    return ExtraChargeResponse(**result)

@api_router.delete("/admin/extra-charges/{charge_id}")
async def delete_extra_charge(charge_id: str, current_user: dict = Depends(get_admin_user)):
    result = await db.extra_charges.delete_one({"id": charge_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Extra charge not found")
    return {"message": "Extra charge deleted"}

# ============== FINAL PRICE CONFIRMATION ==============
@api_router.patch("/admin/bookings/{booking_id}/final-price")
async def set_final_price(booking_id: str, price_update: FinalPriceUpdate, current_user: dict = Depends(get_admin_user)):
    result = await db.bookings.find_one_and_update(
        {"id": booking_id},
        {"$set": {"final_price": price_update.final_price, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Booking not found")
    result.pop("_id", None)
    return result

# ============== WEBSOCKET ENDPOINTS ==============
@app.websocket("/ws/bookings")
async def websocket_bookings(websocket: WebSocket):
    await ws_manager.connect(websocket, "bookings")
    try:
        while True:
            # Keep connection alive, listen for pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, "bookings")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        ws_manager.disconnect(websocket, "bookings")

# ============== IMAGE UPLOAD ==============
@api_router.post("/upload/image")
async def upload_image(file: UploadFile = File(...), current_user: dict = Depends(get_admin_user)):
    """Upload an image and return its URL"""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    # Generate unique filename
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"{uuid.uuid4()}.{ext}"
    filepath = UPLOAD_DIR / filename
    
    # Save file
    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)
    
    # Return relative URL
    return {"url": f"/api/uploads/{filename}", "filename": filename}

@api_router.get("/uploads/{filename}")
async def get_uploaded_file(filename: str):
    """Serve uploaded files"""
    from fastapi.responses import FileResponse
    filepath = UPLOAD_DIR / filename
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(filepath)

# ============== PRODUCT ORDERS ==============
class CartItem(BaseModel):
    product_id: str
    quantity: int = 1

class ProductOrderCreate(BaseModel):
    items: List[CartItem]
    with_booking: bool = False
    booking_id: Optional[str] = None
    delivery_address: Optional[str] = None
    notes: Optional[str] = ""

@api_router.post("/orders")
async def create_product_order(order: ProductOrderCreate, current_user: dict = Depends(get_current_user)):
    """Create a product order"""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get products and calculate total
    items_with_details = []
    total = 0
    
    for item in order.items:
        product = await db.products.find_one({"id": item.product_id, "is_active": True}, {"_id": 0})
        if not product:
            raise HTTPException(status_code=404, detail=f"Product not found: {item.product_id}")
        if product.get("stock", 0) < item.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for {product['name']}")
        
        item_total = product["price"] * item.quantity
        total += item_total
        items_with_details.append({
            "product_id": item.product_id,
            "name": product["name"],
            "price": product["price"],
            "quantity": item.quantity,
            "subtotal": item_total
        })
    
    # Check minimum order value for product-only orders
    if not order.with_booking and not order.booking_id:
        config = await get_app_config()
        min_order = config.get("min_product_order_value", 500)
        if total < min_order:
            raise HTTPException(
                status_code=400, 
                detail=f"Minimum order value is ₹{min_order} for product-only orders. Your cart: ₹{total}"
            )
    
    # Get delivery address
    delivery_address = order.delivery_address or format_service_address(user)
    if not delivery_address:
        raise HTTPException(status_code=400, detail="Please set your delivery address")
    
    now = datetime.now(timezone.utc).isoformat()
    order_doc = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["user_id"],
        "user_name": user["name"],
        "user_phone": user["phone"],
        "items": items_with_details,
        "total": total,
        "delivery_address": delivery_address,
        "with_booking": order.with_booking,
        "booking_id": order.booking_id,
        "notes": order.notes or "",
        "status": "pending",
        "created_at": now,
        "updated_at": now
    }
    
    await db.product_orders.insert_one(order_doc)
    
    # Update product stock
    for item in order.items:
        await db.products.update_one(
            {"id": item.product_id},
            {"$inc": {"stock": -item.quantity}}
        )
    
    order_doc.pop("_id", None)
    return order_doc

@api_router.get("/orders")
async def get_my_orders(current_user: dict = Depends(get_current_user)):
    """Get user's product orders"""
    orders = await db.product_orders.find(
        {"user_id": current_user["user_id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return orders

@api_router.get("/admin/orders")
async def get_all_orders(current_user: dict = Depends(get_admin_user)):
    """Get all product orders (admin)"""
    orders = await db.product_orders.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return orders

@api_router.patch("/admin/orders/{order_id}")
async def update_order_status(order_id: str, status: str, current_user: dict = Depends(get_admin_user)):
    """Update product order status"""
    if status not in ["pending", "confirmed", "shipped", "delivered", "cancelled"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id},
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # If cancelled, restore stock
    if status == "cancelled":
        for item in result.get("items", []):
            await db.products.update_one(
                {"id": item["product_id"]},
                {"$inc": {"stock": item["quantity"]}}
            )
    
    result.pop("_id", None)
    return result

@api_router.get("/config/public")
async def get_public_config():
    """Get public app configuration"""
    config = await get_app_config()
    upi_settings = await db.settings.find_one({"type": "upi"}, {"_id": 0}) or {}
    return {
        "min_product_order_value": config.get("min_product_order_value", 500),
        "upi_enabled": upi_settings.get("upi_enabled", False),
        "upi_id": upi_settings.get("upi_id", ""),
        "upi_number": upi_settings.get("upi_number", ""),
        "upi_qr_url": upi_settings.get("upi_qr_url", "")
    }

# ============== BUSINESS CONFIGURATION API ==============

@api_router.get("/config/business")
async def get_business_config_endpoint():
    """Get business configuration (public - for frontend dropdowns, etc.)"""
    config = await get_business_config()
    # Return only what frontend needs
    return {
        "tank_sizes": config.get("tank_sizes", []),
        "time_slots": config.get("time_slots", []),
        "booking_statuses": config.get("booking_statuses", []),
        "order_statuses": config.get("order_statuses", []),
        "payment_methods": config.get("payment_methods", []),
        "product_categories": config.get("product_categories", []),
        "business_info": config.get("business_info", {})
    }

@api_router.get("/admin/config/business")
async def get_business_config_admin(current_user: dict = Depends(get_admin_user)):
    """Get full business configuration (admin)"""
    config = await get_business_config()
    return config

@api_router.put("/admin/config/business")
async def update_business_config(
    update_data: dict,
    current_user: dict = Depends(get_super_admin)
):
    """Update business configuration (Super Admin only)"""
    # Get current config
    current = await get_business_config()
    
    # Merge updates
    for key, value in update_data.items():
        if key != "_id" and key != "type":
            current[key] = value
    
    current["type"] = "business_config"
    current["updated_at"] = datetime.now(timezone.utc).isoformat()
    current["updated_by"] = current_user["user_id"]
    
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": current},
        upsert=True
    )
    
    # Remove _id if present
    current.pop("_id", None)
    return current

@api_router.put("/admin/config/business/tank-sizes")
async def update_tank_sizes(
    tank_sizes: List[dict],
    current_user: dict = Depends(get_admin_user)
):
    """Update tank sizes configuration"""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"tank_sizes": tank_sizes, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "tank_sizes": tank_sizes}

@api_router.put("/admin/config/business/time-slots")
async def update_time_slots_config(
    time_slots: List[dict],
    current_user: dict = Depends(get_admin_user)
):
    """Update time slots configuration"""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"time_slots": time_slots, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "time_slots": time_slots}

@api_router.put("/admin/config/business/categories")
async def update_product_categories(
    product_categories: List[dict],
    current_user: dict = Depends(get_admin_user)
):
    """Update product categories configuration"""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"product_categories": product_categories, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "product_categories": product_categories}

@api_router.put("/admin/config/business/faq")
async def update_faq_responses(
    faq_responses: dict,
    current_user: dict = Depends(get_super_admin)
):
    """Update FAQ responses (Super Admin only - affects AI)"""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"faq_responses": faq_responses, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "faq_responses": faq_responses}

@api_router.put("/admin/config/business/info")
async def update_business_info(
    business_info: dict,
    current_user: dict = Depends(get_admin_user)
):
    """Update business information (name, tagline, contact)"""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"business_info": business_info, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "business_info": business_info}

# ============== UNIFIED ORDER ENGINE API ==============

@api_router.post("/v2/orders")
async def create_unified_order_endpoint(order_data: UnifiedOrderCreate, current_user: dict = Depends(get_current_user)):
    """
    Create a unified order (service, product, or combined).
    Inventory is NOT reduced at creation - only on confirmation.
    """
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    has_service = order_data.service is not None
    has_products = order_data.products is not None and len(order_data.products) > 0
    
    if not has_service and not has_products:
        raise HTTPException(status_code=400, detail="Order must include service or products")
    
    order_type = determine_order_type(has_service, has_products)
    service_details = None
    product_snapshots = None
    product_total = 0
    legacy_booking_id = None
    
    # Process service if present
    if has_service:
        svc = order_data.service
        
        # Validate address for service
        if not await validate_user_address(user):
            raise HTTPException(status_code=400, detail="Please set your service address before booking.")
        
        # Generate booking ID for slot locking
        legacy_booking_id = str(uuid.uuid4())
        
        # Lock the slot
        if not await lock_slot(svc.date, svc.time_slot, legacy_booking_id):
            if not await check_slot_available(svc.date, svc.time_slot):
                raise HTTPException(status_code=409, detail="This slot is no longer available. Please select another time.")
        
        # Get dynamic price range
        price_range = await get_dynamic_price_range(svc.service_type, svc.tank_size)
        
        # Process extra charges
        extra_charges_list = []
        extras_total = 0
        if svc.extra_charges:
            for ec in svc.extra_charges:
                if isinstance(ec, dict) and "id" in ec:
                    charge = await db.extra_charges.find_one({"id": ec["id"], "is_active": True}, {"_id": 0})
                    if charge:
                        extra_charges_list.append({"id": charge["id"], "name": charge["name"], "price": charge["price"]})
                        extras_total += charge["price"]
        
        # Calculate estimated total
        service_doc = await db.services.find_one({"service_key": svc.service_type, "is_active": True}, {"_id": 0})
        if service_doc:
            pricing = service_doc["pricing"]
            size_key = f"{svc.tank_size}_min"
            base_price = pricing.get(size_key, 0)
            estimated_total = f"₹{base_price + extras_total:,}+"
        else:
            estimated_total = price_range
        
        service_details = {
            "service_type": svc.service_type,
            "tank_size": svc.tank_size,
            "date": svc.date,
            "time_slot": svc.time_slot,
            "price_range": price_range,
            "extra_charges": extra_charges_list,
            "estimated_total": estimated_total,
            "final_price": None,
            "service_address": format_service_address(user)
        }
    
    # Process products if present
    if has_products:
        # Validate stock availability (don't reserve yet)
        items = [{"product_id": p.product_id, "quantity": p.quantity} for p in order_data.products]
        product_snapshots, product_total, error = await create_product_snapshots(items)
        
        if error:
            # Release slot if we locked one
            if legacy_booking_id and has_service:
                await release_slot(order_data.service.date, order_data.service.time_slot)
            raise HTTPException(status_code=400, detail=error)
        
        # Check minimum order value for product-only orders
        if not has_service:
            config = await get_app_config()
            min_order = config.get("min_product_order_value", 500)
            if product_total < min_order:
                raise HTTPException(
                    status_code=400,
                    detail=f"Minimum order value is ₹{min_order} for product-only orders. Your cart: ₹{product_total:.0f}"
                )
    
    # Get delivery address
    delivery_address = order_data.delivery_address or format_service_address(user)
    if not delivery_address and has_products:
        raise HTTPException(status_code=400, detail="Please set your delivery address")
    
    # Create the unified order
    order = await create_unified_order(
        user=user,
        order_type=order_type,
        service_details=service_details,
        product_snapshots=product_snapshots,
        product_total=product_total,
        delivery_address=delivery_address,
        notes=order_data.notes,
        payment_method=order_data.payment_method,
        legacy_booking_id=legacy_booking_id
    )
    
    # Broadcast update for service orders
    if has_service:
        await broadcast_booking_update("created", order)
    
    return order

@api_router.get("/v2/orders")
async def get_my_unified_orders(current_user: dict = Depends(get_current_user)):
    """Get current user's unified orders."""
    orders = await db.orders.find(
        {"user_id": current_user["user_id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return orders

@api_router.get("/v2/orders/{order_id}")
async def get_unified_order(order_id: str, current_user: dict = Depends(get_current_user)):
    """Get a specific unified order."""
    order = await db.orders.find_one(
        {"id": order_id, "user_id": current_user["user_id"]},
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@api_router.get("/v2/admin/orders")
async def get_all_unified_orders(
    order_type: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(get_admin_user)
):
    """Get all unified orders (admin). Optionally filter by type and status."""
    query = {}
    if order_type:
        query["order_type"] = order_type
    if status:
        query["status"] = status
    
    orders = await db.orders.find(query, {"_id": 0}).sort("created_at", -1).to_list(500)
    return orders

@api_router.patch("/v2/admin/orders/{order_id}")
async def update_unified_order(
    order_id: str,
    update: UnifiedOrderUpdate,
    current_user: dict = Depends(get_admin_user)
):
    """
    Update unified order status and details.
    - Confirms order: reserves inventory
    - Cancels order: restores inventory, requires reason
    """
    if update.status not in ALL_ORDER_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {ALL_ORDER_STATUSES}")
    
    order, error = await update_unified_order_status(
        order_id=order_id,
        new_status=update.status,
        cancellation_reason=update.cancellation_reason,
        service_staff_id=update.service_staff_id,
        delivery_staff_id=update.delivery_staff_id,
        reschedule_date=update.reschedule_date,
        reschedule_time=update.reschedule_time,
        final_price=update.final_price
    )
    
    if error:
        raise HTTPException(status_code=400, detail=error)
    
    # Broadcast update for service orders
    if order.get("service"):
        await broadcast_booking_update("updated", order)
    
    return order

@api_router.get("/v2/staff/orders")
async def get_staff_assigned_orders(current_user: dict = Depends(get_staff_user)):
    """Get orders assigned to current staff member (active orders only)."""
    staff_id = current_user["user_id"]
    
    # Find orders where this staff is assigned and order is active
    active_statuses = [ORDER_STATUS_CONFIRMED, ORDER_STATUS_IN_PROGRESS]
    
    orders = await db.orders.find({
        "$and": [
            {"status": {"$in": active_statuses}},
            {"$or": [
                {"staff_assignment.service_staff_id": staff_id},
                {"staff_assignment.delivery_staff_id": staff_id}
            ]}
        ]
    }, {"_id": 0}).sort("created_at", -1).to_list(100)
    
    # Filter customer contact info - only show for active assigned orders
    for order in orders:
        # Staff can see customer contact for their active assignments
        order["customer_visible"] = True
    
    return orders

@api_router.patch("/v2/staff/orders/{order_id}/progress")
async def staff_update_order_progress(
    order_id: str,
    new_status: str,
    current_user: dict = Depends(get_staff_user)
):
    """Staff updates order progress (confirmed -> in_progress -> completed)."""
    staff_id = current_user["user_id"]
    
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Verify staff is assigned to this order
    assignment = order.get("staff_assignment", {})
    if assignment.get("service_staff_id") != staff_id and assignment.get("delivery_staff_id") != staff_id:
        raise HTTPException(status_code=403, detail="You are not assigned to this order")
    
    # Validate status transition
    current_status = order.get("status")
    valid_transitions = {
        ORDER_STATUS_CONFIRMED: [ORDER_STATUS_IN_PROGRESS],
        ORDER_STATUS_IN_PROGRESS: [ORDER_STATUS_COMPLETED]
    }
    
    if new_status not in valid_transitions.get(current_status, []):
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot transition from {current_status} to {new_status}"
        )
    
    now = datetime.now(timezone.utc).isoformat()
    result = await db.orders.find_one_and_update(
        {"id": order_id},
        {"$set": {"status": new_status, "updated_at": now}},
        return_document=True
    )
    result.pop("_id", None)
    
    # Broadcast update
    if result.get("service"):
        await broadcast_booking_update("updated", result)
    
    return result

# ============== UPI PAYMENT SETTINGS ==============
class UpiSettings(BaseModel):
    upi_enabled: bool = False
    upi_id: Optional[str] = None
    upi_number: Optional[str] = None
    upi_qr_url: Optional[str] = None

@api_router.get("/admin/upi-settings")
async def get_upi_settings(current_user: dict = Depends(get_admin_user)):
    """Get UPI settings"""
    settings = await db.settings.find_one({"type": "upi"}, {"_id": 0})
    return settings or {"upi_enabled": False, "upi_id": "", "upi_number": "", "upi_qr_url": ""}

@api_router.put("/admin/upi-settings")
async def update_upi_settings(settings: UpiSettings, current_user: dict = Depends(get_admin_user)):
    """Update UPI settings"""
    settings_doc = {
        "type": "upi",
        **settings.dict(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.settings.update_one(
        {"type": "upi"},
        {"$set": settings_doc},
        upsert=True
    )
    return settings_doc

# ============== AMC (ANNUAL MAINTENANCE CONTRACT) SYSTEM ==============
class AmcPlanCreate(BaseModel):
    customer_phone: str
    plan_name: str  # monthly/quarterly/half-yearly/yearly/custom
    total_visits: int
    service_type: str = "maintenance"
    tank_size: str = "medium"
    start_date: str  # YYYY-MM-DD
    visit_interval_days: int = 30  # Days between visits
    notes: Optional[str] = ""

class AmcPlanUpdate(BaseModel):
    plan_name: Optional[str] = None
    total_visits: Optional[int] = None
    completed_visits: Optional[int] = None
    service_type: Optional[str] = None
    tank_size: Optional[str] = None
    visit_interval_days: Optional[int] = None
    notes: Optional[str] = None
    status: Optional[str] = None

class AmcVisitReschedule(BaseModel):
    new_date: str
    new_time: str

class GalleryItemCreate(BaseModel):
    notes: Optional[str] = ""

class GalleryItemUpdate(BaseModel):
    notes: Optional[str] = None

@api_router.post("/admin/amc")
async def create_amc_plan(amc: AmcPlanCreate, current_user: dict = Depends(get_admin_user)):
    """Create AMC plan - works even if customer hasn't registered yet"""
    customer = await db.users.find_one({"phone": amc.customer_phone}, {"_id": 0})
    
    price_range = await get_dynamic_price_range(amc.service_type, amc.tank_size)
    
    customer_id = customer["id"] if customer else None
    customer_name = customer["name"] if customer else f"Phone: {amc.customer_phone}"
    service_address = format_service_address(customer) if customer else ""
    
    now = datetime.now(timezone.utc).isoformat()
    amc_id = str(uuid.uuid4())
    
    amc_doc = {
        "id": amc_id,
        "customer_id": customer_id,
        "customer_name": customer_name,
        "customer_phone": amc.customer_phone,
        "plan_name": amc.plan_name,
        "total_visits": amc.total_visits,
        "completed_visits": 0,
        "service_type": amc.service_type,
        "tank_size": amc.tank_size,
        "start_date": amc.start_date,
        "visit_interval_days": amc.visit_interval_days,
        "status": "active",
        "notes": amc.notes or "",
        "created_at": now,
        "updated_at": now
    }
    await db.amc_plans.insert_one(amc_doc)
    
    # Auto-generate visits only if customer exists
    from datetime import datetime as dt
    start = dt.strptime(amc.start_date, "%Y-%m-%d")
    default_time = "10:00 AM"
    
    visits_created = []
    for i in range(amc.total_visits):
        visit_date = start + timedelta(days=i * amc.visit_interval_days)
        visit_date_str = visit_date.strftime("%Y-%m-%d")
        
        booking_doc = {
            "id": str(uuid.uuid4()),
            "user_id": customer_id or amc.customer_phone,
            "user_name": customer_name,
            "user_phone": amc.customer_phone,
            "service_address": service_address,
            "service_type": amc.service_type,
            "tank_size": amc.tank_size,
            "date": visit_date_str,
            "time_slot": default_time,
            "notes": f"AMC Visit {i+1}/{amc.total_visits} - {amc.plan_name}",
            "status": "confirmed",
            "price_range": price_range,
            "extra_charges": [],
            "estimated_total": price_range,
            "final_price": None,
            "is_amc": True,
            "amc_id": amc_id,
            "amc_visit_number": i + 1,
            "linked": customer is not None,
            "created_at": now,
            "updated_at": now
        }
        await db.bookings.insert_one(booking_doc)
        
        if customer:
            await lock_slot(visit_date_str, default_time, booking_doc["id"])
        
        visits_created.append({
            "visit_number": i + 1,
            "date": visit_date_str,
            "booking_id": booking_doc["id"]
        })
    
    amc_doc.pop("_id", None)
    return {"amc": amc_doc, "visits": visits_created}

@api_router.get("/admin/amc")
async def get_all_amc_plans(current_user: dict = Depends(get_admin_user)):
    """Get all AMC plans"""
    plans = await db.amc_plans.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return plans

@api_router.get("/my-amc")
async def get_my_amc(current_user: dict = Depends(get_current_user)):
    """Get customer's AMC plans with visits"""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get AMC plans
    plans = await db.amc_plans.find(
        {"customer_phone": user["phone"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    
    # For each plan, get remaining visits
    for plan in plans:
        visits = await db.bookings.find(
            {"amc_id": plan["id"], "status": {"$ne": "cancelled"}},
            {"_id": 0}
        ).sort("date", 1).to_list(100)
        
        plan["visits"] = visits
        plan["next_visit"] = next((v for v in visits if v["status"] in ["confirmed", "rescheduled"]), None)
        plan["completed_visits"] = len([v for v in visits if v["status"] == "completed"])
    
    return plans

@api_router.patch("/amc-visits/{booking_id}/reschedule")
async def reschedule_amc_visit(
    booking_id: str,
    reschedule: AmcVisitReschedule,
    current_user: dict = Depends(get_current_user)
):
    """Reschedule an AMC visit"""
    # Find booking
    booking = await db.bookings.find_one({"id": booking_id, "is_amc": True}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="AMC visit not found")
    if booking["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    if booking["status"] not in ["confirmed", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot reschedule this visit")
    
    # Store old slot
    old_date = booking["date"]
    old_time = booking["time_slot"]
    
    # Lock new slot
    if not await lock_slot(reschedule.new_date, reschedule.new_time, booking_id):
        if not await check_slot_available(reschedule.new_date, reschedule.new_time, booking_id):
            raise HTTPException(status_code=409, detail="Slot not available")
    
    # Release old slot
    await release_slot(old_date, old_time)
    
    # Update booking
    result = await db.bookings.find_one_and_update(
        {"id": booking_id},
        {"$set": {
            "date": reschedule.new_date,
            "time_slot": reschedule.new_time,
            "status": "rescheduled",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    result.pop("_id", None)
    
    await broadcast_booking_update("rescheduled", result)
    return result

# ============== AMC EDIT & COMPLETE ==============
@api_router.put("/admin/amc/{amc_id}")
async def update_amc_plan(amc_id: str, update: AmcPlanUpdate, current_user: dict = Depends(get_admin_user)):
    """Edit an AMC plan - supports changing total/completed visits with booking auto-adjustment"""
    plan = await db.amc_plans.find_one({"id": amc_id}, {"_id": 0})
    if not plan:
        raise HTTPException(status_code=404, detail="AMC plan not found")
    
    update_data = {k: v for k, v in update.dict().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    now = datetime.now(timezone.utc).isoformat()
    update_data["updated_at"] = now
    
    new_total = update_data.get("total_visits", plan["total_visits"])
    new_completed = update_data.get("completed_visits", plan.get("completed_visits", 0))
    
    # If completed_visits changed, mark that many visits as completed from oldest first
    if "completed_visits" in update_data:
        all_visits = await db.bookings.find(
            {"amc_id": amc_id, "status": {"$ne": "cancelled"}},
            {"_id": 0}
        ).sort("date", 1).to_list(200)
        
        for i, visit in enumerate(all_visits):
            if i < new_completed and visit["status"] != "completed":
                await db.bookings.update_one(
                    {"id": visit["id"]},
                    {"$set": {"status": "completed", "updated_at": now}}
                )
                await release_slot(visit["date"], visit["time_slot"])
            elif i >= new_completed and visit["status"] == "completed":
                await db.bookings.update_one(
                    {"id": visit["id"]},
                    {"$set": {"status": "confirmed", "updated_at": now}}
                )
    
    # If total_visits increased, generate additional visit bookings
    if "total_visits" in update_data and new_total > plan["total_visits"]:
        existing_count = await db.bookings.count_documents({"amc_id": amc_id, "status": {"$ne": "cancelled"}})
        extra_needed = new_total - existing_count
        
        if extra_needed > 0:
            last_visit = await db.bookings.find_one(
                {"amc_id": amc_id, "status": {"$ne": "cancelled"}},
                {"_id": 0},
                sort=[("date", -1)]
            )
            interval = plan.get("visit_interval_days", 30)
            price_range = await get_dynamic_price_range(plan["service_type"], plan["tank_size"])
            
            from datetime import datetime as dt
            last_date = dt.strptime(last_visit["date"], "%Y-%m-%d") if last_visit else dt.now()
            
            for i in range(extra_needed):
                visit_date = last_date + timedelta(days=(i + 1) * interval)
                visit_date_str = visit_date.strftime("%Y-%m-%d")
                visit_num = existing_count + i + 1
                
                booking_doc = {
                    "id": str(uuid.uuid4()),
                    "user_id": plan.get("customer_id") or plan["customer_phone"],
                    "user_name": plan["customer_name"],
                    "user_phone": plan["customer_phone"],
                    "service_address": "",
                    "service_type": plan["service_type"],
                    "tank_size": plan["tank_size"],
                    "date": visit_date_str,
                    "time_slot": "10:00 AM",
                    "notes": f"AMC Visit {visit_num}/{new_total} - {plan['plan_name']}",
                    "status": "confirmed",
                    "price_range": price_range,
                    "extra_charges": [],
                    "estimated_total": price_range,
                    "final_price": None,
                    "is_amc": True,
                    "amc_id": amc_id,
                    "amc_visit_number": visit_num,
                    "linked": plan.get("customer_id") is not None,
                    "created_at": now,
                    "updated_at": now
                }
                await db.bookings.insert_one(booking_doc)
    
    # If total_visits decreased, cancel excess future visits
    elif "total_visits" in update_data and new_total < plan["total_visits"]:
        future_visits = await db.bookings.find(
            {"amc_id": amc_id, "status": {"$in": ["confirmed", "rescheduled"]}},
            {"_id": 0}
        ).sort("date", -1).to_list(200)
        
        active_count = await db.bookings.count_documents({"amc_id": amc_id, "status": {"$ne": "cancelled"}})
        to_cancel = active_count - new_total
        
        for visit in future_visits[:max(0, to_cancel)]:
            await db.bookings.update_one(
                {"id": visit["id"]},
                {"$set": {"status": "cancelled", "updated_at": now}}
            )
            await release_slot(visit["date"], visit["time_slot"])
    
    # Auto-calculate status
    if new_completed >= new_total:
        update_data["status"] = "completed"
    elif plan["status"] == "completed" and new_completed < new_total:
        update_data["status"] = "active"
    
    await db.amc_plans.update_one({"id": amc_id}, {"$set": update_data})
    result = await db.amc_plans.find_one({"id": amc_id}, {"_id": 0})
    return result

@api_router.post("/admin/amc/{amc_id}/complete-visit")
async def complete_amc_visit(amc_id: str, current_user: dict = Depends(get_admin_user)):
    """Mark next pending AMC visit as completed"""
    plan = await db.amc_plans.find_one({"id": amc_id}, {"_id": 0})
    if not plan:
        raise HTTPException(status_code=404, detail="AMC plan not found")
    
    # Find next uncompleted visit
    next_visit = await db.bookings.find_one(
        {"amc_id": amc_id, "status": {"$in": ["confirmed", "rescheduled"]}},
        {"_id": 0},
        sort=[("date", 1)]
    )
    
    if not next_visit:
        raise HTTPException(status_code=400, detail="No pending visits to complete")
    
    now = datetime.now(timezone.utc).isoformat()
    await db.bookings.update_one(
        {"id": next_visit["id"]},
        {"$set": {"status": "completed", "updated_at": now}}
    )
    
    # Release slot
    await release_slot(next_visit["date"], next_visit["time_slot"])
    
    # Update plan completed count
    completed = await db.bookings.count_documents({"amc_id": amc_id, "status": "completed"})
    status = "completed" if completed >= plan["total_visits"] else "active"
    await db.amc_plans.update_one(
        {"id": amc_id},
        {"$set": {"completed_visits": completed, "status": status, "updated_at": now}}
    )
    
    await broadcast_booking_update("completed", next_visit)
    return {"completed_visit": next_visit["id"], "total_completed": completed, "plan_status": status}

# ============== GALLERY / PHOTOS ==============
@api_router.get("/gallery")
async def get_gallery():
    """Get all gallery photos (public)"""
    items = await db.gallery.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return items

@api_router.post("/admin/gallery")
async def create_gallery_item(
    file: UploadFile = File(...),
    notes: str = Form(""),
    current_user: dict = Depends(get_admin_user)
):
    """Upload gallery photo with notes"""
    upload_dir = "/app/backend/uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"gallery_{uuid.uuid4().hex[:12]}.{ext}"
    filepath = os.path.join(upload_dir, filename)
    
    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)
    
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "id": str(uuid.uuid4()),
        "image_url": f"/api/uploads/{filename}",
        "notes": notes,
        "created_at": now,
        "updated_at": now
    }
    await db.gallery.insert_one(item)
    item.pop("_id", None)
    return item

@api_router.put("/admin/gallery/{item_id}")
async def update_gallery_item(item_id: str, update: GalleryItemUpdate, current_user: dict = Depends(get_admin_user)):
    """Update gallery item notes"""
    update_data = {k: v for k, v in update.dict().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    result = await db.gallery.find_one_and_update(
        {"id": item_id}, {"$set": update_data}, return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Gallery item not found")
    result.pop("_id", None)
    return result

@api_router.delete("/admin/gallery/{item_id}")
async def delete_gallery_item(item_id: str, current_user: dict = Depends(get_admin_user)):
    """Delete gallery item"""
    item = await db.gallery.find_one({"id": item_id})
    if not item:
        raise HTTPException(status_code=404, detail="Gallery item not found")
    
    # Delete file
    if item.get("image_url"):
        filename = item["image_url"].split("/")[-1]
        filepath = os.path.join("/app/backend/uploads", filename)
        if os.path.exists(filepath):
            os.remove(filepath)
    
    await db.gallery.delete_one({"id": item_id})
    return {"status": "deleted"}

# ============== COMBINED ORDER SYSTEM ==============
class CombinedOrderCreate(BaseModel):
    booking_id: Optional[str] = None  # Existing booking to attach products
    product_items: Optional[List[CartItem]] = []
    payment_method: str = "upi"  # upi/cod
    notes: Optional[str] = ""

@api_router.post("/combined-order")
async def create_combined_order(order: CombinedOrderCreate, current_user: dict = Depends(get_current_user)):
    """Create combined order (booking + products)"""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    total = 0
    items_details = []
    
    # Process products if any
    if order.product_items:
        for item in order.product_items:
            product = await db.products.find_one({"id": item.product_id, "is_active": True}, {"_id": 0})
            if not product:
                raise HTTPException(status_code=404, detail=f"Product not found: {item.product_id}")
            if product.get("stock", 0) < item.quantity:
                raise HTTPException(status_code=400, detail=f"Insufficient stock for {product['name']}")
            
            item_total = product["price"] * item.quantity
            total += item_total
            items_details.append({
                "product_id": item.product_id,
                "name": product["name"],
                "price": product["price"],
                "quantity": item.quantity,
                "subtotal": item_total
            })
    
    # Check minimum order if no booking attached
    if not order.booking_id and items_details:
        config = await get_app_config()
        min_order = config.get("min_product_order_value", 500)
        if total < min_order:
            raise HTTPException(status_code=400, detail=f"Minimum order: ₹{min_order}. Your cart: ₹{total}")
    
    now = datetime.now(timezone.utc).isoformat()
    order_doc = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["user_id"],
        "user_name": user["name"],
        "user_phone": user["phone"],
        "booking_id": order.booking_id,
        "items": items_details,
        "total": total,
        "delivery_address": format_service_address(user),
        "payment_method": order.payment_method,
        "payment_status": "pending",  # pending/paid/failed
        "status": "pending",
        "notes": order.notes or "",
        "created_at": now,
        "updated_at": now
    }
    
    await db.product_orders.insert_one(order_doc)
    
    # Update stock
    for item in order.product_items or []:
        await db.products.update_one(
            {"id": item.product_id},
            {"$inc": {"stock": -item.quantity}}
        )
    
    order_doc.pop("_id", None)
    return order_doc

@api_router.patch("/orders/{order_id}/mark-paid")
async def customer_mark_paid(order_id: str, current_user: dict = Depends(get_current_user)):
    """Customer marks order as paid (pending verification)"""
    result = await db.product_orders.find_one_and_update(
        {"id": order_id, "user_id": current_user["user_id"]},
        {"$set": {"payment_status": "pending_verification", "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    result.pop("_id", None)
    return result

@api_router.patch("/admin/orders/{order_id}/verify-payment")
async def admin_verify_payment(order_id: str, verified: bool, current_user: dict = Depends(get_admin_user)):
    """Admin verifies payment"""
    status = "paid" if verified else "payment_failed"
    order_status = "confirmed" if verified else "pending"
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id},
        {"$set": {
            "payment_status": status,
            "status": order_status,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    result.pop("_id", None)
    return result

@api_router.patch("/admin/orders/{order_id}/status")
async def update_order_status_new(order_id: str, status: str, current_user: dict = Depends(get_admin_user)):
    """Update product order status"""
    valid_statuses = ["pending", "confirmed", "processing", "shipped", "delivered", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id},
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if status == "cancelled":
        for item in result.get("items", []):
            await db.products.update_one(
                {"id": item["product_id"]},
                {"$inc": {"stock": item["quantity"]}}
            )
    
    result.pop("_id", None)
    return result

# ============== CUSTOMER DASHBOARD ==============
@api_router.get("/my-dashboard")
async def get_customer_dashboard(current_user: dict = Depends(get_current_user)):
    """Get all customer data in one call"""
    user_id = current_user["user_id"]
    
    # Get bookings
    bookings = await db.bookings.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("date", -1).to_list(100)
    
    # Get product orders
    orders = await db.product_orders.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    # Get user info
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    
    # Get AMC plans
    amc_plans = []
    if user:
        amc_plans = await db.amc_plans.find(
            {"customer_phone": user["phone"]},
            {"_id": 0}
        ).to_list(50)
    
    return {
        "user": user,
        "bookings": bookings,
        "orders": orders,
        "amc_plans": amc_plans
    }

# Include router and middleware
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_tasks():
    """Run startup migrations and initializations."""
    # Migrate users without roles
    users_without_roles = await db.users.find(
        {"roles": {"$exists": False}}, {"_id": 0, "id": 1, "phone": 1, "is_admin": 1}
    ).to_list(10000)
    
    for user in users_without_roles:
        roles = get_default_roles(user.get("phone", ""))
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {"roles": roles}}
        )
    
    if users_without_roles:
        logger.info(f"Migrated roles for {len(users_without_roles)} users")
    
    # Initialize default services
    await init_default_services()
    
    # Create indexes for performance
    await create_indexes()
    
    logger.info("Startup tasks completed")

async def create_indexes():
    """Create MongoDB indexes for performance."""
    try:
        # Users collection
        await db.users.create_index("phone", unique=True)
        await db.users.create_index("roles")
        await db.users.create_index("id", unique=True)
        await db.users.create_index("associated_shop_id")
        
        # Bookings collection (legacy)
        await db.bookings.create_index("user_id")
        await db.bookings.create_index("status")
        await db.bookings.create_index("date")
        await db.bookings.create_index([("date", 1), ("time_slot", 1)])
        
        # Product orders collection (legacy)
        await db.product_orders.create_index("user_id")
        await db.product_orders.create_index("status")
        
        # Unified orders collection (V2)
        await db.orders.create_index("user_id")
        await db.orders.create_index("status")
        await db.orders.create_index("order_type")
        await db.orders.create_index("created_at")
        await db.orders.create_index("staff_assignment.service_staff_id")
        await db.orders.create_index("staff_assignment.delivery_staff_id")
        await db.orders.create_index([("status", 1), ("created_at", -1)])
        # Index for slot availability check
        await db.orders.create_index([("service.date", 1), ("service.time_slot", 1), ("order_type", 1), ("status", 1)])
        
        # Products collection
        await db.products.create_index("id", unique=True)
        await db.products.create_index("is_active")
        await db.products.create_index("category")
        
        # AMC plans
        await db.amc_plans.create_index("customer_phone")
        await db.amc_plans.create_index("customer_id")
        await db.amc_plans.create_index("status")
        
        # Shops collection
        await db.shops.create_index("id", unique=True)
        await db.shops.create_index("owner_id")
        await db.shops.create_index("status")
        await db.shops.create_index([("name", "text")])
        
        # Role requests collection
        await db.role_requests.create_index("user_id")
        await db.role_requests.create_index("status")
        await db.role_requests.create_index("requested_role")
        await db.role_requests.create_index("target_shop_id")
        await db.role_requests.create_index([("user_id", 1), ("requested_role", 1), ("status", 1)])
        
        # Notifications collection
        await db.notifications.create_index("user_id")
        await db.notifications.create_index("read")
        await db.notifications.create_index([("user_id", 1), ("read", 1)])
        await db.notifications.create_index([("user_id", 1), ("created_at", -1)])
        
        logger.info("Database indexes created successfully")
    except Exception as e:
        logger.warning(f"Index creation warning (may already exist): {e}")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
