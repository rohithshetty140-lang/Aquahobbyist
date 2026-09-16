"""PostgreSQL database connection and SQLAlchemy models for Aquaworld Nature Gallery V2.0

This module implements the complete relational database schema based on the master architecture document.
Designed for scalability to 5,000+ shops and millions of transactions.
"""

import os
import uuid
from datetime import datetime, timezone
from typing import Optional, List
from contextlib import asynccontextmanager

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON, ForeignKey,
    Index, CheckConstraint, UniqueConstraint, Enum as SQLEnum,
    create_engine, event
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
import enum

# Database URL from environment or default for development
DATABASE_URL = os.environ.get(
    'DATABASE_URL',
    'postgresql+asyncpg://aquaworld_user:aquaworld_pass_2026@localhost:5432/aquaworld'
)

# Sync URL for migrations
SYNC_DATABASE_URL = DATABASE_URL.replace('+asyncpg', '')

# Create async engine
engine = create_async_engine(
    DATABASE_URL,
    echo=False,  # Set to True for SQL debugging
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# Base class for all models
Base = declarative_base()


# ============== ENUMS ==============

class UserRole(str, enum.Enum):
    CUSTOMER = "customer"
    EMPLOYEE = "employee"
    SHOP_ADMIN = "shop_admin"
    SUPER_ADMIN = "super_admin"


class ShopStatus(str, enum.Enum):
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    CORRECTION_REQUIRED = "correction_required"
    APPROVED = "approved"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REJECTED = "rejected"


class BookingStatus(str, enum.Enum):
    REQUESTED = "requested"
    CONFIRMED = "confirmed"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"


class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PACKED = "packed"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    PENDING_VERIFICATION = "pending_verification"
    PAID = "paid"
    PAYMENT_REJECTED = "payment_rejected"
    REFUNDED = "refunded"


class AMCStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TaskStatus(str, enum.Enum):
    CREATED = "created"
    PENDING_ASSIGNMENT = "pending_assignment"
    ASSIGNED = "assigned"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    WAITING_CUSTOMER = "waiting_customer"
    COMPLETED = "completed"
    NOT_COMPLETED = "not_completed"
    REVIEW_PENDING = "review_pending"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class TaskPriority(str, enum.Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class SubscriptionStatus(str, enum.Enum):
    TRIAL = "trial"
    ACTIVE = "active"
    EXPIRED = "expired"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


class RoleRequestStatus(str, enum.Enum):
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"


# ============== HELPER FUNCTIONS ==============

def generate_uuid():
    return str(uuid.uuid4())


def utc_now():
    return datetime.now(timezone.utc)


# ============== MODELS ==============

class User(Base):
    """Global user identity - can have multiple roles across multiple shops."""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    city = Column(String(100), default="Thane")
    
    # PIN-based auth
    pin_hash = Column(String(255), nullable=True)  # bcrypt hashed
    pin_attempts = Column(Integer, default=0)
    pin_locked_until = Column(DateTime(timezone=True), nullable=True)
    
    # Address fields (customer address)
    address_line1 = Column(String(500), nullable=True)
    address_line2 = Column(String(500), nullable=True)
    landmark = Column(String(255), nullable=True)
    pincode = Column(String(10), nullable=True)
    
    # Legacy fields for backward compatibility
    is_admin = Column(Boolean, default=False)
    roles = Column(ARRAY(String), default=["customer"])
    
    # Profile
    profile_photo_url = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    tanks = relationship("UserTank", back_populates="user", lazy="dynamic")
    bookings = relationship("Booking", back_populates="user", lazy="dynamic")
    orders = relationship("ProductOrder", back_populates="user", lazy="dynamic")
    notifications = relationship("Notification", back_populates="user", lazy="dynamic")
    role_requests = relationship("RoleRequest", back_populates="user", lazy="dynamic")
    
    __table_args__ = (
        Index('ix_users_phone_roles', 'phone', 'roles'),
        Index('ix_users_created_at', 'created_at'),
    )


class Shop(Base):
    """Shop entity - multi-tenant anchor."""
    __tablename__ = "shops"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    code = Column(String(20), unique=True, nullable=True, index=True)  # Shop code for customer connection
    
    # Contact & Location
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    pincode = Column(String(10), nullable=True, index=True)
    business_phone = Column(String(20), nullable=True)
    
    # Business details
    gst_number = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    logo_url = Column(String(500), nullable=True)
    
    # Timezone (set by Super Admin, frozen)
    timezone = Column(String(50), default="Asia/Kolkata")
    
    # Owner reference
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    owner_name = Column(String(255), nullable=True)
    owner_phone = Column(String(20), nullable=True)
    
    # Status
    status = Column(String(20), default=ShopStatus.PENDING.value)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    activated_at = Column(DateTime(timezone=True), nullable=True)
    suspended_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    products = relationship("Product", back_populates="shop", lazy="dynamic")
    services = relationship("Service", back_populates="shop", lazy="dynamic")
    bookings = relationship("Booking", back_populates="shop", lazy="dynamic")
    orders = relationship("ProductOrder", back_populates="shop", lazy="dynamic")
    gallery_items = relationship("GalleryItem", back_populates="shop", lazy="dynamic")
    
    __table_args__ = (
        Index('ix_shops_status', 'status'),
        Index('ix_shops_owner_id', 'owner_id'),
    )


class UserTank(Base):
    """Customer's tank - one customer can have multiple tanks."""
    __tablename__ = "user_tanks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    name = Column(String(255), nullable=False, default="My Tank")
    size = Column(String(50), nullable=True)  # e.g., "100 liters", "small", "medium", "large"
    tank_type = Column(String(100), nullable=True)  # e.g., "freshwater", "marine"
    
    # Tank details
    fish = Column(Text, nullable=True)
    plants = Column(Text, nullable=True)
    filter_type = Column(String(100), nullable=True)
    lights = Column(String(100), nullable=True)
    
    # Notes (as per master doc: separate customer and shop notes)
    customer_note = Column(Text, nullable=True)  # Editable by customer only
    shop_note = Column(Text, nullable=True)  # Editable by shop owner only
    notes = Column(Text, nullable=True)  # Legacy field
    
    image_url = Column(String(500), nullable=True)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    # Relationships
    user = relationship("User", back_populates="tanks")
    
    __table_args__ = (
        Index('ix_user_tanks_user_id_active', 'user_id', 'is_active'),
    )


class Product(Base):
    """Shop products for sale."""
    __tablename__ = "products"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)  # nullable for legacy data
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    category = Column(String(100), default="General", index=True)
    
    image_url = Column(String(500), nullable=True)
    stock = Column(Integer, default=0)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    # Relationships
    shop = relationship("Shop", back_populates="products")
    
    __table_args__ = (
        Index('ix_products_shop_category', 'shop_id', 'category'),
        Index('ix_products_shop_active', 'shop_id', 'is_active'),
        CheckConstraint('stock >= 0', name='check_stock_non_negative'),
    )


class Service(Base):
    """Shop services (setup, maintenance, etc.)."""
    __tablename__ = "services"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    
    name = Column(String(255), nullable=False)
    service_key = Column(String(50), nullable=False)  # setup, maintenance, etc.
    description = Column(Text, nullable=True)
    
    # Pricing by tank size (stored as JSON for flexibility)
    pricing = Column(JSONB, nullable=True)
    # Structure: {"small_min": 2000, "small_max": 3500, "medium_min": 4000, ...}
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    # Relationships
    shop = relationship("Shop", back_populates="services")
    
    __table_args__ = (
        Index('ix_services_shop_active', 'shop_id', 'is_active'),
        UniqueConstraint('shop_id', 'service_key', name='uq_service_shop_key'),
    )


class ExtraCharge(Base):
    """Additional charges for services."""
    __tablename__ = "extra_charges"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Integer, nullable=False)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Booking(Base):
    """Service bookings - always linked to ONE tank."""
    __tablename__ = "bookings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    tank_id = Column(String(36), ForeignKey("user_tanks.id"), nullable=True)  # One booking = One tank
    
    # User snapshot (for historical reference)
    user_name = Column(String(255), nullable=True)
    user_phone = Column(String(20), nullable=True, index=True)
    service_address = Column(Text, nullable=True)
    
    # Service details
    service_type = Column(String(50), nullable=False)
    tank_size = Column(String(50), nullable=False)
    
    # Scheduling
    date = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    time_slot = Column(String(20), nullable=False)
    
    # Extra charges (array of charge IDs/names)
    extra_charges = Column(JSONB, default=[])
    
    # Pricing
    price_range = Column(String(50), nullable=True)
    final_price = Column(Integer, nullable=True)
    
    # Status
    status = Column(String(20), default=BookingStatus.REQUESTED.value, index=True)
    
    # Staff assignment
    assigned_staff_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    assigned_staff_name = Column(String(255), nullable=True)
    
    # AMC reference (if part of AMC)
    amc_id = Column(String(36), ForeignKey("amc_plans.id"), nullable=True, index=True)
    amc_visit_number = Column(Integer, nullable=True)
    is_amc = Column(Boolean, default=False)
    linked = Column(Boolean, default=True)  # Legacy field for AMC linking
    
    # Combined order reference
    combined_order_id = Column(String(36), nullable=True)
    
    # Notes
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    # Relationships
    user = relationship("User", back_populates="bookings", foreign_keys=[user_id])
    shop = relationship("Shop", back_populates="bookings")
    status_history = relationship("BookingStatusHistory", back_populates="booking", lazy="dynamic")
    
    __table_args__ = (
        Index('ix_bookings_date_slot', 'date', 'time_slot'),
        Index('ix_bookings_shop_status', 'shop_id', 'status'),
        Index('ix_bookings_user_status', 'user_id', 'status'),
    )


