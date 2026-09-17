"""
AMC Router - Annual Maintenance Contract management
====================================================

TENANT SECURITY APPLIED:
- All AMC operations are shop-scoped
- CREATE derives shop_id from authorized context
- READ/UPDATE filter by authorized shop_id
- AMC visits (bookings) inherit shop_id from AMC plan
- Tank ownership preserved (customer-owned)
- Same tank can have AMC with different shops
- Cross-shop AMC access blocked
"""
from fastapi import APIRouter, HTTPException, Depends, Request, Header, UploadFile, File
from fastapi.responses import Response
import re
from database import db
from auth import get_current_user, get_admin_user
from shop_context import (
    get_shop_context, get_admin_shop_context, get_optional_shop_context,
    validate_customer_tank, LEGACY_SHOP_ID
)
from websocket_manager import broadcast_booking_update
from services.helpers import lock_slot, release_slot, check_slot_available, format_service_address, get_dynamic_price_range
from services.transaction_tasks import reset_task_for_reschedule
from datetime import datetime, timezone, timedelta
from typing import Optional
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["amc"])


async def schedule_amc_visits(
    amc_id: str,
    shop_id: str,  # Added for tenant isolation
    start_date: str,
    total_visits: int,
    interval_days: int,
    user_id: str,
    user_name: str,
    user_phone: str,
    service_type: str,
    tank_size: str,
    service_address: str,
    tank_id: str = None,  # Optional tank reference
    first_visit_number: int = 1,
    agreed_total: int = None
):
    """Schedule the pending AMC visits as bookings - SHOP-SCOPED."""
    from datetime import datetime as dt

    visits = []
    agreed_total = agreed_total or total_visits
    current_date = dt.strptime(start_date, "%Y-%m-%d")
    price_range = await get_dynamic_price_range(service_type, tank_size)

    for i in range(total_visits):
        visit_date = (current_date + timedelta(days=interval_days * i)).strftime("%Y-%m-%d")
        booking_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        visit_number = first_visit_number + i

        booking = {
            "id": booking_id,
            "shop_id": shop_id,  # TENANT ISOLATION
            "amc_id": amc_id,
            "visit_number": visit_number,
            "user_id": user_id,
            "user_name": user_name,
            "user_phone": user_phone,
            "service_address": service_address,
            "service_type": service_type,
            "tank_size": tank_size,
            "tank_id": tank_id,  # Customer's tank (optional)
            "date": visit_date,
            "time_slot": "10:00 AM",  # Default slot, can be rescheduled
            "notes": f"AMC Visit {visit_number} of {agreed_total}",
            "status": "requested",
            "price_range": price_range,
            "is_amc": True,
            "linked": bool(user_id),
            "created_at": now,
            "updated_at": now
        }
        visits.append(booking)
    
    if visits:
        await db.bookings.insert_many(visits)
    
    return visits


# ============== ADMIN AMC ENDPOINTS (SHOP-SCOPED) ==============

