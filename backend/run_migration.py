#!/usr/bin/env python3
"""Standalone migration script - creates tables and migrates data."""

import asyncio
import json
import os
import uuid
from datetime import datetime, timezone
from typing import Optional
from contextlib import asynccontextmanager

# Set environment before imports
os.environ.setdefault('DATABASE_URL', 'postgresql+asyncpg://aquaworld_user:aquaworld_pass_2026@127.0.0.1:5432/aquaworld')

from motor.motor_asyncio import AsyncIOMotorClient
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey,
    Index, CheckConstraint, UniqueConstraint, create_engine, text
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

DATABASE_URL = os.environ.get('DATABASE_URL')
MONGO_URL = 'mongodb://localhost:27017'
MONGO_DB_NAME = 'test_database'

print(f"PostgreSQL URL: {DATABASE_URL}")
print(f"MongoDB URL: {MONGO_URL}/{MONGO_DB_NAME}")

Base = declarative_base()

def generate_uuid():
    return str(uuid.uuid4())

def utc_now():
    return datetime.now(timezone.utc)

# ============== MODELS ==============

class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    phone = Column(String(20), unique=True, nullable=False)
    city = Column(String(100), default="Thane")
    pin_hash = Column(String(255), nullable=True)
    pin_attempts = Column(Integer, default=0)
    pin_locked_until = Column(DateTime(timezone=True), nullable=True)
    address_line1 = Column(String(500), nullable=True)
    address_line2 = Column(String(500), nullable=True)
    landmark = Column(String(255), nullable=True)
    pincode = Column(String(10), nullable=True)
    is_admin = Column(Boolean, default=False)
    roles = Column(ARRAY(String), default=["customer"])
    profile_photo_url = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    __table_args__ = (Index('ix_users_phone', 'phone'),)


