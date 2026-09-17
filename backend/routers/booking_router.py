"""
Booking Router - CRUD, availability, slots, reschedule
=======================================================

TENANT SECURITY APPLIED:
- All booking operations are shop-scoped
- CREATE derives shop_id from authorized context (never trusts frontend)
- READ/UPDATE/DELETE filter by authorized shop_id
- Tank ownership validated (customer-owned, not shop-owned)
- Same tank can be used at multiple shops
- Cross-shop access blocked with non-leaky 404 responses
"""
from fastapi import APIRouter, HTTPException, Depends, Request, Header
from database import db
from auth import get_current_user, get_admin_user, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN
from shop_context import (
    get_shop_context, get_admin_shop_context, get_staff_shop_context,
    get_optional_shop_context, validate_customer_tank, validate_and_get_shop_resource,
    get_shop_scoped_list, LEGACY_SHOP_ID, add_shop_filter
)
from websocket_manager import broadcast_booking_update
from services.helpers import (
    lock_slot, release_slot, check_slot_available, validate_user_address,
    get_dynamic_price_range, format_service_address, get_app_config
)
from routers.shop_config_router import get_shop_reschedule_settings
from models.schemas import (
    BookingCreate, BookingCreateWithExtras, BookingResponse,
    BookingStatusUpdate, FinalPriceUpdate, UserRescheduleRequest
)
from datetime import datetime, timezone
from typing import List, Optional
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["bookings"])

DEFAULT_TIME_SLOTS = ["09:00 AM", "10:00 AM", "11:00 AM", "12:00 PM", "02:00 PM", "03:00 PM", "04:00 PM", "05:00 PM"]
ALL_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def get_default_day_slots():
    return {day: DEFAULT_TIME_SLOTS.copy() for day in ALL_DAYS}


async def get_slot_settings(shop_id: str = None):
    """
    Get slot settings, optionally scoped to a shop.
    
    Priority:
    1. Shop-specific slots (if shop_id provided and exists)
    2. Global slots (no shop_id field) as fallback
    
    The global fallback is temporary for migration.
    Shop-specific slots ALWAYS take priority when available.
    """
    if shop_id:
        # Try shop-specific settings first
        settings = await db.settings.find_one(
            {"type": "slots", "shop_id": shop_id}, {"_id": 0}
        )
        if settings:
            return _normalize_slot_settings(settings)
    
    # Fall back to global settings (no shop_id or shop_id is null/missing)
    # Exclude shop-specific documents to get true global fallback
    settings = await db.settings.find_one(
        {"type": "slots", "shop_id": {"$exists": False}}, 
        {"_id": 0}
    )
    if not settings:
        # Also try documents where shop_id is explicitly null
        settings = await db.settings.find_one(
            {"type": "slots", "shop_id": None}, 
            {"_id": 0}
        )
    return _normalize_slot_settings(settings)


def _normalize_slot_settings(settings):
    """Normalize slot settings with defaults."""
    if not settings:
        return {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "day_slots": get_default_day_slots(),
            "disabled_dates": []
        }
    if "time_slots" in settings and "day_slots" not in settings:
        settings["day_slots"] = {day: settings["time_slots"] for day in ALL_DAYS}
    if "day_slots" not in settings:
        settings["day_slots"] = get_default_day_slots()
    return settings


async def check_reschedule_restriction(booking_date: str, booking_time: str, shop_id: str = None) -> tuple:
    """
    Check if reschedule is allowed based on time restriction.
    
    Uses shop-specific settings if shop_id provided, falls back to global.
    """
    if shop_id:
        # Use shop-specific settings
        settings = await get_shop_reschedule_settings(shop_id)
        if not settings.get("enabled", False):
            return True, ""
        restriction_hours = settings.get("hours", 24)
    else:
        # Fallback to global app_config
        config = await get_app_config()
        if not config.get("reschedule_restriction_enabled", False):
            return True, ""
        restriction_hours = config.get("reschedule_restriction_hours", 24)
    
    try:
        from datetime import datetime as dt
        booking_dt = dt.strptime(f"{booking_date} {booking_time}", "%Y-%m-%d %I:%M %p")
        hours_until = (booking_dt - dt.now()).total_seconds() / 3600
        if hours_until < restriction_hours:
            return False, f"Cannot reschedule within {restriction_hours} hours of the booking time."
    except Exception as e:
        logger.error(f"Reschedule restriction check error: {e}")
    return True, ""


# ============== CUSTOMER BOOKING (SHOP-SCOPED) ==============

