from datetime import datetime, timezone, date, timedelta
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from database import db


def date_range(start, end):
    try:
        first, last = date.fromisoformat(start), date.fromisoformat(end)
    except (ValueError, TypeError):
        raise HTTPException(422, detail="Use valid dates")
    if last < first or (last - first).days > 366:
        raise HTTPException(422, detail="Choose a date range of up to one year")
    return [(first + timedelta(days=n)).isoformat() for n in range((last - first).days + 1)]


def attendance_values(record, now):
    events = record.get("check_events", [])
    working = bool(events and events[-1].get("type") == "in")
    minutes = record.get("total_minutes") or 0
    if working:
        checkin = datetime.fromisoformat(events[-1]["time"].replace("Z", "+00:00"))
        minutes += max(0, (now - checkin).total_seconds() / 60)
    return {"first_check_in": record.get("first_check_in"), "last_check_out": None if working else record.get("last_check_out"), "total_minutes": round(minutes, 1), "currently_checked_in": working, "check_events": events}


async def report_rows(shop_id, start, end, staff_id=None):
    dates = date_range(start, end)
    now = datetime.now(timezone.utc)
    filters = {"shop_id": shop_id, "date": {"$gte": start, "$lte": end}}
    members = await db.shop_staff.find({"shop_id": shop_id, **({"staff_id": staff_id} if staff_id else {})}, {"_id": 0}).to_list(2000)
    if staff_id and not members:
        raise HTTPException(404, detail="Staff not found in this shop")
    if staff_id:
        filters["staff_id"] = staff_id
    attendance = await db.attendance.find(filters, {"_id": 0}).to_list(100000)
    notes = await db.staff_daily_notes.find(filters, {"_id": 0}).to_list(100000)
    query = {"shop_id": shop_id, "schedule_date": {"$gte": start, "$lte": end}, "is_archived": {"$ne": True}, "status": {"$ne": "cancelled"}}
    if staff_id:
        query["staff_assignments.staff_id"] = staff_id
    task_counts = await db.work_items.aggregate([
        {"$match": query}, {"$unwind": "$staff_assignments"},
        *([{ "$match": {"staff_assignments.staff_id": staff_id}}] if staff_id else []),
        {"$group": {"_id": {"staff_id": "$staff_assignments.staff_id", "date": "$schedule_date"}, "total": {"$sum": 1}, "done": {"$sum": {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}}}}
    ]).to_list(100000)
    staff_ids = {m["staff_id"] for m in members if m["status"] == "active" or staff_id}
    staff_ids.update(r["staff_id"] for r in attendance + notes)
    staff_ids.update(r["_id"]["staff_id"] for r in task_counts)
    users = {u["id"]: u for u in await db.users.find({"id": {"$in": list(staff_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(2000)}
    att = {(r["staff_id"], r["date"]): r for r in attendance}
    note_map = {(r["staff_id"], r["date"]): r["note"] for r in notes}
    task_map = {(r["_id"]["staff_id"], r["_id"]["date"]): r for r in task_counts}
    rows = []
    for day in dates:
        for uid in sorted(staff_ids, key=lambda s: users.get(s, {}).get("name", "")):
            counts = task_map.get((uid, day), {})
            total, done = counts.get("total", 0), counts.get("done", 0)
            rows.append({"staff_id": uid, "staff_name": users.get(uid, {}).get("name", "Staff"), "date": day,
                **attendance_values(att.get((uid, day), {}), now), "tasks_total": total, "tasks_done": done,
                "progress": round(done * 100 / total) if total else 0, "daily_note": note_map.get((uid, day), "")})
    return rows


async def hydrate_task(item):
    sid, cid = item["shop_id"], item["customer_id"]
    booking = await db.bookings.find_one({"shop_id": sid, "user_id": cid, "id": {"$in": item.get("booking_ids", []) + item.get("amc_visit_ids", [])}}, {"_id": 0, "tank_id": 1, "service_address": 1, "snapshot_service_name": 1})
    tank_id = item.get("tank_id") or (booking or {}).get("tank_id")
    if tank_id:
        item["tank"] = await db.user_tanks.find_one({"id": tank_id, "user_id": cid}, {"_id": 0, "name": 1, "size": 1, "tank_type": 1, "fish": 1, "livestock": 1, "image_url": 1, "photo_url": 1, "notes": 1})
        note = await db.tank_shop_notes.find_one({"tank_id": tank_id, "shop_id": sid}, {"_id": 0, "shop_note": 1})
        item["shop_note"] = (note or {}).get("shop_note", "")
        item["customer_note"] = (item.get("tank") or {}).get("notes", "")
    item["address"] = item.get("service_address") or item.get("customer_address") or (booking or {}).get("service_address", "")
    if not item["address"]:
        customer = await db.users.find_one({"id": cid}, {"_id": 0, "address_line1": 1, "address_line2": 1, "city": 1, "pincode": 1})
        item["address"] = ", ".join(str(v) for v in (customer or {}).values() if v)
    item["service_label"] = (booking or {}).get("snapshot_service_name") or ("Product order" if item.get("order_ids") else "Task")
    order = await db.product_orders.find_one({"id": {"$in": item.get("order_ids", [])}, "shop_id": sid}, {"_id": 0, "id": 1, "order_number": 1, "order_status": 1, "status": 1, "payment_status": 1, "payment_method": 1, "total": 1})
    if order:
        item["order"] = {**order, "order_status": order.get("order_status") or order.get("status")}
    return item