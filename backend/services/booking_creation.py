"""Create one shop/customer/tank booking using current shop pricing, never global fallbacks."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import uuid
from fastapi import HTTPException
from database import db
from shop_context import validate_customer_tank
from services.helpers import validate_user_address, format_service_address, lock_slot, release_slot


async def create_booking_record(booking, context):
    from routers.booking_router import get_slot_settings
    sid, uid = context["shop_id"], context["user_id"]
    user = await db.users.find_one({"id": uid}, {"_id": 0})
    if not user or not await validate_user_address(user):
        raise HTTPException(400, detail="Please set your service address before booking.")
    tank = await validate_customer_tank(booking.tank_id, uid)
    service = await db.services.find_one({"shop_id": sid, "service_key": booking.service_type, "is_active": True}, {"_id": 0})
    if not service:
        raise HTTPException(400, detail="This service is not available in the selected shop")
    try:
        local = datetime.strptime(f"{booking.date} {booking.time_slot}", "%Y-%m-%d %I:%M %p").replace(tzinfo=ZoneInfo(context["shop"]["timezone"]))
    except (ValueError, KeyError):
        raise HTTPException(400, detail="Invalid date, slot or shop timezone")
    if local <= datetime.now(timezone.utc):
        raise HTTPException(400, detail="Choose a future booking slot")
    slots = await get_slot_settings(sid)
    day = local.strftime("%A")
    blocked = slots.get("disabled_dates", [])
    if day not in slots.get("working_days", []) or booking.date in blocked or booking.time_slot not in slots.get("day_slots", {}).get(day, []):
        raise HTTPException(400, detail="This date or time slot is not available")
    extras = list(dict.fromkeys(getattr(booking, "extra_charges", []) or []))
    charges = await db.extra_charges.find({"id": {"$in": extras}, "shop_id": sid, "is_active": True}, {"_id": 0}).to_list(100)
    if len(charges) != len(extras):
        raise HTTPException(400, detail="An extra charge is unavailable in this shop")
    if service.get("price") is not None:
        minimum = maximum = service["price"]
    else:
        if booking.tank_size not in ["small", "medium", "large"]:
            raise HTTPException(400, detail="Select a valid tank size")
        pricing = service.get("pricing", {})
        minimum, maximum = pricing.get(booking.tank_size + "_min", 0), pricing.get(booking.tank_size + "_max", 0)
    extra_total = sum(c["price"] for c in charges)
    now = datetime.now(timezone.utc).isoformat()
    record = {
        "id": str(uuid.uuid4()), "shop_id": sid, "user_id": uid, "user_name": user["name"], "user_phone": user["phone"],
        "service_address": format_service_address(user), "service_type": booking.service_type,
        "tank_size": booking.tank_size, "tank_id": tank["id"], "date": booking.date, "time_slot": booking.time_slot,
        "notes": booking.notes or "", "status": "requested", "price_range": f"₹{minimum:,} - ₹{maximum:,}",
        "extra_charges": [{"id": c["id"], "name": c["name"], "price": c["price"]} for c in charges],
        "estimated_total": f"₹{minimum + extra_total:,} - ₹{maximum + extra_total:,}", "final_price": None,
        "snapshot_service_name": service["name"], "snapshot_customer_name": user["name"], "snapshot_customer_phone": user["phone"],
        "snapshot_address": format_service_address(user), "snapshot_tank_name": tank["name"], "created_at": now, "updated_at": now
    }
    if not await lock_slot(booking.date, booking.time_slot, record["id"], sid):
        raise HTTPException(409, detail="This slot is no longer available")
    try:
        await db.bookings.insert_one(record.copy())
    except Exception:
        await release_slot(booking.date, booking.time_slot, sid)
        raise
    # Only creates unassigned work; staff selection is exclusively an owner action.
    from services.transaction_tasks import ensure_booking_task
    await ensure_booking_task(record)
    return record