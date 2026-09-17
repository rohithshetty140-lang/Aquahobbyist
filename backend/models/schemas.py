"""All Pydantic models / schemas for the application."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict


# ============== AUTH ==============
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
    created_at: str
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    landmark: Optional[str] = None
    pincode: Optional[str] = None

class LoginResponse(BaseModel):
    token: str
    user: UserResponse

class RoleUpdate(BaseModel):
    roles: List[str]


# ============== BOOKINGS ==============
class BookingCreate(BaseModel):
    tank_id: str
    service_type: str
    tank_size: str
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
    status: str
    price_range: str
    created_at: str
    updated_at: str

class BookingStatusUpdate(BaseModel):
    status: str
    reschedule_date: Optional[str] = None
    reschedule_time: Optional[str] = None

class BookingCreateWithExtras(BaseModel):
    tank_id: str
    service_type: str
    tank_size: str
    date: str
    time_slot: str
    notes: Optional[str] = ""
    extra_charges: Optional[List[str]] = []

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

class UserRescheduleRequest(BaseModel):
    new_date: str
    new_time: str


# ============== REVIEWS ==============
class ReviewCreate(BaseModel):
    rating: int
    feedback: str

class ReviewResponse(BaseModel):
    id: str
    user_id: str
    user_name: str
    booking_id: Optional[str] = None
    rating: int
    feedback: str
    status: str
    created_at: str

class BookingReviewCreate(BaseModel):
    booking_id: str
    rating: int
    feedback: str


# ============== CHAT ==============
class ChatMessage(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str


# ============== SERVICES & PRICING ==============
class TankPricing(BaseModel):
    small_min: int
    small_max: int
    medium_min: int
    medium_max: int
    large_min: int
    large_max: int

class ServiceCreate(BaseModel):
    name: str
    service_key: str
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


# ============== PRODUCTS ==============
class ProductCreate(BaseModel):
    name: str
    price: float
    description: Optional[str] = ""
    image_url: Optional[str] = ""
    stock: int = 0
    category: Optional[str] = "general"

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    stock: Optional[int] = None
    category: Optional[str] = None


# ============== ORDERS ==============
class CartItem(BaseModel):
    product_id: str
    name: str
    price: float
    quantity: int

class ProductOrderCreate(BaseModel):
    items: List[CartItem]
    delivery_address: Optional[str] = ""
    notes: Optional[str] = ""
    payment_method: Optional[str] = "cod"

class CombinedOrderCreate(BaseModel):
    booking: Optional[BookingCreateWithExtras] = None
    products: Optional[List[CartItem]] = None
    delivery_address: Optional[str] = ""
    payment_method: Optional[str] = "cod"
    notes: Optional[str] = ""


# ============== SLOT MANAGEMENT ==============
class DaySlotsUpdate(BaseModel):
    day_slots: dict


# ============== SETTINGS ==============
class SocialLinksUpdate(BaseModel):
    whatsapp: Optional[str] = ""
    instagram: Optional[str] = ""
    facebook: Optional[str] = ""
    youtube: Optional[str] = ""

class AppConfigUpdate(BaseModel):
    admin_phone: Optional[str] = None
    ai_enabled: Optional[bool] = None
    ai_daily_limit: Optional[int] = None
    reschedule_restriction_enabled: Optional[bool] = None
    reschedule_restriction_hours: Optional[int] = None
    min_product_order_value: Optional[int] = None

class UpiSettings(BaseModel):
    upi_enabled: Optional[bool] = False
    upi_id: Optional[str] = ""
    upi_number: Optional[str] = ""
    upi_qr_url: Optional[str] = ""


# ============== AMC ==============
class AmcPlanCreate(BaseModel):
    customer_phone: str
    plan_name: str
    total_visits: int
    service_type: str = "maintenance"
    tank_size: str = "medium"
    start_date: str
    visit_interval_days: int = 30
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


# ============== GALLERY ==============
class GalleryItemCreate(BaseModel):
    notes: Optional[str] = ""

class GalleryItemUpdate(BaseModel):
    notes: Optional[str] = None