@router.post("/admin/amc")
async def create_amc_plan(
    amc_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Create a new AMC plan - REQUIRES AUTHORIZED SHOP CONTEXT.
    
    Security:
    - shop_id derived from authorized context
    - Tank validated if provided (customer-owned)
    - All scheduled visits inherit shop_id
    """
    shop_id = shop_context["shop_id"]
    admin_user_id = shop_context["user_id"]
    
    customer_phone = amc_data.get("customer_phone")
    if not customer_phone:
        raise HTTPException(status_code=400, detail="Customer phone required")
    
    # Find or create customer reference
    customer = await db.users.find_one({"phone": customer_phone}, {"_id": 0})
    customer_id = customer["id"] if customer else None
    customer_name = customer["name"] if customer else "Pending Registration"
    service_address = format_service_address(customer) if customer else ""
    
    # Validate tank if provided - tank belongs to CUSTOMER
    tank_id = amc_data.get("tank_id")
    if tank_id and customer_id:
        await validate_customer_tank(tank_id, customer_id)
    
    now = datetime.now(timezone.utc).isoformat()
    amc_id = str(uuid.uuid4())

    total_visits = int(amc_data.get("total_visits") or 12)
    # An already-running contract is imported with the visits still pending; the rest count as served.
    pending_visits = amc_data.get("pending_visits")
    pending_visits = total_visits if pending_visits in [None, ""] else int(pending_visits)
    if total_visits < 1 or not 1 <= pending_visits <= total_visits:
        raise HTTPException(status_code=422, detail="Pending visits must be between 1 and the agreed total visits")

    amc_plan = {
        "id": amc_id,
        "shop_id": shop_id,  # TENANT ISOLATION
        "customer_id": customer_id,
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "tank_id": tank_id,  # Customer's tank (optional)
        "plan_name": amc_data.get("plan_name", "Standard AMC"),
        "total_visits": total_visits,
        "completed_visits": total_visits - pending_visits,
        "pending_visits": pending_visits,
        "service_type": amc_data.get("service_type", "maintenance"),
        "tank_size": amc_data.get("tank_size", "medium"),
        "start_date": amc_data.get("start_date"),
        "visit_interval_days": amc_data.get("visit_interval_days", 30),
        "notes": amc_data.get("notes", ""),
        "status": "active",
        "created_by": admin_user_id,
        "created_at": now,
        "updated_at": now
    }
    
    await db.amc_plans.insert_one(amc_plan)
    
    # Schedule only the visits still pending; the served ones stay history, not new bookings.
    visits = await schedule_amc_visits(
        amc_id=amc_id,
        shop_id=shop_id,  # Pass shop_id for tenant isolation
        start_date=amc_plan["start_date"],
        total_visits=amc_plan["pending_visits"],
        interval_days=amc_plan["visit_interval_days"],
        user_id=customer_id,
        user_name=customer_name,
        user_phone=customer_phone,
        service_type=amc_plan["service_type"],
        tank_size=amc_plan["tank_size"],
        service_address=service_address,
        tank_id=tank_id,
        first_visit_number=amc_plan["completed_visits"] + 1,
        agreed_total=amc_plan["total_visits"]
    )
    
    amc_plan.pop("_id", None)
    amc_plan["scheduled_visits"] = len(visits)
    
    return amc_plan


@router.get("/admin/amc/import/template")
async def amc_import_template(shop_context: dict = Depends(get_admin_shop_context)):
    """CSV template for bulk AMC import."""
    header = "customer_phone,customer_name,plan_name,service_type,tank_size,start_date,total_visits,pending_visits,visit_interval_days,notes\n"
    sample = "9876543210,Ravi Kumar,Standard AMC,maintenance,medium,2026-07-01,13,5,30,Contract agreed for 13 visits; 5 still pending\n"
    return Response(content=header + sample, media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="amc-import-template.csv"', "Cache-Control": "no-store"})


@router.post("/admin/amc/import")
async def import_amc_plans(file: UploadFile = File(...), shop_context: dict = Depends(get_admin_shop_context)):
    """Bulk import AMC contracts from an Excel (.xlsx) or CSV file."""
    content = await file.read(3 * 1024 * 1024 + 1)
    if len(content) > 3 * 1024 * 1024:
        raise HTTPException(413, detail="File must be no larger than 3 MB")
    name = (file.filename or "").lower()
    rows = []
    if name.endswith(".xlsx"):
        from openpyxl import load_workbook
        from io import BytesIO
        try:
            sheet = load_workbook(BytesIO(content), read_only=True, data_only=True).active
        except Exception:
            raise HTTPException(400, detail="This file could not be read as an Excel workbook")
        values = [[cell for cell in row] for row in sheet.iter_rows(values_only=True)]
        if not values:
            raise HTTPException(400, detail="The sheet is empty")
        headers = [str(h or "").strip().lower() for h in values[0]]
        rows = [dict(zip(headers, row)) for row in values[1:]]
    elif name.endswith(".csv"):
        import csv
        from io import StringIO
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise HTTPException(400, detail="Save the CSV as UTF-8 and try again")
        rows = [{(k or "").strip().lower(): v for k, v in row.items()} for row in csv.DictReader(StringIO(text))]
    else:
        raise HTTPException(400, detail="Upload a .xlsx or .csv file")
    if len(rows) > 500:
        raise HTTPException(413, detail="Import up to 500 AMC contracts at a time")

    created, errors = [], []
    for index, row in enumerate(rows, start=2):
        phone = re.sub(r"\D", "", str(row.get("customer_phone") or ""))[-10:]
        start = str(row.get("start_date") or "").strip()[:10]
        if isinstance(row.get("start_date"), datetime):
            start = row["start_date"].date().isoformat()
        if len(phone) != 10:
            errors.append(f"Row {index}: 10-digit customer_phone required")
            continue
        try:
            datetime.strptime(start, "%Y-%m-%d")
        except ValueError:
            errors.append(f"Row {index}: start_date must be YYYY-MM-DD")
            continue
        try:
            plan = await create_amc_plan({
                "customer_phone": phone,
                "plan_name": str(row.get("plan_name") or "Standard AMC")[:100],
                "service_type": str(row.get("service_type") or "maintenance")[:50],
                "tank_size": str(row.get("tank_size") or "medium")[:50],
                "start_date": start,
                "total_visits": int(row.get("total_visits") or 12),
                "pending_visits": row.get("pending_visits") or None,
                "visit_interval_days": int(row.get("visit_interval_days") or 30),
                "notes": str(row.get("notes") or "")[:300],
            }, None, shop_context)
            created.append({"customer_phone": phone, "amc_id": plan["id"], "total_visits": plan["total_visits"],
                            "pending_visits": plan["pending_visits"], "visits": plan["scheduled_visits"]})
        except (HTTPException, ValueError, TypeError) as e:
            errors.append(f"Row {index}: {getattr(e, 'detail', str(e))}")
    return {"imported": len(created), "failed": len(errors), "created": created, "errors": errors[:50]}


# ============== ADMIN AMC READS ==============

@router.get("/admin/amc")
async def get_all_amc_plans(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get all AMC plans for admin's shop - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    plans = await db.amc_plans.find(
        {"shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    ).sort("created_at", -1).to_list(500)
    
    return plans


@router.get("/admin/amc/export")
async def export_amc_plans(shop_context: dict = Depends(get_admin_shop_context)):
    """Excel export of every AMC contract with agreed / completed / pending counts."""
    from openpyxl import Workbook
    from io import BytesIO

    shop_id = shop_context["shop_id"]
    plans = await db.amc_plans.find({"shop_id": shop_id}, {"_id": 0}).sort("created_at", -1).to_list(2000)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "AMC Contracts"
    headers = ["Customer", "Mobile", "Plan", "Service", "Tank size", "Start date", "Interval (days)",
               "Total agreed", "Completed", "Pending", "Next visit", "Status", "Created"]
    sheet.append(headers)
    for plan in plans:
        agreed = plan.get("total_visits", 0)
        completed = plan.get("completed_visits", 0)
        pending = plan.get("pending_visits", max(agreed - completed, 0))
        next_visit = await db.bookings.find_one(
            {"amc_id": plan["id"], "shop_id": shop_id, "status": {"$nin": ["cancelled", "completed"]}},
            {"_id": 0, "date": 1}, sort=[("date", 1)])
        sheet.append([plan.get("customer_name", ""), plan.get("customer_phone", ""), plan.get("plan_name", ""),
                      plan.get("service_type", ""), plan.get("tank_size", ""), plan.get("start_date", ""),
                      plan.get("visit_interval_days", ""), agreed, completed, pending,
                      (next_visit or {}).get("date", ""), plan.get("status", ""), (plan.get("created_at") or "")[:10]])
    for column, width in zip("ABCDEFGHIJKLM", [22, 14, 16, 16, 12, 12, 14, 13, 11, 10, 12, 10, 12]):
        sheet.column_dimensions[column].width = width
    sheet.freeze_panes = "A2"
    stream = BytesIO()
    workbook.save(stream)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return Response(content=stream.getvalue(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="amc-contracts-{stamp}.xlsx"',
                             "Cache-Control": "no-store"})


@router.get("/admin/amc/{amc_id}")
async def get_amc_plan_admin(
    amc_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get a specific AMC plan with visits - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    plan = await db.amc_plans.find_one(
        {"id": amc_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    if not plan:
        raise HTTPException(status_code=404, detail="AMC plan not found")
    
    # Get associated visits
    visits = await db.bookings.find(
        {"amc_id": amc_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    ).sort("date", 1).to_list(100)
    plan["visits"] = visits
    
    return plan


@router.put("/admin/amc/{amc_id}")
async def update_amc_plan(
    amc_id: str,
    update_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update an AMC plan - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    plan = await db.amc_plans.find_one(
        {"id": amc_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    if not plan:
        raise HTTPException(status_code=404, detail="AMC plan not found")
    
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    # Handle allowed fields
    allowed_fields = ["plan_name", "total_visits", "completed_visits", "service_type", 
                      "tank_size", "visit_interval_days", "notes", "status"]
    for field in allowed_fields:
        if field in update_data and update_data[field] is not None:
            update_fields[field] = update_data[field]

    # Pending always follows agreed total minus served visits
    agreed = update_fields.get("total_visits", plan["total_visits"])
    served = update_fields.get("completed_visits", plan.get("completed_visits", 0))
    if served > agreed:
        raise HTTPException(status_code=422, detail="Completed visits cannot exceed the agreed total visits")
    update_fields["pending_visits"] = agreed - served
    
    # If total_visits increased, schedule new visits
    if "total_visits" in update_fields and update_fields["total_visits"] > plan["total_visits"]:
        new_visits_count = update_fields["total_visits"] - plan["total_visits"]
        
        # Find the last scheduled visit
        last_visit = await db.bookings.find_one(
            {"amc_id": amc_id, "shop_id": shop_id},
            {"_id": 0},
            sort=[("visit_number", -1)]
        )
        
        if last_visit:
            from datetime import datetime as dt
            last_date = dt.strptime(last_visit["date"], "%Y-%m-%d")
            interval = plan["visit_interval_days"]
            
            customer = await db.users.find_one({"phone": plan["customer_phone"]}, {"_id": 0})
            service_address = format_service_address(customer) if customer else ""
            
            new_visits = []
            for i in range(new_visits_count):
                visit_number = last_visit["visit_number"] + i + 1
                visit_date = (last_date + timedelta(days=interval * (i + 1))).strftime("%Y-%m-%d")
                booking_id = str(uuid.uuid4())
                now = datetime.now(timezone.utc).isoformat()
                price_range = await get_dynamic_price_range(plan["service_type"], plan["tank_size"])
                
                booking = {
                    "id": booking_id,
                    "shop_id": shop_id,  # TENANT ISOLATION
                    "amc_id": amc_id,
                    "visit_number": visit_number,
                    "user_id": plan.get("customer_id"),
                    "user_name": plan.get("customer_name", ""),
                    "user_phone": plan["customer_phone"],
                    "service_address": service_address,
                    "service_type": plan["service_type"],
                    "tank_size": plan["tank_size"],
                    "tank_id": plan.get("tank_id"),
                    "date": visit_date,
                    "time_slot": "10:00 AM",
                    "notes": f"AMC Visit {visit_number} of {update_fields['total_visits']}",
                    "status": "requested",
                    "price_range": price_range,
                    "is_amc": True,
                    "linked": bool(plan.get("customer_id")),
                    "created_at": now,
                    "updated_at": now
                }
                new_visits.append(booking)
            
            if new_visits:
                await db.bookings.insert_many(new_visits)
    
    result = await db.amc_plans.find_one_and_update(
        {"id": amc_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": update_fields},
        return_document=True
    )
    result.pop("_id", None)
    return result


@router.post("/admin/amc/{amc_id}/complete-visit")
async def complete_amc_visit(
    amc_id: str,
    visit_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Mark an AMC visit as completed - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    booking_id = visit_data.get("booking_id")
    if not booking_id:
        raise HTTPException(status_code=400, detail="booking_id required")
    
    booking = await db.bookings.find_one(
        {"id": booking_id, "amc_id": amc_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    if booking["status"] == "completed":
        raise HTTPException(status_code=400, detail="Visit already completed")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Update booking
    await db.bookings.update_one(
        {"id": booking_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": {"status": "completed", "completed_at": now, "updated_at": now}}
    )
    
    # Increment completed visits counter
    result = await db.amc_plans.find_one_and_update(
        {"id": amc_id, "shop_id": shop_id},  # TENANT FILTER
        {"$inc": {"completed_visits": 1, "pending_visits": -1}, "$set": {"updated_at": now}},
        return_document=True
    )
    
    # Check if all visits completed
    if result and result["completed_visits"] >= result["total_visits"]:
        await db.amc_plans.update_one(
            {"id": amc_id, "shop_id": shop_id},
            {"$set": {"status": "completed", "completed_at": now}}
        )
    
    result.pop("_id", None)
    return {"success": True, "plan": result}


@router.delete("/admin/amc/{amc_id}")
async def cancel_amc_plan(
    amc_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Cancel an AMC plan - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    plan = await db.amc_plans.find_one(
        {"id": amc_id, "shop_id": shop_id},
        {"_id": 0}
    )
    if not plan:
        raise HTTPException(status_code=404, detail="AMC plan not found")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Cancel all pending visits
    await db.bookings.update_many(
        {"amc_id": amc_id, "shop_id": shop_id, "status": {"$in": ["requested", "rescheduled"]}},
        {"$set": {"status": "cancelled", "cancelled_at": now, "updated_at": now}}
    )
    
    # Update plan status
    result = await db.amc_plans.find_one_and_update(
        {"id": amc_id, "shop_id": shop_id},
        {"$set": {"status": "cancelled", "cancelled_at": now, "updated_at": now}},
        return_document=True
    )
    result.pop("_id", None)
    
    return {"success": True, "plan": result}


# ============== CUSTOMER AMC ENDPOINTS ==============

@router.get("/my-amc")
async def get_my_amc_plans(
    request: Request,
    shop_context: dict = Depends(get_optional_shop_context),
    current_user: dict = Depends(get_current_user)
):
    """
    Get current user's AMC plans.
    
    If X-Shop-Id provided: returns AMC from that shop only
    Otherwise: returns AMC from all connected shops
    """
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if shop_context:
        shop_id = shop_context["shop_id"]
        plans = await db.amc_plans.find(
            {"customer_phone": user["phone"], "shop_id": shop_id},
            {"_id": 0}
        ).to_list(50)
    else:
        plans = await db.amc_plans.find(
            {"customer_phone": user["phone"], "shop_id": {"$ne": LEGACY_SHOP_ID}},
            {"_id": 0}
        ).to_list(50)
    
    # Get associated visits for each plan
    for plan in plans:
        visits = await db.bookings.find(
            {"amc_id": plan["id"], "shop_id": plan.get("shop_id")},
            {"_id": 0}
        ).sort("date", 1).to_list(100)
        plan["visits"] = visits
    
    return plans


@router.get("/amc/{amc_id}")
async def get_amc_plan_customer(
    amc_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific AMC plan for customer."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    plan = await db.amc_plans.find_one(
        {"id": amc_id, "customer_phone": user["phone"]},
        {"_id": 0}
    )
    if not plan:
        raise HTTPException(status_code=404, detail="AMC plan not found")
    
    visits = await db.bookings.find(
        {"amc_id": amc_id, "shop_id": plan.get("shop_id")},
        {"_id": 0}
    ).sort("date", 1).to_list(100)
    plan["visits"] = visits
    
    return plan


@router.patch("/amc-visits/{booking_id}/reschedule")
async def reschedule_amc_visit(
    booking_id: str,
    reschedule_data: dict,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Reschedule an AMC visit - validates customer ownership."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    booking = await db.bookings.find_one(
        {"id": booking_id, "is_amc": True, "user_phone": user["phone"]},
        {"_id": 0}
    )
    if not booking:
        raise HTTPException(status_code=404, detail="AMC visit not found")
    
    if booking["status"] not in ["requested", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot reschedule confirmed or completed visits")
    
    new_date = reschedule_data.get("new_date")
    new_time = reschedule_data.get("new_time")
    shop_id = booking.get("shop_id")
    if not new_date or not new_time:
        raise HTTPException(status_code=422, detail="Choose a new date and time slot")

    if await reset_task_for_reschedule(booking, current_user["user_id"], new_date, new_time) == "in_progress":
        raise HTTPException(status_code=409, detail="Our team has already started this visit. Please call the shop instead.")
    
    # Shop-scoped slot locking
    old_date, old_time = booking["date"], booking["time_slot"]
    if not await lock_slot(new_date, new_time, booking_id, shop_id):
        if not await check_slot_available(new_date, new_time, booking_id, shop_id):
            raise HTTPException(status_code=409, detail="Slot not available")
    
    await release_slot(old_date, old_time, shop_id)
    
    result = await db.bookings.find_one_and_update(
        {"id": booking_id, "user_phone": user["phone"]},
        {"$set": {
            "date": new_date,
            "time_slot": new_time,
            "status": "rescheduled",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    result.pop("_id", None)
    await broadcast_booking_update("rescheduled", result)
    return result


@router.patch("/amc-visits/{booking_id}/cancel")
async def cancel_amc_visit(
    booking_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Cancel an AMC visit - validates customer ownership."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    booking = await db.bookings.find_one(
        {"id": booking_id, "is_amc": True, "user_phone": user["phone"]},
        {"_id": 0}
    )
    if not booking:
        raise HTTPException(status_code=404, detail="AMC visit not found")
    
    if booking["status"] not in ["requested", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Cannot cancel confirmed or completed visits")
    
    shop_id = booking.get("shop_id")
    await release_slot(booking["date"], booking["time_slot"], shop_id)
    
    result = await db.bookings.find_one_and_update(
        {"id": booking_id, "user_phone": user["phone"]},
        {"$set": {
            "status": "cancelled",
            "cancelled_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    result.pop("_id", None)
    return result
