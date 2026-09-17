"""Owner business profile and tenant-only customer export."""
import csv
import io
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, ConfigDict
from database import db
from shop_context import get_admin_shop_context

router = APIRouter(tags=["business"])


class ShopInfo(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=2, max_length=150)
    description: str = Field(default="", max_length=2000)
    logo_url: str = Field(default="", max_length=2000)
    address: str = Field(default="", max_length=500)
    city: str = Field(default="", max_length=100)
    pincode: str = Field(default="", pattern=r"^(|[0-9]{6})$")
    business_phone: str = Field(default="", pattern=r"^(|[0-9]{10})$")
    gst_number: str = Field(default="", max_length=15)
    business_hours: str = Field(default="", max_length=250)


@router.get("/shop-info")
async def get_info(context: dict = Depends(get_admin_shop_context)):
    shop = context["shop"]
    return {**{field: shop.get(field, "") for field in ShopInfo.model_fields}, "timezone": shop.get("timezone", ""), "id": shop["id"]}


@router.put("/shop-info")
async def update_info(data: ShopInfo, context: dict = Depends(get_admin_shop_context)):
    now = datetime.now(timezone.utc).isoformat()
    fields = data.model_dump()
    await db.shops.update_one({"id": context["shop_id"]}, {"$set": {**fields, "updated_at": now}, "$push": {"profile_history": {"changed_by": context["user_id"], "timestamp": now, "fields": list(fields)}}})
    return {**fields, "id": context["shop_id"], "timezone": context["shop"].get("timezone", "")}


async def customer_records(shop_id, search=""):
    # Only aggregate this shop's transactions. No global user or billing dump.
    all_stats = {}
    for collection, field in [("product_orders", "orders"), ("bookings", "services"), ("amc_plans", "amc")]:
        pipeline = [{"$match": {"shop_id": shop_id}}, {"$group": {
            "_id": {"$ifNull": ["$user_id", "$customer_id"]}, "count": {"$sum": 1},
            "first": {"$min": "$created_at"}, "last": {"$max": "$created_at"},
            "billing": {"$sum": {"$convert": {"input": {"$ifNull": ["$final_price", {"$ifNull": ["$total_amount", "$total"]}]}, "to": "double", "onError": 0, "onNull": 0}}}}}]
        async for stat in db[collection].aggregate(pipeline):
            if stat["_id"]:
                all_stats.setdefault(stat["_id"], {})[field] = stat
    query = {"$or": [{"connected_shops": shop_id}, {"id": {"$in": list(all_stats)}}]}
    projection = {"_id": 0, "id": 1, "name": 1, "phone": 1, "connection_dates": 1}
    async for user in db.users.find(query, projection).sort("name", 1):
        if search and search.casefold() not in f"{user.get('name', '')} {user.get('phone', '')}".casefold():
            continue
        stats = all_stats.get(user["id"], {})
        dates = [v["first"] for v in stats.values() if v.get("first")]
        last = [v["last"] for v in stats.values() if v.get("last")]
        yield {"id": user["id"], "name": user.get("name", ""), "phone": user.get("phone", ""),
            "joined_date": user.get("connection_dates", {}).get(shop_id) or (min(dates) if dates else ""),
            "orders": stats.get("orders", {}).get("count", 0), "services": stats.get("services", {}).get("count", 0),
            "amc": stats.get("amc", {}).get("count", 0), "last_activity": max(last) if last else "",
            "recorded_billing": round(sum(v.get("billing", 0) for k, v in stats.items() if k != "amc"), 2)}


@router.get("/shop-customers")
async def list_customers(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), search: str = "", context: dict = Depends(get_admin_shop_context)):
    total, items = 0, []
    async for row in customer_records(context["shop_id"], search[:100]):
        if (page - 1) * page_size <= total < page * page_size:
            items.append(row)
        total += 1
    return {"items": items, "total": total, "page": page, "total_pages": max(1, (total + page_size - 1) // page_size)}


@router.get("/shop-customers/export")
async def export_customers(search: str = "", context: dict = Depends(get_admin_shop_context)):
    columns = ["name", "phone", "joined_date", "orders", "services", "amc", "last_activity", "recorded_billing"]
    def cell(value):
        text = str(value if value is not None else "")
        return "'" + text if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else text
    async def rows():
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        yield '\ufeff'
        writer.writerow(columns); yield buffer.getvalue(); buffer.seek(0); buffer.truncate(0)
        async for row in customer_records(context["shop_id"], search[:100]):
            writer.writerow([cell(row.get(c, "")) for c in columns]); yield buffer.getvalue(); buffer.seek(0); buffer.truncate(0)
    await db.audit_logs.insert_one({"action": "customer_export", "shop_id": context["shop_id"], "user_id": context["user_id"], "timestamp": datetime.now(timezone.utc).isoformat()})
    return StreamingResponse(rows(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="aquaworld-customers.csv"', "Cache-Control": "no-store"})