class BookingStatusHistory(Base):
    """Immutable status change history for bookings."""
    __tablename__ = "booking_status_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    booking_id = Column(String(36), ForeignKey("bookings.id"), nullable=False, index=True)
    
    status_from = Column(String(20), nullable=True)
    status_to = Column(String(20), nullable=False)
    changed_by_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    changed_by_name = Column(String(255), nullable=True)
    changed_by_role = Column(String(20), nullable=True)
    reason = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    # Relationships
    booking = relationship("Booking", back_populates="status_history")


class ProductOrder(Base):
    """Product orders with status flow: Pending -> Confirmed -> Packed -> Out for Delivery -> Delivered."""
    __tablename__ = "product_orders"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    # User snapshot
    user_name = Column(String(255), nullable=True)
    user_phone = Column(String(20), nullable=True, index=True)
    
    # Order items (stored as JSON with price snapshots)
    items = Column(JSONB, nullable=False)
    # Structure: [{"product_id": "...", "name": "...", "price": 150, "quantity": 2, "subtotal": 300}, ...]
    
    total = Column(Float, nullable=False)
    delivery_address = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Payment
    payment_method = Column(String(20), default="cod")  # cod, upi, online
    payment_status = Column(String(20), default=PaymentStatus.PENDING.value)
    payment_reference = Column(String(100), nullable=True)
    
    # Order status (MVP flow)
    status = Column(String(20), default=OrderStatus.PENDING.value, index=True)
    
    # Delivery
    delivery_staff_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    delivery_staff_name = Column(String(255), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    delivery_notes = Column(Text, nullable=True)
    
    # Combined order reference
    combined_order_id = Column(String(36), nullable=True)
    with_booking = Column(Boolean, default=False)
    booking_id = Column(String(36), nullable=True)
    
    # Cancellation
    cancellation_reason = Column(Text, nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    # Relationships
    user = relationship("User", back_populates="orders", foreign_keys=[user_id])
    shop = relationship("Shop", back_populates="orders")
    status_history = relationship("OrderStatusHistory", back_populates="order", lazy="dynamic")
    
    __table_args__ = (
        Index('ix_product_orders_shop_status', 'shop_id', 'status'),
        Index('ix_product_orders_user_status', 'user_id', 'status'),
        Index('ix_product_orders_created_at', 'created_at'),
    )


class OrderStatusHistory(Base):
    """Immutable status change history for orders."""
    __tablename__ = "order_status_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    order_id = Column(String(36), ForeignKey("product_orders.id"), nullable=False, index=True)
    
    status_from = Column(String(20), nullable=True)
    status_to = Column(String(20), nullable=False)
    changed_by_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    changed_by_name = Column(String(255), nullable=True)
    changed_by_role = Column(String(20), nullable=True)
    reason = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    # Relationships
    order = relationship("ProductOrder", back_populates="status_history")


class AMCPlan(Base):
    """AMC (Annual Maintenance Contract) plans."""
    __tablename__ = "amc_plans"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    
    # Customer reference
    customer_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    customer_name = Column(String(255), nullable=True)
    customer_phone = Column(String(20), nullable=True, index=True)
    
    # Tank reference (one AMC = one tank)
    tank_id = Column(String(36), ForeignKey("user_tanks.id"), nullable=True)
    
    # Plan details
    plan_name = Column(String(255), nullable=False)
    total_visits = Column(Integer, nullable=False)
    completed_visits = Column(Integer, default=0)
    service_type = Column(String(50), default="maintenance")
    tank_size = Column(String(50), default="medium")
    
    # Schedule
    start_date = Column(String(10), nullable=False)  # YYYY-MM-DD
    visit_interval_days = Column(Integer, default=30)
    
    # Status
    status = Column(String(20), default=AMCStatus.ACTIVE.value, index=True)
    
    # Payment (AMC is upfront, not per-visit)
    payment_status = Column(String(20), default="pending")
    
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    __table_args__ = (
        Index('ix_amc_plans_customer_status', 'customer_id', 'status'),
        Index('ix_amc_plans_shop_status', 'shop_id', 'status'),
    )


class GalleryItem(Base):
    """Shop gallery images."""
    __tablename__ = "gallery"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    
    image_url = Column(String(500), nullable=False)
    caption = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)  # Legacy field
    display_order = Column(Integer, default=0)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    # Relationships
    shop = relationship("Shop", back_populates="gallery_items")
    
    __table_args__ = (
        Index('ix_gallery_shop_order', 'shop_id', 'display_order'),
    )


class Review(Base):
    """Customer reviews."""
    __tablename__ = "reviews"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    user_name = Column(String(255), nullable=True)
    
    booking_id = Column(String(36), ForeignKey("bookings.id"), nullable=True)
    
    rating = Column(Integer, nullable=False)
    feedback = Column(Text, nullable=True)
    
    status = Column(String(20), default="pending")  # pending, approved, rejected
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    __table_args__ = (
        Index('ix_reviews_shop_status', 'shop_id', 'status'),
        CheckConstraint('rating >= 1 AND rating <= 5', name='check_rating_range'),
    )


class Notification(Base):
    """User notifications."""
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), nullable=True)  # new_booking, status_change, etc.
    related_id = Column(String(36), nullable=True)  # Reference to related entity
    
    read = Column(Boolean, default=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="notifications")
    
    __table_args__ = (
        Index('ix_notifications_user_read', 'user_id', 'read'),
        Index('ix_notifications_user_created', 'user_id', 'created_at'),
    )


