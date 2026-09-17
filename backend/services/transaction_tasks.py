from datetime import datetime, timezone, timedelta
import uuid
from database import db

AMC_LEAD_DAYS = 7


async def ensure_due_amc_tasks(shop_id, today):
    """AMC visits become Shop Work 7 days before the visit date."""
    horizon = (datetime.fromisoformat(today) + timedelta(days=AMC_LEAD_DAYS)).date().isoformat()
    visits = await db.bookings.find({"shop_id": shop_id, "is_amc": True, "status": {"$nin": ["cancelled", "completed"]},
        "date": {"$gte": today, "$lte": horizon}}, {"_id": 0}).to_list(200)
    for visit in visits:
        await ensure_booking_task(visit)


async def reset_task_for_reschedule(booking, actor_id, new_date, new_time):
    """Rescheduling frees the staff assignment so availability is re-verified. Blocked once work started."""
    item = await db.work_items.find_one({"shop_id": booking["shop_id"], "$or": [{"booking_ids": booking["id"]}, {"amc_visit_ids": booking["id"]}]}, {"_id": 0})
    if not item:
        return None
    if item.get("status") == "in_progress":
        return "in_progress"
    now = datetime.now(timezone.utc).isoformat()
    event = {"action": "rescheduled", "status": "pending_assignment", "from_date": item.get("schedule_date"),
        "to_date": new_date, "time_slot": new_time, "user_id": actor_id, "timestamp": now}
    await db.work_items.update_one({"id": item["id"]}, {"$set": {"schedule_date": new_date, "time_slot": new_time,
        "status": "pending_assignment", "staff_assignments": [], "primary_staff_id": None, "updated_at": now},
        "$push": {"activity_log": event, "staff_assignment_history": event}, "$inc": {"version": 1}})
    return item["id"]


async def ensure_booking_task(booking):
    existing = await db.work_items.find_one({"shop_id": booking["shop_id"], "$or": [{"booking_ids": booking["id"]}, {"amc_visit_ids": booking["id"]}]}, {"_id": 0, "id": 1})
    if existing:
        return existing
    identifier = str(uuid.uuid5(uuid.NAMESPACE_URL, "matsya:booking:" + booking["id"]))
    now = datetime.now(timezone.utc).isoformat()
    item = {"id": identifier, "work_item_number": "TASK-" + booking["id"][:8].upper(), "shop_id": booking["shop_id"],
        "customer_id": booking["user_id"], "customer_name": booking["user_name"], "customer_phone": booking.get("user_phone", ""),
        "tank_id": booking.get("tank_id"), "booking_ids": [] if booking.get("is_amc") else [booking["id"]],
        "amc_visit_ids": [booking["id"]] if booking.get("is_amc") else [], "order_ids": [],
        "schedule_date": booking["date"], "time_slot": booking["time_slot"], "notes": booking.get("notes", ""),
        "status": "pending_assignment", "staff_assignments": [], "activity_log": [], "staff_assignment_history": [],
        "version": 1, "is_archived": False, "created_at": now, "updated_at": now}
    await db.work_items.update_one({"id": identifier}, {"$setOnInsert": item}, upsert=True)
    return item


async def sync_task_bookings(item, status, actor_id):
    now = datetime.now(timezone.utc).isoformat()
    for bid in item.get("booking_ids", []) + item.get("amc_visit_ids", []):
        booking = await db.bookings.find_one({"id": bid, "shop_id": item["shop_id"], "user_id": item["customer_id"]}, {"_id": 0, "status": 1})
        if booking and booking.get("status") != "cancelled":
            await db.bookings.update_one({"id": bid, "shop_id": item["shop_id"], "status": booking.get("status")}, {
                "$set": {"status": status, "updated_at": now},
                "$push": {"status_history": {"old_status": booking.get("status"), "new_status": status, "changed_by": actor_id, "timestamp": now}}})