class Shop(Base):
    __tablename__ = "shops"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    code = Column(String(20), unique=True, nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    pincode = Column(String(10), nullable=True)
    business_phone = Column(String(20), nullable=True)
    gst_number = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    logo_url = Column(String(500), nullable=True)
    timezone = Column(String(50), default="Asia/Kolkata")
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    owner_name = Column(String(255), nullable=True)
    owner_phone = Column(String(20), nullable=True)
    status = Column(String(20), default="active")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    activated_at = Column(DateTime(timezone=True), nullable=True)
    suspended_at = Column(DateTime(timezone=True), nullable=True)


class UserTank(Base):
    __tablename__ = "user_tanks"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False, default="My Tank")
    size = Column(String(50), nullable=True)
    tank_type = Column(String(100), nullable=True)
    fish = Column(Text, nullable=True)
    plants = Column(Text, nullable=True)
    filter_type = Column(String(100), nullable=True)
    lights = Column(String(100), nullable=True)
    customer_note = Column(Text, nullable=True)
    shop_note = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Product(Base):
    __tablename__ = "products"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    category = Column(String(100), default="General")
    image_url = Column(String(500), nullable=True)
    stock = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Service(Base):
    __tablename__ = "services"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    name = Column(String(255), nullable=False)
    service_key = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    pricing = Column(JSONB, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class ExtraCharge(Base):
    __tablename__ = "extra_charges"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Booking(Base):
    __tablename__ = "bookings"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    tank_id = Column(String(36), ForeignKey("user_tanks.id"), nullable=True)
    user_name = Column(String(255), nullable=True)
    user_phone = Column(String(20), nullable=True)
    service_address = Column(Text, nullable=True)
    service_type = Column(String(50), nullable=False)
    tank_size = Column(String(50), nullable=False)
    date = Column(String(10), nullable=False)
    time_slot = Column(String(20), nullable=False)
    extra_charges = Column(JSONB, default=[])
    price_range = Column(String(50), nullable=True)
    final_price = Column(Integer, nullable=True)
    status = Column(String(20), default="requested")
    assigned_staff_id = Column(String(36), nullable=True)
    assigned_staff_name = Column(String(255), nullable=True)
    amc_id = Column(String(36), nullable=True)
    amc_visit_number = Column(Integer, nullable=True)
    is_amc = Column(Boolean, default=False)
    linked = Column(Boolean, default=True)
    combined_order_id = Column(String(36), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class BookingStatusHistory(Base):
    __tablename__ = "booking_status_history"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    booking_id = Column(String(36), ForeignKey("bookings.id"), nullable=False)
    status_from = Column(String(20), nullable=True)
    status_to = Column(String(20), nullable=False)
    changed_by_id = Column(String(36), nullable=True)
    changed_by_name = Column(String(255), nullable=True)
    changed_by_role = Column(String(20), nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class ProductOrder(Base):
    __tablename__ = "product_orders"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    user_name = Column(String(255), nullable=True)
    user_phone = Column(String(20), nullable=True)
    items = Column(JSONB, nullable=False)
    total = Column(Float, nullable=False)
    delivery_address = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    payment_method = Column(String(20), default="cod")
    payment_status = Column(String(20), default="pending")
    payment_reference = Column(String(100), nullable=True)
    status = Column(String(20), default="pending")
    delivery_staff_id = Column(String(36), nullable=True)
    delivery_staff_name = Column(String(255), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    delivery_notes = Column(Text, nullable=True)
    combined_order_id = Column(String(36), nullable=True)
    with_booking = Column(Boolean, default=False)
    booking_id = Column(String(36), nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    order_id = Column(String(36), ForeignKey("product_orders.id"), nullable=False)
    status_from = Column(String(20), nullable=True)
    status_to = Column(String(20), nullable=False)
    changed_by_id = Column(String(36), nullable=True)
    changed_by_name = Column(String(255), nullable=True)
    changed_by_role = Column(String(20), nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class AMCPlan(Base):
    __tablename__ = "amc_plans"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    customer_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    customer_name = Column(String(255), nullable=True)
    customer_phone = Column(String(20), nullable=True)
    tank_id = Column(String(36), ForeignKey("user_tanks.id"), nullable=True)
    plan_name = Column(String(255), nullable=False)
    total_visits = Column(Integer, nullable=False)
    completed_visits = Column(Integer, default=0)
    service_type = Column(String(50), default="maintenance")
    tank_size = Column(String(50), default="medium")
    start_date = Column(String(10), nullable=False)
    visit_interval_days = Column(Integer, default=30)
    status = Column(String(20), default="active")
    payment_status = Column(String(20), default="pending")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class GalleryItem(Base):
    __tablename__ = "gallery"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    image_url = Column(String(500), nullable=False)
    caption = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    display_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Review(Base):
    __tablename__ = "reviews"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    user_name = Column(String(255), nullable=True)
    booking_id = Column(String(36), ForeignKey("bookings.id"), nullable=True)
    rating = Column(Integer, nullable=False)
    feedback = Column(Text, nullable=True)
    status = Column(String(20), default="pending")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), nullable=True)
    related_id = Column(String(36), nullable=True)
    read = Column(Boolean, default=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class RoleRequest(Base):
    __tablename__ = "role_requests"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    user_name = Column(String(255), nullable=True)
    user_phone = Column(String(20), nullable=True)
    requested_role = Column(String(20), nullable=False)
    request_message = Column(Text, nullable=True)
    shop_details = Column(JSONB, nullable=True)
    target_shop_id = Column(String(36), nullable=True)
    target_shop_name = Column(String(255), nullable=True)
    status = Column(String(20), default="pending")
    reviewed_by = Column(String(36), nullable=True)
    reviewer_name = Column(String(255), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Setting(Base):
    __tablename__ = "settings"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    setting_type = Column(String(50), nullable=False)
    data = Column(JSONB, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    __table_args__ = (UniqueConstraint('shop_id', 'setting_type', name='uq_setting_shop_type'),)


class SlotLock(Base):
    __tablename__ = "slot_locks"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    date = Column(String(10), nullable=False)
    time_slot = Column(String(20), nullable=False)
    booking_id = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    __table_args__ = (UniqueConstraint('shop_id', 'date', 'time_slot', name='uq_slot_shop_date_time'),)


class AIUsage(Base):
    __tablename__ = "ai_usage"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    date = Column(String(10), nullable=False)
    usage_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class ChatHistory(Base):
    __tablename__ = "chat_history"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    user_message = Column(Text, nullable=False)
    assistant_response = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class WorkItem(Base):
    __tablename__ = "work_items"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    work_item_number = Column(String(20), unique=True, nullable=True)
    sequence_number = Column(Integer, nullable=True)
    version = Column(Integer, default=1)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    customer_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    customer_name = Column(String(255), nullable=True)
    customer_phone = Column(String(20), nullable=True)
    customer_address = Column(Text, nullable=True)
    customer_area = Column(String(10), nullable=True)
    booking_ids = Column(ARRAY(String), default=[])
    order_ids = Column(ARRAY(String), default=[])
    amc_visit_ids = Column(ARRAY(String), default=[])
    staff_assignments = Column(JSONB, default=[])
    staff_assignment_history = Column(JSONB, default=[])
    schedule_date = Column(String(10), nullable=True)
    time_slot = Column(String(20), nullable=True)
    priority = Column(String(20), default="normal")
    status = Column(String(30), default="created")
    notes = Column(Text, nullable=True)
    completion_photos = Column(ARRAY(String), default=[])
    completion_notes = Column(Text, nullable=True)
    review_status = Column(String(20), nullable=True)
    review_rating = Column(Integer, nullable=True)
    review_feedback = Column(Text, nullable=True)
    activity_log = Column(JSONB, default=[])
    is_archived = Column(Boolean, default=False)
    archived_at = Column(DateTime(timezone=True), nullable=True)
    archived_by = Column(String(36), nullable=True)
    archive_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    created_by = Column(String(36), nullable=True)


class StaffAvailability(Base):
    __tablename__ = "staff_availability"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    staff_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    staff_name = Column(String(255), nullable=True)
    staff_phone = Column(String(20), nullable=True)
    status = Column(String(20), default="available")
    current_workload = Column(Integer, default=0)
    max_daily_tasks = Column(Integer, default=10)
    on_leave_until = Column(DateTime(timezone=True), nullable=True)
    leave_reason = Column(Text, nullable=True)
    preferred_areas = Column(ARRAY(String), default=[])
    skills = Column(ARRAY(String), default=[])
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Counter(Base):
    __tablename__ = "counters"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    counter_name = Column(String(50), unique=True, nullable=False)
    current_value = Column(Integer, default=0)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), nullable=True)
    user_name = Column(String(255), nullable=True)
    user_role = Column(String(20), nullable=True)
    shop_id = Column(String(36), nullable=True)
    action = Column(String(50), nullable=False)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(String(36), nullable=True)
    old_value = Column(JSONB, nullable=True)
    new_value = Column(JSONB, nullable=True)
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class UnifiedOrder(Base):
    __tablename__ = "orders"
    id = Column(String(36), primary_key=True, default=generate_uuid)
    shop_id = Column(String(36), ForeignKey("shops.id"), nullable=True)
    order_type = Column(String(20), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    user_name = Column(String(255), nullable=True)
    user_phone = Column(String(20), nullable=True)
    service = Column(JSONB, nullable=True)
    products = Column(JSONB, nullable=True)
    products_total = Column(Float, nullable=True)
    delivery_address = Column(Text, nullable=True)
    status = Column(String(20), default="requested")
    payment_method = Column(String(20), default="cod")
    payment_status = Column(String(20), default="pending")
    service_staff_id = Column(String(36), nullable=True)
    delivery_staff_id = Column(String(36), nullable=True)
    staff_notes = Column(JSONB, default=[])
    inventory_reserved = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


# ============== HELPERS ==============

def safe_datetime(value) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
        except Exception:
            return None
    return None


def safe_str(value, default=""):
    return str(value) if value is not None else default


def safe_int(value, default=0):
    try:
        return int(value) if value is not None else default
    except Exception:
        return default


def safe_float(value, default=0.0):
    try:
        return float(value) if value is not None else default
    except Exception:
        return default


def safe_bool(value, default=False):
    return bool(value) if value is not None else default


def safe_list(value):
    return value if isinstance(value, list) else []


def safe_dict(value):
    return value if isinstance(value, dict) else {}


# ============== MIGRATION ==============

async def run_migration():
    print("\n" + "="*60)
    print("MONGODB TO POSTGRESQL MIGRATION")
    print("="*60)
    
    # Connect to MongoDB
    mongo_client = AsyncIOMotorClient(MONGO_URL)
    mongo_db = mongo_client[MONGO_DB_NAME]
    
    # Create PostgreSQL engine
    engine = create_async_engine(DATABASE_URL, echo=False)
    
    # Create tables
    print("\nCreating PostgreSQL tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created!")
    
    # Create session
    AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    success = {}
    errors = {}
    
    async with AsyncSessionLocal() as session:
        try:
            # 1. Users
            print("\nMigrating users...")
            users = await mongo_db.users.find({}).to_list(None)
            count = 0
            for doc in users:
                try:
                    user = User(
                        id=doc.get('id', str(doc.get('_id'))),
                        name=safe_str(doc.get('name'), 'Unknown'),
                        phone=safe_str(doc.get('phone')),
                        city=safe_str(doc.get('city'), 'Thane'),
                        is_admin=safe_bool(doc.get('is_admin')),
                        roles=safe_list(doc.get('roles')) or ['customer'],
                        address_line1=doc.get('address_line1'),
                        address_line2=doc.get('address_line2'),
                        landmark=doc.get('landmark'),
                        pincode=doc.get('pincode'),
                        profile_photo_url=doc.get('profile_photo_url'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(user)
                    count += 1
                except Exception as e:
                    errors.setdefault('users', []).append(str(e))
            await session.flush()
            success['users'] = count
            print(f"  Migrated {count} users")
            
            # 2. Shops
            print("Migrating shops...")
            shops = await mongo_db.shops.find({}).to_list(None)
            count = 0
            for doc in shops:
                try:
                    shop = Shop(
                        id=doc.get('id', str(doc.get('_id'))),
                        name=safe_str(doc.get('name')),
                        address=doc.get('address'),
                        city=doc.get('city'),
                        pincode=doc.get('pincode'),
                        business_phone=doc.get('business_phone'),
                        owner_id=doc.get('owner_id'),
                        owner_name=doc.get('owner_name'),
                        owner_phone=doc.get('owner_phone'),
                        status=safe_str(doc.get('status'), 'active'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(shop)
                    count += 1
                except Exception as e:
                    errors.setdefault('shops', []).append(str(e))
            await session.flush()
            success['shops'] = count
            print(f"  Migrated {count} shops")
            
            # 3. User Tanks
            print("Migrating user_tanks...")
            tanks = await mongo_db.user_tanks.find({}).to_list(None)
            count = 0
            for doc in tanks:
                try:
                    tank = UserTank(
                        id=doc.get('id', str(doc.get('_id'))),
                        user_id=doc.get('user_id'),
                        name=safe_str(doc.get('name'), 'My Tank'),
                        size=doc.get('size'),
                        fish=doc.get('fish'),
                        plants=doc.get('plants'),
                        notes=doc.get('notes'),
                        image_url=doc.get('image_url'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(tank)
                    count += 1
                except Exception as e:
                    errors.setdefault('user_tanks', []).append(str(e))
            await session.flush()
            success['user_tanks'] = count
            print(f"  Migrated {count} tanks")
            
            # 4. Products
            print("Migrating products...")
            products = await mongo_db.products.find({}).to_list(None)
            count = 0
            for doc in products:
                try:
                    product = Product(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        name=safe_str(doc.get('name')),
                        description=doc.get('description'),
                        price=safe_float(doc.get('price')),
                        category=safe_str(doc.get('category'), 'General'),
                        image_url=doc.get('image_url'),
                        stock=safe_int(doc.get('stock')),
                        is_active=safe_bool(doc.get('is_active'), True),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(product)
                    count += 1
                except Exception as e:
                    errors.setdefault('products', []).append(str(e))
            await session.flush()
            success['products'] = count
            print(f"  Migrated {count} products")
            
            # 5. Services
            print("Migrating services...")
            services = await mongo_db.services.find({}).to_list(None)
            count = 0
            for doc in services:
                try:
                    service = Service(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        name=safe_str(doc.get('name')),
                        service_key=safe_str(doc.get('service_key')),
                        description=doc.get('description'),
                        pricing=safe_dict(doc.get('pricing')),
                        is_active=safe_bool(doc.get('is_active'), True),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(service)
                    count += 1
                except Exception as e:
                    errors.setdefault('services', []).append(str(e))
            await session.flush()
            success['services'] = count
            print(f"  Migrated {count} services")
            
            # 6. Extra Charges
            print("Migrating extra_charges...")
            charges = await mongo_db.extra_charges.find({}).to_list(None)
            count = 0
            for doc in charges:
                try:
                    charge = ExtraCharge(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        name=safe_str(doc.get('name')),
                        description=doc.get('description'),
                        price=safe_int(doc.get('price')),
                        is_active=safe_bool(doc.get('is_active'), True),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(charge)
                    count += 1
                except Exception as e:
                    errors.setdefault('extra_charges', []).append(str(e))
            await session.flush()
            success['extra_charges'] = count
            print(f"  Migrated {count} extra charges")
            
            # 7. AMC Plans
            print("Migrating amc_plans...")
            plans = await mongo_db.amc_plans.find({}).to_list(None)
            count = 0
            for doc in plans:
                try:
                    plan = AMCPlan(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        customer_id=doc.get('customer_id'),
                        customer_name=doc.get('customer_name'),
                        customer_phone=doc.get('customer_phone'),
                        tank_id=doc.get('tank_id'),
                        plan_name=safe_str(doc.get('plan_name')),
                        total_visits=safe_int(doc.get('total_visits')),
                        completed_visits=safe_int(doc.get('completed_visits')),
                        service_type=safe_str(doc.get('service_type'), 'maintenance'),
                        tank_size=safe_str(doc.get('tank_size'), 'medium'),
                        start_date=safe_str(doc.get('start_date')),
                        visit_interval_days=safe_int(doc.get('visit_interval_days'), 30),
                        status=safe_str(doc.get('status'), 'active'),
                        payment_status=safe_str(doc.get('payment_status'), 'pending'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(plan)
                    count += 1
                except Exception as e:
                    errors.setdefault('amc_plans', []).append(str(e))
            await session.flush()
            success['amc_plans'] = count
            print(f"  Migrated {count} AMC plans")
            
            # 8. Bookings
            print("Migrating bookings...")
            bookings = await mongo_db.bookings.find({}).to_list(None)
            count = 0
            for doc in bookings:
                try:
                    booking = Booking(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        user_id=doc.get('user_id'),
                        tank_id=doc.get('tank_id'),
                        user_name=doc.get('user_name'),
                        user_phone=doc.get('user_phone'),
                        service_address=doc.get('service_address'),
                        service_type=safe_str(doc.get('service_type')),
                        tank_size=safe_str(doc.get('tank_size')),
                        date=safe_str(doc.get('date')),
                        time_slot=safe_str(doc.get('time_slot')),
                        extra_charges=safe_list(doc.get('extra_charges')),
                        price_range=doc.get('price_range'),
                        final_price=doc.get('final_price'),
                        status=safe_str(doc.get('status'), 'requested'),
                        assigned_staff_id=doc.get('assigned_staff_id'),
                        assigned_staff_name=doc.get('assigned_staff_name'),
                        amc_id=doc.get('amc_id'),
                        amc_visit_number=doc.get('amc_visit_number'),
                        is_amc=safe_bool(doc.get('is_amc')),
                        notes=doc.get('notes'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(booking)
                    count += 1
                except Exception as e:
                    errors.setdefault('bookings', []).append(str(e))
            await session.flush()
            success['bookings'] = count
            print(f"  Migrated {count} bookings")
            
            # 9. Product Orders
            print("Migrating product_orders...")
            orders = await mongo_db.product_orders.find({}).to_list(None)
            count = 0
            for doc in orders:
                try:
                    order = ProductOrder(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        user_id=doc.get('user_id'),
                        user_name=doc.get('user_name'),
                        user_phone=doc.get('user_phone'),
                        items=safe_list(doc.get('items')),
                        total=safe_float(doc.get('total')),
                        delivery_address=doc.get('delivery_address'),
                        notes=doc.get('notes'),
                        payment_method=safe_str(doc.get('payment_method'), 'cod'),
                        payment_status=safe_str(doc.get('payment_status'), 'pending'),
                        status=safe_str(doc.get('status'), 'pending'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(order)
                    count += 1
                except Exception as e:
                    errors.setdefault('product_orders', []).append(str(e))
            await session.flush()
            success['product_orders'] = count
            print(f"  Migrated {count} product orders")
            
            # 10. Unified Orders
            print("Migrating unified orders...")
            uorders = await mongo_db.orders.find({}).to_list(None)
            count = 0
            for doc in uorders:
                try:
                    order = UnifiedOrder(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        order_type=safe_str(doc.get('order_type'), 'product'),
                        user_id=doc.get('user_id'),
                        user_name=doc.get('user_name'),
                        user_phone=doc.get('user_phone'),
                        service=safe_dict(doc.get('service')),
                        products=safe_list(doc.get('products')),
                        products_total=doc.get('products_total'),
                        delivery_address=doc.get('delivery_address'),
                        status=safe_str(doc.get('status'), 'requested'),
                        payment_method=safe_str(doc.get('payment_method'), 'cod'),
                        payment_status=safe_str(doc.get('payment_status'), 'pending'),
                        notes=doc.get('notes'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(order)
                    count += 1
                except Exception as e:
                    errors.setdefault('orders', []).append(str(e))
            await session.flush()
            success['orders'] = count
            print(f"  Migrated {count} unified orders")
            
            # 11. Gallery
            print("Migrating gallery...")
            items = await mongo_db.gallery.find({}).to_list(None)
            count = 0
            for doc in items:
                try:
                    item = GalleryItem(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        image_url=safe_str(doc.get('image_url')),
                        caption=doc.get('caption'),
                        notes=doc.get('notes'),
                        display_order=safe_int(doc.get('display_order')),
                        is_active=safe_bool(doc.get('is_active'), True),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(item)
                    count += 1
                except Exception as e:
                    errors.setdefault('gallery', []).append(str(e))
            await session.flush()
            success['gallery'] = count
            print(f"  Migrated {count} gallery items")
            
            # 12. Reviews
            print("Migrating reviews...")
            reviews = await mongo_db.reviews.find({}).to_list(None)
            count = 0
            for doc in reviews:
                try:
                    review = Review(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        user_id=doc.get('user_id'),
                        user_name=doc.get('user_name'),
                        booking_id=doc.get('booking_id'),
                        rating=safe_int(doc.get('rating'), 5),
                        feedback=doc.get('feedback'),
                        status=safe_str(doc.get('status'), 'pending'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(review)
                    count += 1
                except Exception as e:
                    errors.setdefault('reviews', []).append(str(e))
            await session.flush()
            success['reviews'] = count
            print(f"  Migrated {count} reviews")
            
            # 13. Notifications
            print("Migrating notifications...")
            notifs = await mongo_db.notifications.find({}).to_list(None)
            count = 0
            for doc in notifs:
                try:
                    notif = Notification(
                        id=doc.get('id', str(doc.get('_id'))),
                        user_id=doc.get('user_id'),
                        shop_id=doc.get('shop_id'),
                        title=safe_str(doc.get('title')),
                        message=safe_str(doc.get('message')),
                        notification_type=doc.get('type'),
                        related_id=doc.get('related_id'),
                        read=safe_bool(doc.get('read')),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(notif)
                    count += 1
                except Exception as e:
                    errors.setdefault('notifications', []).append(str(e))
            await session.flush()
            success['notifications'] = count
            print(f"  Migrated {count} notifications")
            
            # 14. Role Requests
            print("Migrating role_requests...")
            requests = await mongo_db.role_requests.find({}).to_list(None)
            count = 0
            for doc in requests:
                try:
                    req = RoleRequest(
                        id=doc.get('id', str(doc.get('_id'))),
                        user_id=doc.get('user_id'),
                        user_name=doc.get('user_name'),
                        user_phone=doc.get('user_phone'),
                        requested_role=safe_str(doc.get('requested_role')),
                        request_message=doc.get('request_message'),
                        shop_details=safe_dict(doc.get('shop_details')),
                        target_shop_id=doc.get('target_shop_id'),
                        target_shop_name=doc.get('target_shop_name'),
                        status=safe_str(doc.get('status'), 'pending'),
                        remarks=doc.get('remarks'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(req)
                    count += 1
                except Exception as e:
                    errors.setdefault('role_requests', []).append(str(e))
            await session.flush()
            success['role_requests'] = count
            print(f"  Migrated {count} role requests")
            
            # 15. Settings
            print("Migrating settings...")
            settings = await mongo_db.settings.find({}).to_list(None)
            count = 0
            for doc in settings:
                try:
                    setting_type = doc.get('type', 'unknown')
                    data = {k: v for k, v in doc.items() if k not in ['_id', 'type', 'updated_at', 'id']}
                    setting = Setting(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        setting_type=setting_type,
                        data=data,
                    )
                    session.add(setting)
                    count += 1
                except Exception as e:
                    errors.setdefault('settings', []).append(str(e))
            await session.flush()
            success['settings'] = count
            print(f"  Migrated {count} settings")
            
            # 16. Slot Locks
            print("Migrating slot_locks...")
            locks = await mongo_db.slot_locks.find({}).to_list(None)
            count = 0
            for doc in locks:
                try:
                    lock = SlotLock(
                        id=doc.get('id', str(doc.get('_id'))),
                        shop_id=doc.get('shop_id'),
                        date=safe_str(doc.get('date')),
                        time_slot=safe_str(doc.get('time_slot')),
                        booking_id=doc.get('booking_id'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(lock)
                    count += 1
                except Exception as e:
                    errors.setdefault('slot_locks', []).append(str(e))
            await session.flush()
            success['slot_locks'] = count
            print(f"  Migrated {count} slot locks")
            
            # 17. AI Usage
            print("Migrating ai_usage...")
            usage = await mongo_db.ai_usage.find({}).to_list(None)
            count = 0
            for doc in usage:
                try:
                    ai = AIUsage(
                        id=doc.get('id', str(doc.get('_id'))),
                        user_id=doc.get('user_id'),
                        shop_id=doc.get('shop_id'),
                        date=safe_str(doc.get('date')),
                        usage_count=safe_int(doc.get('usage_count', doc.get('count'))),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(ai)
                    count += 1
                except Exception as e:
                    errors.setdefault('ai_usage', []).append(str(e))
            await session.flush()
            success['ai_usage'] = count
            print(f"  Migrated {count} AI usage records")
            
            # 18. Chat History
            print("Migrating chat_history...")
            chats = await mongo_db.chat_history.find({}).to_list(None)
            count = 0
            for doc in chats:
                try:
                    chat = ChatHistory(
                        id=doc.get('id', str(doc.get('_id'))),
                        user_id=doc.get('user_id'),
                        shop_id=doc.get('shop_id'),
                        user_message=safe_str(doc.get('user_message', doc.get('message'))),
                        assistant_response=safe_str(doc.get('assistant_response', doc.get('response'))),
                        image_url=doc.get('image_url'),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                    )
                    session.add(chat)
                    count += 1
                except Exception as e:
                    errors.setdefault('chat_history', []).append(str(e))
            await session.flush()
            success['chat_history'] = count
            print(f"  Migrated {count} chat history records")
            
            # 19. Work Items
            print("Migrating work_items...")
            items = await mongo_db.work_items.find({}).to_list(None)
            count = 0
            for doc in items:
                try:
                    item = WorkItem(
                        id=doc.get('id', str(doc.get('_id'))),
                        work_item_number=doc.get('work_item_number'),
                        sequence_number=doc.get('sequence_number'),
                        version=safe_int(doc.get('version'), 1),
                        shop_id=doc.get('shop_id'),
                        customer_id=doc.get('customer_id'),
                        customer_name=doc.get('customer_name'),
                        customer_phone=doc.get('customer_phone'),
                        customer_address=doc.get('customer_address'),
                        customer_area=doc.get('customer_area'),
                        booking_ids=safe_list(doc.get('booking_ids')),
                        order_ids=safe_list(doc.get('order_ids')),
                        amc_visit_ids=safe_list(doc.get('amc_visit_ids')),
                        staff_assignments=safe_list(doc.get('staff_assignments')),
                        staff_assignment_history=safe_list(doc.get('staff_assignment_history')),
                        schedule_date=doc.get('schedule_date'),
                        time_slot=doc.get('time_slot'),
                        priority=safe_str(doc.get('priority'), 'normal'),
                        status=safe_str(doc.get('status'), 'created'),
                        notes=doc.get('notes'),
                        activity_log=safe_list(doc.get('activity_log')),
                        is_archived=safe_bool(doc.get('is_archived')),
                        created_at=safe_datetime(doc.get('created_at')) or utc_now(),
                        created_by=doc.get('created_by'),
                    )
                    session.add(item)
                    count += 1
                except Exception as e:
                    errors.setdefault('work_items', []).append(str(e))
            await session.flush()
            success['work_items'] = count
            print(f"  Migrated {count} work items")
            
            # 20. Staff Availability
            print("Migrating staff_availability...")
            staff = await mongo_db.staff_availability.find({}).to_list(None)
            count = 0
            for doc in staff:
                try:
                    avail = StaffAvailability(
                        id=doc.get('id', str(doc.get('_id'))),
                        staff_id=doc.get('staff_id'),
                        shop_id=doc.get('shop_id'),
                        staff_name=doc.get('staff_name'),
                        staff_phone=doc.get('staff_phone'),
                        status=safe_str(doc.get('status'), 'available'),
                        current_workload=safe_int(doc.get('current_workload')),
                        max_daily_tasks=safe_int(doc.get('max_daily_tasks'), 10),
                        preferred_areas=safe_list(doc.get('preferred_areas')),
                        skills=safe_list(doc.get('skills')),
                    )
                    session.add(avail)
                    count += 1
                except Exception as e:
                    errors.setdefault('staff_availability', []).append(str(e))
            await session.flush()
            success['staff_availability'] = count
            print(f"  Migrated {count} staff availability records")
            
            # 21. Counters
            print("Migrating counters...")
            counters = await mongo_db.counters.find({}).to_list(None)
            count = 0
            for doc in counters:
                try:
                    counter = Counter(
                        id=doc.get('id', str(doc.get('_id'))),
                        counter_name=safe_str(doc.get('name', 'work_item')),
                        current_value=safe_int(doc.get('value', doc.get('current_value'))),
                    )
                    session.add(counter)
                    count += 1
                except Exception as e:
                    errors.setdefault('counters', []).append(str(e))
            await session.flush()
            success['counters'] = count
            print(f"  Migrated {count} counters")
            
            # Commit all changes
            await session.commit()
            print("\n✅ All migrations committed successfully!")
            
        except Exception as e:
            await session.rollback()
            print(f"\n❌ Migration failed: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    # Close connections
    mongo_client.close()
    await engine.dispose()
    
    # Print summary
    print("\n" + "="*60)
    print("MIGRATION SUMMARY")
    print("="*60)
    
    print("\n✅ Successfully Migrated:")
    total = 0
    for col, count in success.items():
        print(f"   {col}: {count} records")
        total += count
    
    if errors:
        print("\n❌ Errors:")
        for col, errs in errors.items():
            print(f"   {col}: {len(errs)} errors")
            for e in errs[:2]:
                print(f"      - {e[:100]}")
    
    print(f"\nTotal records migrated: {total}")
    
    # Save report
    report = {
        "success": success,
        "errors": {k: len(v) for k, v in errors.items()},
        "total_migrated": total
    }
    with open('/app/mongodb_backup/migration_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    print("\nReport saved to: /app/mongodb_backup/migration_report.json")


if __name__ == "__main__":
    asyncio.run(run_migration())