@router.post("/bookings")
async def create_booking(
    booking: BookingCreate,
    request: Request,
    shop_context: dict = Depends(get_shop_context)
):
    """
    Create a new booking - REQUIRES AUTHORIZED SHOP CONTEXT.
    
    Security:
    - shop_id derived from authorized context (never from frontend)
    - Tank ownership validated if tank_id provided
    - Slot locking is shop-scoped
    """
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]  # From authorized context
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before booking.")

    # Validate tank if provided - tank belongs to CUSTOMER, not shop
    tank_id = getattr(booking, 'tank_id', None)
    tank_name = None
    if tank_id:
        tank = await validate_customer_tank(tank_id, user_id)
        tank_name = tank.get("name")

    booking_id = str(uuid.uuid4())
    
    # Shop-scoped slot locking
    if not await lock_slot(booking.date, booking.time_slot, booking_id, shop_id):
        if not await check_slot_available(booking.date, booking.time_slot, shop_id=shop_id):
            raise HTTPException(
                status_code=409,
                detail="This slot is no longer available. Please select another time."
            )

    price_range = await get_dynamic_price_range(booking.service_type, booking.tank_size)
    service_address = format_service_address(user)
    now = datetime.now(timezone.utc).isoformat()
    
    # Get service for snapshot (shop-scoped)
    service = await db.services.find_one(
        {"service_key": booking.service_type, "shop_id": shop_id, "is_active": True},
        {"_id": 0, "name": 1}
    )
    # Fallback to any active service if not shop-scoped yet
    if not service:
        service = await db.services.find_one(
            {"service_key": booking.service_type, "is_active": True},
            {"_id": 0, "name": 1}
        )
    service_name = service.get("name", booking.service_type) if service else booking.service_type
    
    booking_doc = {
        "id": booking_id,
        "shop_id": shop_id,  # TENANT ISOLATION - from authorized context
        "user_id": user_id,
        "user_name": user["name"],
        "user_phone": user["phone"],
        "service_address": service_address,
        "service_type": booking.service_type,
        "tank_size": booking.tank_size,
        "tank_id": tank_id,  # Customer's tank (optional for legacy)
        "date": booking.date,
        "time_slot": booking.time_slot,
        "notes": booking.notes or "",
        "status": "requested",
        "price_range": price_range,
        "extra_charges": [],
        "estimated_total": price_range,
        "final_price": None,
        # Snapshot fields for historical integrity
        "snapshot_service_name": service_name,
        "snapshot_customer_name": user["name"],
        "snapshot_customer_phone": user["phone"],
        "snapshot_address": service_address,
        "snapshot_tank_name": tank_name,
        "created_at": now,
        "updated_at": now
    }
    await db.bookings.insert_one(booking_doc)
    booking_doc.pop("_id", None)
    await broadcast_booking_update("created", booking_doc)
    return booking_doc


