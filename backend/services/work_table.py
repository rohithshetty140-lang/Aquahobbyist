"""Paginated tenant-scoped work table. Reference hydration never rewrites historical records."""
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from database import db
from services.transaction_tasks import ensure_due_amc_tasks

SORT_FIELDS = {"due": "schedule_date", "customer": "customer_name", "order": "order_ids", "status": "status", "created": "created_at"}
PAYMENT_LABELS = {"paid": "Paid", "pending": "Pending", "cod": "COD pending", "failed": "Failed", "refunded": "Refunded"}


async def shop_today(shop_id):
    shop = await db.shops.find_one({"id": shop_id}, {"_id": 0, "timezone": 1})
    zone = ZoneInfo((shop or {}).get("timezone") or "UTC")
    return datetime.now(timezone.utc).astimezone(zone).date().isoformat()


async def list_work_table(shop_id, status=None, date=None, search=None, page=1, page_size=20, date_from=None, date_to=None, staff_id=None, customer_id=None, priority=None, scope="overall", sort_by="due", sort_order="asc"):
    today = await shop_today(shop_id)
    await ensure_due_amc_tasks(shop_id, today)
    base = {"shop_id": shop_id, "is_archived": {"$ne": True}}
    if scope == "today":
        base["schedule_date"] = today
    elif date:
        base["schedule_date"] = date
    elif date_from or date_to:
        base["schedule_date"] = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}
    for field, value in [("staff_assignments.staff_id", staff_id), ("customer_id", customer_id), ("priority", priority)]:
        if value:
            base[field] = value
    if search:
        base["$or"] = [{f: {"$regex": re.escape(search[:150]), "$options": "i"}} for f in ["work_item_number", "customer_name", "customer_phone", "notes"]]
    query = {**base, **({"status": status} if status else {})}
    counts = {"total": 0, "pending": 0, "in_progress": 0, "completed": 0}
    for group in await db.work_items.aggregate([{"$match": base}, {"$group": {"_id": "$status", "count": {"$sum": 1}}}]).to_list(50):
        counts["total"] += group["count"]
        if group["_id"] in ["pending_assignment", "assigned"]:
            counts["pending"] += group["count"]
        elif group["_id"] == "in_progress":
            counts["in_progress"] += group["count"]
        elif group["_id"] == "completed":
            counts["completed"] += group["count"]
    total = await db.work_items.count_documents(query)
    primary = SORT_FIELDS.get(sort_by, "schedule_date")
    direction = 1 if sort_order == "asc" else -1
    items = await db.work_items.find(query, {"_id": 0}).sort([(primary, direction), ("created_at", -1)]).skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    for item in items:
        bookings = await db.bookings.find({"id": {"$in": item.get("booking_ids", []) + item.get("amc_visit_ids", [])}, "shop_id": shop_id, "user_id": item.get("customer_id")}, {"_id": 0, "tank_id": 1, "snapshot_service_name": 1, "service_type": 1, "is_amc": 1}).to_list(100)
        linked_tanks = {b["tank_id"] for b in bookings if b.get("tank_id")}
        if not item.get("tank_id") and len(linked_tanks) == 1:
            item["tank_id"] = next(iter(linked_tanks))
        labels = [b.get("snapshot_service_name") or b.get("service_type", "Service") for b in bookings]
        orders = await db.product_orders.find({"id": {"$in": item.get("order_ids", [])}, "shop_id": shop_id}, {"_id": 0, "order_number": 1, "payment_status": 1, "payment_method": 1, "order_status": 1, "status": 1}).to_list(50)
        if orders and not labels:
            labels = ["Product order"]
        item["service_label"] = ", ".join(labels)
        item["order_label"] = ", ".join(f"#{o.get('order_number') or o['id'][:6]}" for o in orders) if orders else ""
        item["order_status"] = orders[0].get("order_status") or orders[0].get("status") if orders else None
        states = [o.get("payment_status") for o in orders if o.get("payment_status")]
        item["payment_status"] = "pending" if "pending" in states else states[0] if states else None
        item["payment_label"] = PAYMENT_LABELS.get(item["payment_status"], item["payment_status"] or "")
        item["payment_method"] = orders[0].get("payment_method") if orders else None
        if item.get("tank_id"):
            tank = await db.user_tanks.find_one({"id": item["tank_id"], "user_id": item.get("customer_id")}, {"_id": 0, "name": 1})
            item["tank_name"] = tank.get("name") if tank else None
    return {"items": items, "total": total, "counts": counts, "scope": scope, "sort_by": sort_by, "sort_order": sort_order, "page": page, "page_size": page_size, "total_pages": max(1, (total + page_size - 1) // page_size)}
