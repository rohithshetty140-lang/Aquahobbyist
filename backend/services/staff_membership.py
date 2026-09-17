"""Consent-based staff transfers; only memberships are archived, never shops or history."""
from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta
import uuid
from pymongo.errors import DuplicateKeyError
from fastapi import HTTPException
from database import db


@asynccontextmanager
async def staff_operation_lock(staff_id):
    now = datetime.now(timezone.utc)
    lease = str(uuid.uuid4())
    try:
        await db.staff_operation_locks.find_one_and_update({"_id": staff_id, "expires_at": {"$lte": now}}, {"$set": {"lease": lease, "expires_at": now + timedelta(minutes=2)}}, upsert=True)
    except DuplicateKeyError:
        raise HTTPException(409, detail="Staff membership is being updated. Please retry.")
    try:
        yield
    finally:
        await db.staff_operation_locks.delete_one({"_id": staff_id, "lease": lease})


async def archive_membership(member, actor_id, reason):
    now = member.get("left_at") if member.get("status") == "inactive" and member.get("left_at") else datetime.now(timezone.utc).isoformat()
    sid, uid = member["shop_id"], member["staff_id"]
    joined = member.get("joined_at") or member.get("created_at")
    history_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"employment:{member['id']}:{joined}"))
    await db.staff_employment_history.update_one({"id": history_id}, {"$setOnInsert": {"id": history_id, "shop_id": sid, "staff_id": uid, "joined_at": joined, "left_at": now, "reason": reason}}, upsert=True)
    await db.shop_staff.update_one({"id": member["id"]}, {"$set": {"status": "inactive", "left_at": now, "deactivated_at": now, "deactivated_by": actor_id, "deactivation_reason": reason, "updated_at": now}})
    event = {"action": "assignment_returned", "timestamp": now, "user_id": actor_id, "old_value": uid, "new_value": None, "details": reason}
    query = {"shop_id": sid, "staff_assignments.staff_id": uid, "status": {"$nin": ["completed", "closed", "cancelled"]}, "is_archived": {"$ne": True}}
    tasks = await db.work_items.find(query, {"_id": 0}).to_list(10000)
    from services.transaction_tasks import sync_task_bookings
    for task in tasks:
        saved = {**event, "old_assignments": task.get("staff_assignments", [])}
        result = await db.work_items.update_one({"id": task["id"], "staff_assignments.staff_id": uid, "version": task.get("version")}, {"$set": {"staff_assignments": [], "primary_staff_id": None, "status": "pending_assignment", "updated_at": now}, "$push": {"activity_log": saved, "staff_assignment_history": saved}, "$inc": {"version": 1}})
        if result.modified_count:
            await sync_task_bookings(task, "requested", actor_id)
    # Stop an open clock when employment ends, with an explicit server-recorded reason.
    from services.attendance_service import AttendanceService
    async for record in db.attendance.find({"shop_id": sid, "staff_id": uid}, {"_id": 0}):
        events = record.get("check_events", [])
        if events and events[-1].get("type") == "in":
            event_out = {"type": "out", "time": now, "auto": True, "reason": reason}
            minutes = AttendanceService.calculate_total_minutes(events + [event_out])
            await db.attendance.update_one({"id": record["id"], "check_events": events}, {"$push": {"check_events": event_out}, "$set": {"last_check_out": now, "total_minutes": minutes, "auto_checkout": True, "updated_at": now}})


async def notify(user_id, shop_id, title, message, kind):
    await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": user_id, "shop_id": shop_id, "title": title, "message": message, "type": kind, "read": False, "is_read": False, "created_at": datetime.now(timezone.utc).isoformat()})


async def accept_invitation(invitation_id, user):
    uid = user["user_id"]
    async with staff_operation_lock(uid):
        account = await db.users.find_one({"id": uid}, {"_id": 0})
        invitation = await db.staff_invitations.find_one({"id": invitation_id, "phone": account["phone"]}, {"_id": 0})
        if not invitation or invitation.get("status") not in ["pending", "accepting", "accepted"]:
            raise HTTPException(404, detail="Invitation unavailable")
        if invitation["status"] == "accepted":
            return account
        sid = invitation["shop_id"]
        shop = await db.shops.find_one({"id": sid, "status": "active"}, {"_id": 0})
        if not shop:
            raise HTTPException(400, detail="This shop is not active")
        now = invitation.get("started_at") or datetime.now(timezone.utc).isoformat()
        if "previous_membership_ids" in invitation:
            old_members = await db.shop_staff.find({"id": {"$in": invitation["previous_membership_ids"]}, "staff_id": uid}, {"_id": 0}).to_list(100)
        else:
            old_members = await db.shop_staff.find({"staff_id": uid, "status": "active", "shop_id": {"$ne": sid}}, {"_id": 0}).to_list(100)
        await db.staff_invitations.update_one({"id": invitation_id}, {"$set": {"status": "accepting", "accepted_by": uid, "started_at": now, "previous_membership_ids": [m["id"] for m in old_members]}})
        for member in old_members:
            await archive_membership(member, uid, "accepted_new_shop")
            old_shop = await db.shops.find_one({"id": member["shop_id"]}, {"_id": 0, "owner_id": 1})
            if old_shop:
                await notify(old_shop["owner_id"], member["shop_id"], "Staff membership ended", f"{account['name']} joined another shop. Unfinished work is back in your unassigned queue.", "staff_left")
        await db.shop_staff.update_one({"shop_id": sid, "staff_id": uid}, {"$set": {"status": "active", "role": invitation["role"], "joined_at": now, "left_at": None, "updated_at": now, "invitation_id": invitation_id}, "$setOnInsert": {"id": str(uuid.uuid4()), "shop_id": sid, "staff_id": uid, "created_at": now, "created_by": invitation["created_by"]}}, upsert=True)
        await db.users.update_one({"id": uid}, {"$addToSet": {"roles": "employee"}, "$set": {"last_active_role": "employee", "workspace_shops.staff": sid}})
        await db.staff_invitations.update_one({"id": invitation_id}, {"$set": {"status": "accepted", "accepted_at": now}})
        await notify(shop["owner_id"], sid, "Staff invitation accepted", f"{account['name']} accepted your invitation.", "staff_joined")
        return await db.users.find_one({"id": uid}, {"_id": 0})