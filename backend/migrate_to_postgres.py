"""MongoDB to PostgreSQL Migration Script for Aquaworld Nature Gallery V2.0

This script migrates all existing data from MongoDB to PostgreSQL while:
- Preserving all existing IDs and relationships
- Maintaining data integrity
- Creating proper foreign key relationships
- Reporting any migration issues
"""

import asyncio
import json
import os
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from motor.motor_asyncio import AsyncIOMotorClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

# Import PostgreSQL models
from database_pg import (
    Base, engine, AsyncSessionLocal,
    User, Shop, UserTank, Product, Service, ExtraCharge,
    Booking, BookingStatusHistory, ProductOrder, OrderStatusHistory,
    AMCPlan, GalleryItem, Review, Notification, RoleRequest,
    Setting, SlotLock, AIUsage, ChatHistory, WorkItem,
    StaffAvailability, Counter, AuditLog, UnifiedOrder,
    create_all_tables
)

# MongoDB connection
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
MONGO_DB_NAME = os.environ.get('DB_NAME', 'test_database')


class MigrationReport:
    """Track migration statistics and errors."""
    
    def __init__(self):
        self.success = {}
        self.errors = {}
        self.warnings = []
        self.skipped = {}
    
    def add_success(self, collection: str, count: int):
        self.success[collection] = count
    
    def add_error(self, collection: str, record_id: str, error: str):
        if collection not in self.errors:
            self.errors[collection] = []
        self.errors[collection].append({"id": record_id, "error": error})
    
    def add_warning(self, message: str):
        self.warnings.append(message)
    
    def add_skipped(self, collection: str, reason: str, count: int):
        if collection not in self.skipped:
            self.skipped[collection] = []
        self.skipped[collection].append({"reason": reason, "count": count})
    
    def to_dict(self):
        return {
            "success": self.success,
            "errors": self.errors,
            "warnings": self.warnings,
            "skipped": self.skipped,
            "total_migrated": sum(self.success.values()),
            "total_errors": sum(len(e) for e in self.errors.values())
        }
    
    def print_summary(self):
        print("\n" + "="*60)
        print("MIGRATION SUMMARY")
        print("="*60)
        
        print("\n✅ Successfully Migrated:")
        for col, count in self.success.items():
            print(f"   {col}: {count} records")
        
        if self.warnings:
            print("\n⚠️ Warnings:")
            for w in self.warnings:
                print(f"   - {w}")
        
        if self.errors:
            print("\n❌ Errors:")
            for col, errs in self.errors.items():
                print(f"   {col}: {len(errs)} errors")
                for e in errs[:3]:  # Show first 3
                    print(f"      - ID {e['id']}: {e['error']}")
                if len(errs) > 3:
                    print(f"      ... and {len(errs)-3} more")
        
        if self.skipped:
            print("\n⏭️ Skipped:")
            for col, reasons in self.skipped.items():
                for r in reasons:
                    print(f"   {col}: {r['count']} records ({r['reason']})")
        
        print("\n" + "="*60)
        print(f"Total Migrated: {sum(self.success.values())}")
        print(f"Total Errors: {sum(len(e) for e in self.errors.values())}")
        print("="*60)


def safe_datetime(value) -> Optional[datetime]:
    """Safely convert various datetime formats to datetime object."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
    if isinstance(value, str):
        try:
            # ISO format
            dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
        except Exception:
            return None
    return None


def safe_str(value, default="") -> str:
    """Safely convert to string."""
    if value is None:
        return default
    return str(value)


def safe_int(value, default=0) -> int:
    """Safely convert to int."""
    if value is None:
        return default
    try:
        return int(value)
    except Exception:
        return default


def safe_float(value, default=0.0) -> float:
    """Safely convert to float."""
    if value is None:
        return default
    try:
        return float(value)
    except Exception:
        return default


def safe_bool(value, default=False) -> bool:
    """Safely convert to bool."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return default