@router.post("/bookings/with-extras")
async def create_booking_with_extras(
    booking: BookingCreateWithExtras,
    request: Request,
    shop_context: dict = Depends(get_shop_context)
):
    """Create booking with extra charges - REQUIRES AUTHORIZED SHOP CONTEXT."""
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before booking.")

    tank_id = getattr(booking, 'tank_id', None)
    tank_name = None
    if tank_id:
        tank = await validate_customer_tank(tank_id, user_id)
        tank_name = tank.get("name")

    booking_id = str(uuid.uuid4())
    if not await lock_slot(booking.date, booking.time_slot, booking_id, shop_id):
        if not await check_slot_available(booking.date, booking.time_slot, shop_id=shop_id):
            raise HTTPException(status_code=409, detail="This slot is no longer available.")

    price_range = await get_dynamic_price_range(booking.service_type, booking.tank_size)
    service_address = format_service_address(user)

    # Shop-scoped extra charges
    extra_charges_list = []
    extras_total = 0
    if booking.extra_charges:
        charges = await db.extra_charges.find(
            {"id": {"$in": booking.extra_charges}, "shop_id": shop_id, "is_active": True},
            {"_id": 0}
        ).to_list(20)
        # Fallback for non-scoped charges
        if not charges:
            charges = await db.extra_charges.find(
                {"id": {"$in": booking.extra_charges}, "is_active": True},
                {"_id": 0}
            ).to_list(20)
        extra_charges_list = [{"id": c["id"], "name": c["name"], "price": c["price"]} for c in charges]
        extras_total = sum(c["price"] for c in charges)

    # Shop-scoped service lookup
    service = await db.services.find_one(
        {"service_key": booking.service_type, "shop_id": shop_id, "is_active": True},
        {"_id": 0}
    )
    if not service:
        service = await db.services.find_one(
            {"service_key": booking.service_type, "is_active": True},
            {"_id": 0}
        )
    
    service_name = booking.service_type
    if service:
        service_name = service.get("name", booking.service_type)
        pricing = service.get("pricing", {})
        base_min = pricing.get(f"{booking.tank_size}_min", 0)
        base_max = pricing.get(f"{booking.tank_size}_max", 0)
        estimated_total = f"₹{base_min + extras_total:,} - ₹{base_max + extras_total:,}"
    else:
        estimated_total = price_range

    now = datetime.now(timezone.utc).isoformat()
    booking_doc = {
        "id": booking_id,
        "shop_id": shop_id,  # TENANT ISOLATION
        "user_id": user_id,
        "user_name": user["name"],
        "user_phone": user["phone"],
        "service_address": service_address,
        "service_type": booking.service_type,
        "tank_size": booking.tank_size,
        "tank_id": tank_id,
        "date": booking.date,
        "time_slot": booking.time_slot,
        "notes": booking.notes or "",
        "status": "requested",
        "price_range": price_range,
        "extra_charges": extra_charges_list,
        "estimated_total": estimated_total,
        "final_price": None,
        "snapshot_service_name": service_name,
        "snapshot_customer_name": user["name"],
        "snapshot_customer_phone": user["phone"],
        "snapshot_address": service_address,
        "snapshot_tank_name": tank_name,
        "created_at": now,
        "updated_at": now
    }
    await db.bookings.insert_one(booking_doc)
    booking_doc.pop("_id", None)
    await broadcast_booking_update("created", booking_doc)
    return booking_doc


@router.get("/bookings")
async def get_user_bookings(
    request: Request,
    shop_context: dict = Depends(get_optional_shop_context),
    current_user: dict = Depends(get_current_user)
):
    """
    Get customer's bookings.
    
    If X-Shop-Id provided: returns only that shop's bookings (validated)
    Otherwise: returns bookings from all connected shops (excluding Legacy)
    """
    user_id = current_user["user_id"]
    
    if shop_context:
        # Shop context provided and validated - return that shop's bookings
        shop_id = shop_context["shop_id"]
        bookings = await db.bookings.find(
            {"user_id": user_id, "shop_id": shop_id},
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
    else:
        # No shop context - return bookings from all connected shops
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "connected_shops": 1})
        connected_shops = user.get("connected_shops", []) if user else []
        
        # Build query - exclude Legacy shop
        query = {"user_id": user_id, "shop_id": {"$ne": LEGACY_SHOP_ID}}
        if connected_shops:
            # Only from connected shops
            query["shop_id"] = {"$in": connected_shops}
        
        bookings = await db.bookings.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    
    return bookings


