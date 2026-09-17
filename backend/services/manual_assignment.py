"""Owner-driven single-primary assignment; old assignments remain in audit history."""
from datetime import datetime, timezone
from fastapi import HTTPException
from database import db


async def assign_primary(work_item_id, staff_id, context, expected_version=None):
    sid, uid = context["shop_id"], context["user_id"]
    item = await db.work_items.find_one({"id": work_item_id, "shop_id": sid}, {"_id": 0})
    if not item:
        raise HTTPException(404, detail="Task not found")
    if item.get("is_archived") or item.get("status") in ["completed", "closed", "cancelled"]:
        raise HTTPException(400, detail="This task cannot be reassigned")
    membership = await db.shop_staff.find_one({"shop_id": sid, "staff_id": staff_id, "status": "active"}, {"_id": 0, "id": 1})
    staff = await db.users.find_one({"id": staff_id}, {"_id": 0, "name": 1, "phone": 1})
    if not membership or not staff:
        raise HTTPException(400, detail="Select active staff from this shop")
    version = item.get("version", 1)
    if expected_version is not None and expected_version != version:
        raise HTTPException(409, detail="Task changed. Refresh before assigning.")
    old = item.get("staff_assignments", [])
    if len(old) == 1 and old[0]["staff_id"] == staff_id and item.get("status") != "not_completed":
        return item
    now = datetime.now(timezone.utc).isoformat()
    assignment = {"staff_id": staff_id, "staff_name": staff["name"], "staff_phone": staff.get("phone", ""), "role": "primary", "status": "assigned", "assigned_at": now, "assigned_by": uid}
    event = {"action": "reassigned" if old else "assigned", "timestamp": now, "user_id": uid, "user_role": context["user_role_in_shop"], "old_value": old, "new_value": assignment}
    query = {"id": work_item_id, "shop_id": sid, "version": item.get("version")}
    result = await db.work_items.find_one_and_update(query, {
        "$set": {"staff_assignments": [assignment], "primary_staff_id": staff_id, "status": "assigned", "updated_at": now},
        "$push": {"activity_log": event, "staff_assignment_history": event}, "$inc": {"version": 1}
    }, projection={"_id": 0}, return_document=True)
    if not result:
        raise HTTPException(409, detail="Task changed. Refresh before assigning.")
    from services.transaction_tasks import sync_task_bookings
    await sync_task_bookings(result, "assigned", uid)
    return result