class RoleRequest(Base):
    """Requests for new roles (e.g., shop admin registration)."""
    __tablename__ = "role_requests"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    user_name = Column(String(255), nullable=True)
    user_phone = Column(String(20), nullable=True)
    
    requested_role = Column(String(20), nullable=False)
    request_message = Column(Text, nullable=True)
    
    # Shop details (for shop_admin requests)
    shop_details = Column(JSONB, nullable=True)
    target_shop_id = Column(String(36), nullable=True)
    target_shop_name = Column(String(255), nullable=True)
    
    # Status
    status = Column(String(20), default=RoleRequestStatus.PENDING.value, index=True)
    
    # Review
    reviewed_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    reviewer_name = Column(String(255), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    remarks = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="role_requests", foreign_keys=[user_id])


class Setting(Base):
    """Application settings (slots, social links, app config, etc.)."""
    __tablename__ = "settings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)  # null = global
    
    setting_type = Column(String(50), nullable=False, index=True)  # slots, social, app_config, upi, etc.
    data = Column(JSONB, nullable=False)
    
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    __table_args__ = (
        UniqueConstraint('shop_id', 'setting_type', name='uq_setting_shop_type'),
    )


class SlotLock(Base):
    """Temporary slot locks for booking atomicity."""
    __tablename__ = "slot_locks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    
    date = Column(String(10), nullable=False)
    time_slot = Column(String(20), nullable=False)
    booking_id = Column(String(36), nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    __table_args__ = (
        UniqueConstraint('shop_id', 'date', 'time_slot', name='uq_slot_shop_date_time'),
        Index('ix_slot_locks_date_slot', 'date', 'time_slot'),
    )


class AIUsage(Base):
    """AI usage tracking per user/shop."""
    __tablename__ = "ai_usage"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    
    date = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    usage_count = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    
    __table_args__ = (
        UniqueConstraint('user_id', 'shop_id', 'date', name='uq_ai_usage_user_shop_date'),
    )


class ChatHistory(Base):
    """AI chat history."""
    __tablename__ = "chat_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    
    user_message = Column(Text, nullable=False)
    assistant_response = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class WorkItem(Base):
    """Unified work assignment items (from Priority 7)."""
    __tablename__ = "work_items"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    work_item_number = Column(String(20), unique=True, nullable=True)  # WI-000001
    sequence_number = Column(Integer, nullable=True)
    version = Column(Integer, default=1)  # Optimistic locking
    
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    customer_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    customer_name = Column(String(255), nullable=True)
    customer_phone = Column(String(20), nullable=True)
    customer_address = Column(Text, nullable=True)
    customer_area = Column(String(10), nullable=True)  # Pincode prefix for grouping
    
    # References (don't duplicate data, just reference)
    booking_ids = Column(ARRAY(String), default=[])
    order_ids = Column(ARRAY(String), default=[])
    amc_visit_ids = Column(ARRAY(String), default=[])
    
    # Staff assignments
    staff_assignments = Column(JSONB, default=[])
    staff_assignment_history = Column(JSONB, default=[])
    
    # Schedule
    schedule_date = Column(String(10), nullable=True, index=True)
    time_slot = Column(String(20), nullable=True)
    
    # Priority and status
    priority = Column(String(20), default=TaskPriority.NORMAL.value)
    status = Column(String(30), default=TaskStatus.CREATED.value, index=True)
    
    notes = Column(Text, nullable=True)
    
    # Completion
    completion_photos = Column(ARRAY(String), default=[])
    completion_notes = Column(Text, nullable=True)
    
    # Review
    review_status = Column(String(20), nullable=True)
    review_rating = Column(Integer, nullable=True)
    review_feedback = Column(Text, nullable=True)
    
    # Activity log (audit trail)
    activity_log = Column(JSONB, default=[])
    
    # Archive (soft delete)
    is_archived = Column(Boolean, default=False)
    archived_at = Column(DateTime(timezone=True), nullable=True)
    archived_by = Column(String(36), nullable=True)
    archive_reason = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    created_by = Column(String(36), nullable=True)
    
    __table_args__ = (
        Index('ix_work_items_shop_status', 'shop_id', 'status'),
        Index('ix_work_items_customer_status', 'customer_id', 'status'),
        Index('ix_work_items_schedule_date', 'schedule_date'),
    )


class StaffAvailability(Base):
    """Staff availability and workload tracking."""
    __tablename__ = "staff_availability"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    staff_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    
    staff_name = Column(String(255), nullable=True)
    staff_phone = Column(String(20), nullable=True)
    
    status = Column(String(20), default="available")  # available, busy, on_leave, offline
    current_workload = Column(Integer, default=0)
    max_daily_tasks = Column(Integer, default=10)
    
    # Leave tracking
    on_leave_until = Column(DateTime(timezone=True), nullable=True)
    leave_reason = Column(Text, nullable=True)
    
    # Areas/skills
    preferred_areas = Column(ARRAY(String), default=[])
    skills = Column(ARRAY(String), default=[])
    
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Counter(Base):
    """Sequence counters for human-readable IDs."""
    __tablename__ = "counters"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    counter_name = Column(String(50), unique=True, nullable=False)
    current_value = Column(Integer, default=0)
    
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class AuditLog(Base):
    """Audit trail for critical actions."""
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    user_name = Column(String(255), nullable=True)
    user_role = Column(String(20), nullable=True)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    
    action = Column(String(50), nullable=False)
    entity_type = Column(String(50), nullable=False, index=True)
    entity_id = Column(String(36), nullable=True)
    
    old_value = Column(JSONB, nullable=True)
    new_value = Column(JSONB, nullable=True)
    
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    
    __table_args__ = (
        Index('ix_audit_logs_entity', 'entity_type', 'entity_id'),
        Index('ix_audit_logs_user', 'user_id', 'created_at'),
    )


# ============== V2 UNIFIED ORDERS (Legacy support) ==============

class UnifiedOrder(Base):
    """V2 unified orders (service + product combined)."""
    __tablename__ = "orders"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True, index=True)
    
    order_type = Column(String(20), nullable=False)  # service, product, combined
    
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    user_name = Column(String(255), nullable=True)
    user_phone = Column(String(20), nullable=True)
    
    # Service component (if applicable)
    service = Column(JSONB, nullable=True)
    
    # Product component (if applicable)
    products = Column(JSONB, nullable=True)
    products_total = Column(Float, nullable=True)
    delivery_address = Column(Text, nullable=True)
    
    # Status and payment
    status = Column(String(20), default="requested", index=True)
    payment_method = Column(String(20), default="cod")
    payment_status = Column(String(20), default="pending")
    
    # Staff assignment
    service_staff_id = Column(String(36), nullable=True)
    delivery_staff_id = Column(String(36), nullable=True)
    staff_notes = Column(JSONB, default=[])
    
    # Inventory
    inventory_reserved = Column(Boolean, default=False)
    
    notes = Column(Text, nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


# ============== DATABASE UTILITIES ==============

async def get_session() -> AsyncSession:
    """Get a database session (for dependency injection)."""
    async with AsyncSessionLocal() as session:
        yield session


@asynccontextmanager
async def get_db_session():
    """Context manager for database sessions."""
    session = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def create_all_tables():
    """Create all tables in the database."""
    # Create new engine to avoid connection pool caching
    from sqlalchemy.ext.asyncio import create_async_engine
    fresh_engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        pool_pre_ping=True
    )
    async with fresh_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, checkfirst=True)
    await fresh_engine.dispose()
    print("All PostgreSQL tables created successfully")


async def drop_all_tables():
    """Drop all tables (use with caution!)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    print("All PostgreSQL tables dropped")


# For running migrations or setup
if __name__ == "__main__":
    import asyncio
    asyncio.run(create_all_tables())
