"""Shared service helpers - slot management, pricing, formatting."""
from database import db
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


async def lock_slot(date: str, time_slot: str, booking_id: str, shop_id: str = None) -> bool:
    """Attempt to lock a slot atomically - returns False if already locked.
    
    Shop-scoped: if shop_id provided, lock is per-shop.
    """
    try:
        query = {"date": date, "time_slot": time_slot}
        if shop_id:
            query["shop_id"] = shop_id
        
        insert_doc = {
            "booking_id": booking_id,
            "locked_at": datetime.now(timezone.utc).isoformat()
        }
        if shop_id:
            insert_doc["shop_id"] = shop_id
        
        result = await db.slot_locks.update_one(
            query,
            {"$setOnInsert": insert_doc},
            upsert=True
        )
        if result.upserted_id:
            return True
        existing = await db.slot_locks.find_one(query)
        return existing and existing.get("booking_id") == booking_id
    except Exception as e:
        logger.error(f"Slot lock error: {e}")
        return False


async def release_slot(date: str, time_slot: str, shop_id: str = None):
    """Release a slot lock."""
    query = {"date": date, "time_slot": time_slot}
    if shop_id:
        query["shop_id"] = shop_id
    await db.slot_locks.delete_one(query)


async def check_slot_available(date: str, time_slot: str, exclude_booking_id: str = None, shop_id: str = None) -> bool:
    """Check if a slot is available (not already booked).
    
    Shop-scoped: if shop_id provided, checks only that shop's bookings.
    """
    query = {
        "date": date,
        "time_slot": time_slot,
        "status": {"$in": ["requested", "confirmed", "rescheduled"]}
    }
    if shop_id:
        query["shop_id"] = shop_id
    if exclude_booking_id:
        query["id"] = {"$ne": exclude_booking_id}
    existing = await db.bookings.find_one(query)
    return existing is None


async def validate_user_address(user: dict) -> bool:
    """Check if user has set their service address."""
    return bool(user.get("address_line1") and user.get("pincode"))


async def get_dynamic_price_range(service_type: str, tank_size: str) -> str:
    """Get price range from database, fallback to defaults."""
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
    defaults = {
        "setup": {"small": "₹2,000 - ₹3,500", "medium": "₹4,000 - ₹6,500", "large": "₹7,000 - ₹12,000"},
        "maintenance": {"small": "₹500 - ₹800", "medium": "₹1,000 - ₹1,500", "large": "₹2,000 - ₹3,000"}
    }
    return defaults.get(service_type, {}).get(tank_size, "Contact for quote")


def format_service_address(user: dict) -> str:
    """Format user address for service bookings."""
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


async def get_app_config() -> dict:
    """Get app configuration from database with defaults."""
    config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    if not config:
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
    """Check if phone is admin phone (from database config)."""
    config = await get_app_config()
    return phone == config.get("admin_phone", "9221802706")


async def log_audit(entity_type: str, entity_id: str, action: str, user_id: str, details: dict = None):
    """Log an audit trail entry."""
    await db.audit_logs.insert_one({
        "entity_type": entity_type,
        "entity_id": entity_id,
        "action": action,
        "user_id": user_id,
        "details": details or {},
        "created_at": datetime.now(timezone.utc).isoformat()
    })