@router.patch("/bookings/{booking_id}/reschedule")
async def user_reschedule_booking(
    booking_id: str,
    reschedule: UserRescheduleRequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Reschedule a booking - customer can only reschedule their own bookings.
    
    Security:
    - Validates booking ownership (user_id match)
    - Slot locking is shop-scoped
    """
    user_id = current_user["user_id"]
    
    # Find the booking - must belong to this user
    booking = await db.bookings.find_one(
        {"id": booking_id, "user_id": user_id},
        {"_id": 0}
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if booking["status"] not in ["requested", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot reschedule confirmed or completed bookings")

    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before rescheduling.")

    can_reschedule, msg = await check_reschedule_restriction(booking["date"], booking["time_slot"], booking.get("shop_id"))
    if not can_reschedule:
        raise HTTPException(status_code=400, detail=msg)

    shop_id = booking.get("shop_id")
    old_date, old_time = booking["date"], booking["time_slot"]
    
    # Shop-scoped slot operations
    if not await lock_slot(reschedule.new_date, reschedule.new_time, booking_id, shop_id):
        if not await check_slot_available(reschedule.new_date, reschedule.new_time, booking_id, shop_id):
            raise HTTPException(status_code=409, detail="This slot is no longer available.")
    await release_slot(old_date, old_time, shop_id)

    result = await db.bookings.find_one_and_update(
        {"id": booking_id, "user_id": user_id},  # Double-check ownership
        {"$set": {
            "date": reschedule.new_date,
            "time_slot": reschedule.new_time,
            "status": "rescheduled",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    if result:
        result.pop("_id", None)
        await broadcast_booking_update("rescheduled", result)
    return result


@router.patch("/bookings/{booking_id}/cancel")
async def user_cancel_booking(
    booking_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Cancel a booking - customer can only cancel their own bookings."""
    user_id = current_user["user_id"]
    
    booking = await db.bookings.find_one(
        {"id": booking_id, "user_id": user_id},
        {"_id": 0}
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if booking["status"] not in ["requested", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot cancel confirmed or completed bookings")

    shop_id = booking.get("shop_id")
    await release_slot(booking["date"], booking["time_slot"], shop_id)
    
    result = await db.bookings.find_one_and_update(
        {"id": booking_id, "user_id": user_id},
        {"$set": {"status": "cancelled", "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if result:
        result.pop("_id", None)
        await broadcast_booking_update("cancelled", result)
    return result


# ============== ADMIN BOOKING (SHOP-SCOPED) ==============

@router.get("/admin/bookings")
async def get_all_bookings(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Get all bookings for the admin's authorized shop.
    
    TENANT ISOLATION: Only returns bookings for the authorized shop.
    Super admin with shop context sees that specific shop's bookings.
    """
    shop_id = shop_context["shop_id"]
    
    bookings = await db.bookings.find(
        {"shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    ).sort("created_at", -1).to_list(500)
    
    return bookings


@router.patch("/admin/bookings/{booking_id}")
async def update_booking_status(
    booking_id: str,
    update: BookingStatusUpdate,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Update booking status - ENFORCES SHOP ISOLATION.
    
    Can only update bookings belonging to the authorized shop.
    """
    shop_id = shop_context["shop_id"]
    
    # Verify booking belongs to this shop
    booking = await db.bookings.find_one(
        {"id": booking_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    update_data = {
        "status": update.status,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    if update.reschedule_date and update.reschedule_time:
        if not await lock_slot(update.reschedule_date, update.reschedule_time, booking_id, shop_id):
            if not await check_slot_available(update.reschedule_date, update.reschedule_time, booking_id, shop_id):
                raise HTTPException(status_code=409, detail="This slot is no longer available.")
        await release_slot(booking["date"], booking["time_slot"], shop_id)
        update_data["date"] = update.reschedule_date
        update_data["time_slot"] = update.reschedule_time

    if update.status in ["cancelled", "rejected", "completed"]:
        await release_slot(booking["date"], booking["time_slot"], shop_id)

    result = await db.bookings.find_one_and_update(
        {"id": booking_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": update_data},
        return_document=True
    )
    if result:
        result.pop("_id", None)
        await broadcast_booking_update("status_changed", result)
    return result


@router.patch("/admin/bookings/{booking_id}/final-price")
async def set_final_price(
    booking_id: str,
    price_update: FinalPriceUpdate,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Set final price - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    result = await db.bookings.find_one_and_update(
        {"id": booking_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": {
            "final_price": price_update.final_price,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Booking not found")
    result.pop("_id", None)
    return result


# ============== AVAILABILITY & SLOTS (SHOP-SCOPED) ==============

@router.get("/availability")
async def get_availability(
    date: str,
    request: Request,
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """
    Get availability for a date - shop-scoped if X-Shop-Id provided.
    
    Note: This is a public/semi-public endpoint for checking slot availability.
    If X-Shop-Id is provided, returns availability for that shop.
    If not provided, returns general availability.
    """
    from datetime import datetime as dt
    
    shop_id = x_shop_id
    slot_settings = await get_slot_settings(shop_id)
    
    try:
        date_obj = dt.strptime(date, "%Y-%m-%d")
        day_name = date_obj.strftime("%A")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")
    
    if day_name not in slot_settings.get("working_days", []):
        return {"date": date, "available_slots": [], "day_off": True, "reason": "non_working_day"}
    
    if date in slot_settings.get("disabled_dates", []):
        return {"date": date, "available_slots": [], "day_off": True, "reason": "blocked_date"}
    
    day_slots = slot_settings.get("day_slots", {}).get(day_name, DEFAULT_TIME_SLOTS)
    
    # Get booked slots - shop-scoped if shop_id provided
    query = {"date": date, "status": {"$nin": ["cancelled", "completed", "rejected"]}}
    if shop_id:
        query["shop_id"] = shop_id
    
    booked = await db.bookings.find(query, {"time_slot": 1, "_id": 0}).to_list(100)
    booked_slots = {b["time_slot"] for b in booked}
    
    # Check slot_locks - shop-scoped
    lock_query = {"date": date}
    if shop_id:
        lock_query["shop_id"] = shop_id
    locked = await db.slot_locks.find(lock_query, {"time_slot": 1, "_id": 0}).to_list(100)
    locked_slots = {l["time_slot"] for l in locked}
    
    available = [s for s in day_slots if s not in booked_slots and s not in locked_slots]
    
    return {"date": date, "available_slots": available, "day_off": False, "day": day_name}


@router.get("/slot-settings")
async def get_slot_settings_public(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """Get slot settings - optionally shop-scoped."""
    settings = await get_slot_settings(x_shop_id)
    return {
        "working_days": settings.get("working_days", []),
        "disabled_dates": settings.get("disabled_dates", []),
        "day_slots": settings.get("day_slots", get_default_day_slots())
    }


@router.get("/admin/slots")
async def get_slot_settings_admin(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get slot settings for admin's shop."""
    shop_id = shop_context["shop_id"]
    return await get_slot_settings(shop_id)


@router.put("/admin/slots")
async def update_slot_settings(
    settings: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update slot settings for admin's shop."""
    shop_id = shop_context["shop_id"]
    
    settings_doc = {
        "type": "slots",
        "shop_id": shop_id,  # TENANT ISOLATION
        "working_days": settings.get("working_days", []),
        "day_slots": settings.get("day_slots", {}),
        "disabled_dates": settings.get("disabled_dates", []),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.settings.update_one(
        {"type": "slots", "shop_id": shop_id},
        {"$set": settings_doc},
        upsert=True
    )
    return settings_doc


# ============== CUSTOMER DASHBOARD ==============

@router.get("/my-dashboard")
async def get_customer_dashboard(
    request: Request,
    shop_context: dict = Depends(get_optional_shop_context),
    current_user: dict = Depends(get_current_user)
):
    """
    Get customer dashboard data.
    
    If X-Shop-Id provided: returns data for that shop only
    Otherwise: returns data from connected shops
    """
    user_id = current_user["user_id"]
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    
    if shop_context:
        # Shop-scoped dashboard
        shop_id = shop_context["shop_id"]
        bookings = await db.bookings.find(
            {"user_id": user_id, "shop_id": shop_id},
            {"_id": 0}
        ).sort("date", -1).to_list(100)
        
        orders = await db.product_orders.find(
            {"user_id": user_id, "shop_id": shop_id},
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
        
        amc_plans = []
        if user:
            amc_plans = await db.amc_plans.find(
                {"customer_phone": user["phone"], "shop_id": shop_id},
                {"_id": 0}
            ).to_list(50)
    else:
        # All connected shops (exclude Legacy)
        bookings = await db.bookings.find(
            {"user_id": user_id, "shop_id": {"$ne": LEGACY_SHOP_ID}},
            {"_id": 0}
        ).sort("date", -1).to_list(100)
        
        orders = await db.product_orders.find(
            {"user_id": user_id, "shop_id": {"$ne": LEGACY_SHOP_ID}},
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
        
        amc_plans = []
        if user:
            amc_plans = await db.amc_plans.find(
                {"customer_phone": user["phone"], "shop_id": {"$ne": LEGACY_SHOP_ID}},
                {"_id": 0}
            ).to_list(50)
    
    return {"user": user, "bookings": bookings, "orders": orders, "amc_plans": amc_plans}


# ============== STAFF ENDPOINTS ==============

@router.get("/staff/assigned-bookings")
async def get_staff_assigned_bookings(
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Get bookings assigned to the current staff member for their authorized shop.
    
    TENANT ISOLATION: Staff can only see work from their authorized shop.
    """
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    # Get work items assigned to this staff in this shop
    work_items = await db.work_items.find(
        {
            "staff_assignments.staff_id": user_id,
            "shop_id": shop_id  # TENANT FILTER
        },
        {"booking_ids": 1, "_id": 0}
    ).to_list(100)
    
    booking_ids = []
    for wi in work_items:
        booking_ids.extend(wi.get("booking_ids", []))
    
    if not booking_ids:
        # Fallback: check assigned_staff_id field
        bookings = await db.bookings.find(
            {
                "assigned_staff_id": user_id,
                "shop_id": shop_id  # TENANT FILTER
            },
            {"_id": 0}
        ).sort("date", 1).to_list(100)
        return bookings
    
    bookings = await db.bookings.find(
        {
            "id": {"$in": booking_ids},
            "shop_id": shop_id  # TENANT FILTER
        },
        {"_id": 0}
    ).sort("date", 1).to_list(100)
    
    return bookings
