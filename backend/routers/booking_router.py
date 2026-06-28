"""Booking router - CRUD, availability, slots, reschedule."""
from fastapi import APIRouter, HTTPException, Depends
from database import db
from auth import get_current_user, get_admin_user
from websocket_manager import broadcast_booking_update
from services.helpers import (
    lock_slot, release_slot, check_slot_available, validate_user_address,
    get_dynamic_price_range, format_service_address, get_app_config
)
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


async def get_slot_settings():
    settings = await db.settings.find_one({"type": "slots"}, {"_id": 0})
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


async def check_reschedule_restriction(booking_date: str, booking_time: str) -> tuple:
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


# ============== CUSTOMER BOOKING ==============
@router.post("/bookings")
async def create_booking(booking: BookingCreate, current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before booking.")

    booking_id = str(uuid.uuid4())
    if not await lock_slot(booking.date, booking.time_slot, booking_id):
        if not await check_slot_available(booking.date, booking.time_slot):
            raise HTTPException(status_code=409, detail="This slot is no longer available. Please select another time.")

    price_range = await get_dynamic_price_range(booking.service_type, booking.tank_size)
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
    booking_doc.pop("_id", None)
    await broadcast_booking_update("created", booking_doc)
    return booking_doc


@router.post("/bookings/with-extras")
async def create_booking_with_extras(booking: BookingCreateWithExtras, current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before booking.")

    booking_id = str(uuid.uuid4())
    if not await lock_slot(booking.date, booking.time_slot, booking_id):
        if not await check_slot_available(booking.date, booking.time_slot):
            raise HTTPException(status_code=409, detail="This slot is no longer available. Please select another time.")

    price_range = await get_dynamic_price_range(booking.service_type, booking.tank_size)
    service_address = format_service_address(user)

    extra_charges_list = []
    extras_total = 0
    if booking.extra_charges:
        charges = await db.extra_charges.find(
            {"id": {"$in": booking.extra_charges}, "is_active": True}, {"_id": 0}
        ).to_list(20)
        extra_charges_list = [{"id": c["id"], "name": c["name"], "price": c["price"]} for c in charges]
        extras_total = sum(c["price"] for c in charges)

    service = await db.services.find_one({"service_key": booking.service_type, "is_active": True}, {"_id": 0})
    if service:
        pricing = service["pricing"]
        base_min = pricing.get(f"{booking.tank_size}_min", 0)
        base_max = pricing.get(f"{booking.tank_size}_max", 0)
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
    booking_doc.pop("_id", None)
    await broadcast_booking_update("created", booking_doc)
    return booking_doc


@router.get("/bookings")
async def get_user_bookings(current_user: dict = Depends(get_current_user)):
    bookings = await db.bookings.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return bookings


@router.patch("/bookings/{booking_id}/reschedule")
async def user_reschedule_booking(booking_id: str, reschedule: UserRescheduleRequest, current_user: dict = Depends(get_current_user)):
    booking = await db.bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized to modify this booking")
    if booking["status"] not in ["requested", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot reschedule confirmed or completed bookings")

    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not await validate_user_address(user):
        raise HTTPException(status_code=400, detail="Please set your service address before rescheduling.")

    can_reschedule, msg = await check_reschedule_restriction(booking["date"], booking["time_slot"])
    if not can_reschedule:
        raise HTTPException(status_code=400, detail=msg)

    old_date, old_time = booking["date"], booking["time_slot"]
    if not await lock_slot(reschedule.new_date, reschedule.new_time, booking_id):
        if not await check_slot_available(reschedule.new_date, reschedule.new_time, booking_id):
            raise HTTPException(status_code=409, detail="This slot is no longer available.")
    await release_slot(old_date, old_time)

    result = await db.bookings.find_one_and_update(
        {"id": booking_id},
        {"$set": {"date": reschedule.new_date, "time_slot": reschedule.new_time, "status": "rescheduled", "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    result.pop("_id", None)
    await broadcast_booking_update("rescheduled", result)
    return result


@router.patch("/bookings/{booking_id}/cancel")
async def user_cancel_booking(booking_id: str, current_user: dict = Depends(get_current_user)):
    booking = await db.bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized to modify this booking")
    if booking["status"] not in ["requested", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot cancel confirmed or completed bookings")

    await release_slot(booking["date"], booking["time_slot"])
    result = await db.bookings.find_one_and_update(
        {"id": booking_id},
        {"$set": {"status": "cancelled", "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    result.pop("_id", None)
    await broadcast_booking_update("cancelled", result)
    return result


# ============== ADMIN BOOKING ==============
@router.get("/admin/bookings")
async def get_all_bookings(current_user: dict = Depends(get_admin_user)):
    bookings = await db.bookings.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return bookings


@router.patch("/admin/bookings/{booking_id}")
async def update_booking_status(booking_id: str, update: BookingStatusUpdate, current_user: dict = Depends(get_admin_user)):
    booking = await db.bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    update_data = {"status": update.status, "updated_at": datetime.now(timezone.utc).isoformat()}

    if update.reschedule_date and update.reschedule_time:
        if not await lock_slot(update.reschedule_date, update.reschedule_time, booking_id):
            if not await check_slot_available(update.reschedule_date, update.reschedule_time, booking_id):
                raise HTTPException(status_code=409, detail="This slot is no longer available.")
        await release_slot(booking["date"], booking["time_slot"])
        update_data["date"] = update.reschedule_date
        update_data["time_slot"] = update.reschedule_time

    if update.status in ["cancelled", "rejected", "completed"]:
        await release_slot(booking["date"], booking["time_slot"])

    result = await db.bookings.find_one_and_update(
        {"id": booking_id}, {"$set": update_data}, return_document=True
    )
    result.pop("_id", None)
    await broadcast_booking_update("status_changed", result)
    return result


@router.patch("/admin/bookings/{booking_id}/final-price")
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


# ============== AVAILABILITY & SLOTS ==============
@router.get("/availability")
async def get_availability(date: str):
    from datetime import datetime as dt
    slot_settings = await get_slot_settings()
    try:
        date_obj = dt.strptime(date, "%Y-%m-%d")
        day_name = date_obj.strftime("%A")
        if day_name not in slot_settings.get("working_days", []):
            return {"date": date, "available_slots": [], "day_off": True, "reason": "non_working_day"}
        if date in slot_settings.get("disabled_dates", []):
            return {"date": date, "available_slots": [], "day_off": True, "reason": "blocked_date"}
    except Exception:
        return {"date": date, "available_slots": [], "day_off": True, "reason": "invalid_date"}

    booked = await db.bookings.find(
        {"date": date, "status": {"$in": ["requested", "confirmed"]}},
        {"_id": 0, "time_slot": 1}
    ).to_list(100)
    booked_slots = [b["time_slot"] for b in booked]
    
    day_slots = slot_settings.get("day_slots", {})
    all_slots = day_slots.get(day_name, DEFAULT_TIME_SLOTS)
    available = [s for s in all_slots if s not in booked_slots]
    return {"date": date, "available_slots": available, "day_off": False, "day": day_name}


@router.get("/slot-settings")
async def get_slot_settings_public():
    settings = await get_slot_settings()
    return {
        "working_days": settings.get("working_days", []),
        "disabled_dates": settings.get("disabled_dates", []),
        "day_slots": settings.get("day_slots", get_default_day_slots())
    }


@router.get("/admin/slots")
async def get_slot_settings_admin(current_user: dict = Depends(get_admin_user)):
    return await get_slot_settings()


@router.put("/admin/slots")
async def update_slot_settings(settings: dict, current_user: dict = Depends(get_admin_user)):
    settings_doc = {
        "type": "slots",
        "working_days": settings.get("working_days", []),
        "day_slots": settings.get("day_slots", {}),
        "disabled_dates": settings.get("disabled_dates", []),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.settings.update_one({"type": "slots"}, {"$set": settings_doc}, upsert=True)
    return settings_doc


# ============== CUSTOMER DASHBOARD ==============
@router.get("/my-dashboard")
async def get_customer_dashboard(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    bookings = await db.bookings.find({"user_id": user_id}, {"_id": 0}).sort("date", -1).to_list(100)
    orders = await db.product_orders.find({"user_id": user_id}, {"_id": 0}).sort("created_at", -1).to_list(100)
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    amc_plans = []
    if user:
        amc_plans = await db.amc_plans.find({"customer_phone": user["phone"]}, {"_id": 0}).to_list(50)
    return {"user": user, "bookings": bookings, "orders": orders, "amc_plans": amc_plans}


# ============== STAFF ENDPOINTS ==============
@router.get("/staff/assigned-bookings")
async def get_staff_assigned_bookings(current_user: dict = Depends(get_current_user)):
    """Get bookings assigned to the current staff member."""
    from auth import get_staff_user
    # Verify user is staff
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    from auth import ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN
    user_roles = user.get("roles", [])
    if not any(role in user_roles for role in [ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]):
        raise HTTPException(status_code=403, detail="Staff access required")
    
    # Get bookings assigned to this staff member
    bookings = await db.bookings.find(
        {"assigned_staff_id": current_user["user_id"]},
        {"_id": 0}
    ).sort("date", 1).to_list(100)
    
    return bookings