def safe_list(value) -> list:
    """Safely convert to list."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return []


def safe_dict(value) -> dict:
    """Safely convert to dict."""
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    return {}


async def migrate_users(mongo_db, session: AsyncSession, report: MigrationReport) -> Dict[str, str]:
    """Migrate users collection."""
    users = await mongo_db.users.find({}).to_list(None)
    user_id_map = {}
    migrated = 0
    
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
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(user)
            user_id_map[doc.get('id')] = user.id
            migrated += 1
        except Exception as e:
            report.add_error('users', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('users', migrated)
    return user_id_map


async def migrate_shops(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate shops collection."""
    shops = await mongo_db.shops.find({}).to_list(None)
    migrated = 0
    
    for doc in shops:
        try:
            shop = Shop(
                id=doc.get('id', str(doc.get('_id'))),
                name=safe_str(doc.get('name')),
                address=doc.get('address'),
                city=doc.get('city'),
                pincode=doc.get('pincode'),
                business_phone=doc.get('business_phone'),
                gst_number=doc.get('gst_number'),
                description=doc.get('description'),
                logo_url=doc.get('logo_url'),
                owner_id=doc.get('owner_id'),
                owner_name=doc.get('owner_name'),
                owner_phone=doc.get('owner_phone'),
                status=safe_str(doc.get('status'), 'active'),
                timezone=doc.get('timezone', 'Asia/Kolkata'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
                activated_at=safe_datetime(doc.get('activated_at')),
            )
            session.add(shop)
            migrated += 1
        except Exception as e:
            report.add_error('shops', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('shops', migrated)


async def migrate_user_tanks(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate user_tanks collection."""
    tanks = await mongo_db.user_tanks.find({}).to_list(None)
    migrated = 0
    
    for doc in tanks:
        try:
            tank = UserTank(
                id=doc.get('id', str(doc.get('_id'))),
                user_id=doc.get('user_id'),
                name=safe_str(doc.get('name'), 'My Tank'),
                size=doc.get('size'),
                fish=doc.get('fish'),
                plants=doc.get('plants'),
                filter_type=doc.get('filter'),
                lights=doc.get('lights'),
                notes=doc.get('notes'),
                customer_note=doc.get('customer_note'),
                shop_note=doc.get('shop_note'),
                image_url=doc.get('image_url'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(tank)
            migrated += 1
        except Exception as e:
            report.add_error('user_tanks', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('user_tanks', migrated)


async def migrate_products(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate products collection."""
    products = await mongo_db.products.find({}).to_list(None)
    migrated = 0
    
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
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(product)
            migrated += 1
        except Exception as e:
            report.add_error('products', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('products', migrated)


async def migrate_services(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate services collection."""
    services = await mongo_db.services.find({}).to_list(None)
    migrated = 0
    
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
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(service)
            migrated += 1
        except Exception as e:
            report.add_error('services', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('services', migrated)


async def migrate_extra_charges(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate extra_charges collection."""
    charges = await mongo_db.extra_charges.find({}).to_list(None)
    migrated = 0
    
    for doc in charges:
        try:
            charge = ExtraCharge(
                id=doc.get('id', str(doc.get('_id'))),
                shop_id=doc.get('shop_id'),
                name=safe_str(doc.get('name')),
                description=doc.get('description'),
                price=safe_int(doc.get('price')),
                is_active=safe_bool(doc.get('is_active'), True),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
            )
            session.add(charge)
            migrated += 1
        except Exception as e:
            report.add_error('extra_charges', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('extra_charges', migrated)


async def migrate_bookings(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate bookings collection."""
    bookings = await mongo_db.bookings.find({}).to_list(None)
    migrated = 0
    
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
                linked=safe_bool(doc.get('linked'), True),
                combined_order_id=doc.get('combined_order_id'),
                notes=doc.get('notes'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(booking)
            migrated += 1
        except Exception as e:
            report.add_error('bookings', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('bookings', migrated)


async def migrate_product_orders(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate product_orders collection."""
    orders = await mongo_db.product_orders.find({}).to_list(None)
    migrated = 0
    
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
                payment_reference=doc.get('payment_reference'),
                status=safe_str(doc.get('status'), 'pending'),
                delivery_staff_id=doc.get('delivery_staff_id'),
                delivery_staff_name=doc.get('delivery_staff_name'),
                delivered_at=safe_datetime(doc.get('delivered_at')),
                delivery_notes=doc.get('delivery_notes'),
                combined_order_id=doc.get('combined_order_id'),
                with_booking=safe_bool(doc.get('with_booking')),
                booking_id=doc.get('booking_id'),
                cancellation_reason=doc.get('cancellation_reason'),
                cancelled_at=safe_datetime(doc.get('cancelled_at')),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(order)
            migrated += 1
        except Exception as e:
            report.add_error('product_orders', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('product_orders', migrated)


async def migrate_amc_plans(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate amc_plans collection."""
    plans = await mongo_db.amc_plans.find({}).to_list(None)
    migrated = 0
    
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
                notes=doc.get('notes'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(plan)
            migrated += 1
        except Exception as e:
            report.add_error('amc_plans', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('amc_plans', migrated)


async def migrate_gallery(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate gallery collection."""
    items = await mongo_db.gallery.find({}).to_list(None)
    migrated = 0
    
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
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(item)
            migrated += 1
        except Exception as e:
            report.add_error('gallery', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('gallery', migrated)


async def migrate_reviews(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate reviews collection."""
    reviews = await mongo_db.reviews.find({}).to_list(None)
    migrated = 0
    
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
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
            )
            session.add(review)
            migrated += 1
        except Exception as e:
            report.add_error('reviews', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('reviews', migrated)


async def migrate_notifications(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate notifications collection."""
    notifs = await mongo_db.notifications.find({}).to_list(None)
    migrated = 0
    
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
                read_at=safe_datetime(doc.get('read_at')),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
            )
            session.add(notif)
            migrated += 1
        except Exception as e:
            report.add_error('notifications', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('notifications', migrated)


async def migrate_role_requests(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate role_requests collection."""
    requests = await mongo_db.role_requests.find({}).to_list(None)
    migrated = 0
    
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
                reviewed_by=doc.get('reviewed_by'),
                reviewer_name=doc.get('reviewer_name'),
                reviewed_at=safe_datetime(doc.get('reviewed_at')),
                remarks=doc.get('remarks'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
            )
            session.add(req)
            migrated += 1
        except Exception as e:
            report.add_error('role_requests', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('role_requests', migrated)


async def migrate_settings(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate settings collection."""
    settings = await mongo_db.settings.find({}).to_list(None)
    migrated = 0
    
    for doc in settings:
        try:
            # Extract type and prepare data
            setting_type = doc.get('type', 'unknown')
            data = {k: v for k, v in doc.items() if k not in ['_id', 'type', 'updated_at']}
            
            setting = Setting(
                id=doc.get('id', str(doc.get('_id'))),
                shop_id=doc.get('shop_id'),
                setting_type=setting_type,
                data=data,
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(setting)
            migrated += 1
        except Exception as e:
            report.add_error('settings', doc.get('type', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('settings', migrated)


async def migrate_slot_locks(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate slot_locks collection."""
    locks = await mongo_db.slot_locks.find({}).to_list(None)
    migrated = 0
    
    for doc in locks:
        try:
            lock = SlotLock(
                id=doc.get('id', str(doc.get('_id'))),
                shop_id=doc.get('shop_id'),
                date=safe_str(doc.get('date')),
                time_slot=safe_str(doc.get('time_slot')),
                booking_id=doc.get('booking_id'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                expires_at=safe_datetime(doc.get('expires_at')),
            )
            session.add(lock)
            migrated += 1
        except Exception as e:
            report.add_error('slot_locks', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('slot_locks', migrated)


async def migrate_ai_usage(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate ai_usage collection."""
    usage = await mongo_db.ai_usage.find({}).to_list(None)
    migrated = 0
    
    for doc in usage:
        try:
            ai = AIUsage(
                id=doc.get('id', str(doc.get('_id'))),
                user_id=doc.get('user_id'),
                shop_id=doc.get('shop_id'),
                date=safe_str(doc.get('date')),
                usage_count=safe_int(doc.get('usage_count', doc.get('count'))),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(ai)
            migrated += 1
        except Exception as e:
            report.add_error('ai_usage', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('ai_usage', migrated)


async def migrate_chat_history(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate chat_history collection."""
    chats = await mongo_db.chat_history.find({}).to_list(None)
    migrated = 0
    
    for doc in chats:
        try:
            chat = ChatHistory(
                id=doc.get('id', str(doc.get('_id'))),
                user_id=doc.get('user_id'),
                shop_id=doc.get('shop_id'),
                user_message=safe_str(doc.get('user_message', doc.get('message'))),
                assistant_response=safe_str(doc.get('assistant_response', doc.get('response'))),
                image_url=doc.get('image_url'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
            )
            session.add(chat)
            migrated += 1
        except Exception as e:
            report.add_error('chat_history', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('chat_history', migrated)


async def migrate_work_items(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate work_items collection."""
    items = await mongo_db.work_items.find({}).to_list(None)
    migrated = 0
    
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
                completion_photos=safe_list(doc.get('completion_photos')),
                completion_notes=doc.get('completion_notes'),
                review_status=doc.get('review_status'),
                review_rating=doc.get('review_rating'),
                review_feedback=doc.get('review_feedback'),
                activity_log=safe_list(doc.get('activity_log')),
                is_archived=safe_bool(doc.get('is_archived')),
                archived_at=safe_datetime(doc.get('archived_at')),
                archived_by=doc.get('archived_by'),
                archive_reason=doc.get('archive_reason'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
                created_by=doc.get('created_by'),
            )
            session.add(item)
            migrated += 1
        except Exception as e:
            report.add_error('work_items', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('work_items', migrated)


async def migrate_staff_availability(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate staff_availability collection."""
    staff = await mongo_db.staff_availability.find({}).to_list(None)
    migrated = 0
    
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
                on_leave_until=safe_datetime(doc.get('on_leave_until')),
                leave_reason=doc.get('leave_reason'),
                preferred_areas=safe_list(doc.get('preferred_areas')),
                skills=safe_list(doc.get('skills')),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(avail)
            migrated += 1
        except Exception as e:
            report.add_error('staff_availability', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('staff_availability', migrated)


async def migrate_counters(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate counters collection."""
    counters = await mongo_db.counters.find({}).to_list(None)
    migrated = 0
    
    for doc in counters:
        try:
            counter = Counter(
                id=doc.get('id', str(doc.get('_id'))),
                counter_name=safe_str(doc.get('name', 'work_item')),
                current_value=safe_int(doc.get('value', doc.get('current_value'))),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(counter)
            migrated += 1
        except Exception as e:
            report.add_error('counters', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('counters', migrated)


async def migrate_unified_orders(mongo_db, session: AsyncSession, report: MigrationReport):
    """Migrate orders collection (V2 unified orders)."""
    orders = await mongo_db.orders.find({}).to_list(None)
    migrated = 0
    
    for doc in orders:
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
                service_staff_id=doc.get('service_staff_id'),
                delivery_staff_id=doc.get('delivery_staff_id'),
                staff_notes=safe_list(doc.get('staff_notes')),
                inventory_reserved=safe_bool(doc.get('inventory_reserved')),
                notes=doc.get('notes'),
                cancellation_reason=doc.get('cancellation_reason'),
                created_at=safe_datetime(doc.get('created_at')) or datetime.now(timezone.utc),
                updated_at=safe_datetime(doc.get('updated_at')),
            )
            session.add(order)
            migrated += 1
        except Exception as e:
            report.add_error('orders', doc.get('id', 'unknown'), str(e))
    
    await session.flush()
    report.add_success('orders', migrated)


async def run_migration():
    """Main migration function."""
    print("="*60)
    print("MONGODB TO POSTGRESQL MIGRATION")
    print("="*60)
    print(f"\nSource: MongoDB ({MONGO_URL}/{MONGO_DB_NAME})")
    print(f"Target: PostgreSQL (aquaworld)")
    print("\nStarting migration...\n")
    
    # Connect to MongoDB
    mongo_client = AsyncIOMotorClient(MONGO_URL)
    mongo_db = mongo_client[MONGO_DB_NAME]
    
    # Create PostgreSQL tables
    print("Creating PostgreSQL tables...")
    await create_all_tables()
    
    # Initialize report
    report = MigrationReport()
    
    # Run migrations in order (respecting foreign key dependencies)
    async with AsyncSessionLocal() as session:
        try:
            # 1. Users first (no dependencies)
            print("Migrating users...")
            await migrate_users(mongo_db, session, report)
            
            # 2. Shops (depends on users for owner_id)
            print("Migrating shops...")
            await migrate_shops(mongo_db, session, report)
            
            # 3. User tanks (depends on users)
            print("Migrating user_tanks...")
            await migrate_user_tanks(mongo_db, session, report)
            
            # 4. Products and Services (depend on shops)
            print("Migrating products...")
            await migrate_products(mongo_db, session, report)
            
            print("Migrating services...")
            await migrate_services(mongo_db, session, report)
            
            print("Migrating extra_charges...")
            await migrate_extra_charges(mongo_db, session, report)
            
            # 5. AMC Plans (depends on users, shops, tanks)
            print("Migrating amc_plans...")
            await migrate_amc_plans(mongo_db, session, report)
            
            # 6. Bookings (depends on users, shops, tanks, AMC)
            print("Migrating bookings...")
            await migrate_bookings(mongo_db, session, report)
            
            # 7. Product Orders
            print("Migrating product_orders...")
            await migrate_product_orders(mongo_db, session, report)
            
            # 8. V2 Unified Orders
            print("Migrating unified orders...")
            await migrate_unified_orders(mongo_db, session, report)
            
            # 9. Other collections
            print("Migrating gallery...")
            await migrate_gallery(mongo_db, session, report)
            
            print("Migrating reviews...")
            await migrate_reviews(mongo_db, session, report)
            
            print("Migrating notifications...")
            await migrate_notifications(mongo_db, session, report)
            
            print("Migrating role_requests...")
            await migrate_role_requests(mongo_db, session, report)
            
            print("Migrating settings...")
            await migrate_settings(mongo_db, session, report)
            
            print("Migrating slot_locks...")
            await migrate_slot_locks(mongo_db, session, report)
            
            print("Migrating ai_usage...")
            await migrate_ai_usage(mongo_db, session, report)
            
            print("Migrating chat_history...")
            await migrate_chat_history(mongo_db, session, report)
            
            print("Migrating work_items...")
            await migrate_work_items(mongo_db, session, report)
            
            print("Migrating staff_availability...")
            await migrate_staff_availability(mongo_db, session, report)
            
            print("Migrating counters...")
            await migrate_counters(mongo_db, session, report)
            
            # Commit all changes
            await session.commit()
            print("\n✅ All migrations committed successfully!")
            
        except Exception as e:
            await session.rollback()
            print(f"\n❌ Migration failed: {e}")
            report.add_error('migration', 'global', str(e))
            raise
    
    # Close MongoDB connection
    mongo_client.close()
    
    # Print summary
    report.print_summary()
    
    # Save report to file
    with open('/app/mongodb_backup/migration_report.json', 'w') as f:
        json.dump(report.to_dict(), f, indent=2)
    print("\nMigration report saved to: /app/mongodb_backup/migration_report.json")
    
    return report


if __name__ == "__main__":
    asyncio.run(run_migration())
