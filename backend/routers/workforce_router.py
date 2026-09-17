import uuid
from datetime import datetime, timezone, date
from zoneinfo import ZoneInfo
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from database import db
from auth import get_current_user
from shop_context import get_staff_shop_context, get_admin_shop_context
from services.workforce_views import report_rows, date_range, hydrate_task
from services.staff_membership import notify
from services.attendance_service import AttendanceService

router = APIRouter(prefix="/workforce", tags=["workforce"])


@router.get("/my/home")
async def staff_home(context: dict = Depends(get_staff_shop_context)):
    now = datetime.now(timezone.utc)
    tz = context["shop"]["timezone"]
    today = now.astimezone(ZoneInfo(tz)).date().isoformat()
    rows = await report_rows(context["shop_id"], today, today, context["user_id"])
    return {**rows[0], "shop_timezone": tz, "server_time": now.isoformat(), "shop_name": context["shop"]["name"]}


@router.get("/my/tasks")
async def staff_tasks(bucket: Literal["assigned", "in_progress", "completed"] = "assigned", page: int = Query(1, ge=1), page_size: int = Query(15, ge=1, le=50), context: dict = Depends(get_staff_shop_context)):
    statuses = ["completed", "not_completed"] if bucket == "completed" else ["assigned", "confirmed"] if bucket == "assigned" else ["in_progress"]
    query = {"shop_id": context["shop_id"], "staff_assignments.staff_id": context["user_id"], "is_archived": {"$ne": True}, "status": {"$in": statuses}}
    count = await db.work_items.count_documents(query)
    items = await db.work_items.find(query, {"_id": 0}).sort("schedule_date", -1 if bucket == "completed" else 1).skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    return {"items": [await hydrate_task(item) for item in items], "total": count, "page": page, "total_pages": max(1, (count + page_size - 1) // page_size)}


@router.get("/my/employment")
async def employment(user: dict = Depends(get_current_user)):
    uid = user["user_id"]
    history = await db.staff_employment_history.find({"staff_id": uid}, {"_id": 0}).sort("joined_at", -1).to_list(1000)
    memberships = await db.shop_staff.find({"staff_id": uid}, {"_id": 0}).to_list(1000)
    records = history.copy()
    for member in memberships:
        joined = member.get("joined_at") or member.get("created_at")
        if member["status"] == "active" or not any(h["shop_id"] == member["shop_id"] and h.get("joined_at") == joined for h in history):
            records.append({"id": member["id"], "shop_id": member["shop_id"], "joined_at": joined, "left_at": member.get("left_at") or member.get("deactivated_at"), "status": member["status"]})
    for item in records:
        item["shop"] = await db.shops.find_one({"id": item["shop_id"]}, {"_id": 0, "id": 1, "name": 1, "logo_url": 1})
    return records


@router.get("/my/calendar")
async def staff_calendar(start_date: str, end_date: str, context: dict = Depends(get_staff_shop_context)):
    rows = await report_rows(context["shop_id"], start_date, end_date, context["user_id"])
    return {"days": rows, "shop_timezone": context["shop"]["timezone"]}


@router.get("/report")
async def owner_report(start_date: str, end_date: str, staff_id: str | None = None, context: dict = Depends(get_admin_shop_context)):
    if start_date != end_date and not staff_id:
        raise HTTPException(422, detail="Choose a staff member for a period report")
    rows = await report_rows(context["shop_id"], start_date, end_date, staff_id)
    return {"rows": rows, "shop_timezone": context["shop"]["timezone"], "server_time": datetime.now(timezone.utc).isoformat(), "summary": {"total_minutes": round(sum(r["total_minutes"] for r in rows), 1), "tasks_total": sum(r["tasks_total"] for r in rows), "tasks_done": sum(r["tasks_done"] for r in rows)}}


class DailyNote(BaseModel):
    note: str = Field(max_length=2000)

@router.put("/notes/{staff_id}/{day}")
async def write_note(staff_id: str, day: date, data: DailyNote, context: dict = Depends(get_admin_shop_context)):
    sid = context["shop_id"]
    if not await db.shop_staff.find_one({"shop_id": sid, "staff_id": staff_id}, {"_id": 0, "id": 1}):
        raise HTTPException(404, detail="Staff not found in this shop")
    now = datetime.now(timezone.utc).isoformat()
    result = await db.staff_daily_notes.find_one_and_update({"shop_id": sid, "staff_id": staff_id, "date": day.isoformat()}, {"$set": {"note": data.note, "updated_at": now, "updated_by": context["user_id"]}, "$setOnInsert": {"id": str(uuid.uuid4()), "shop_id": sid, "staff_id": staff_id, "date": day.isoformat(), "created_at": now}, "$push": {"history": {"note": data.note, "timestamp": now, "by": context["user_id"]}}}, upsert=True, projection={"_id": 0}, return_document=True)
    return result


class LeaveInput(BaseModel):
    date: date
    reason: Literal["sick", "personal", "holiday"]

@router.post("/my/leave")
async def request_leave(data: LeaveInput, context: dict = Depends(get_staff_shop_context)):
    today = datetime.now(timezone.utc).astimezone(ZoneInfo(context["shop"]["timezone"])).date()
    if data.date < today:
        raise HTTPException(422, detail="Choose today or a future leave date")
    query = {"shop_id": context["shop_id"], "staff_id": context["user_id"], "date": data.date.isoformat()}
    if await db.staff_leave_requests.find_one(query, {"_id": 0, "id": 1}):
        raise HTTPException(409, detail="A leave request already exists for this date")
    user = await db.users.find_one({"id": context["user_id"]}, {"_id": 0, "name": 1})
    record = {**query, "id": str(uuid.uuid4()), "staff_name": user["name"], "reason": data.reason, "status": "pending", "created_at": datetime.now(timezone.utc).isoformat()}
    from pymongo.errors import DuplicateKeyError
    try:
        await db.staff_leave_requests.insert_one(record.copy())
    except DuplicateKeyError:
        raise HTTPException(409, detail="A leave request already exists for this date")
    await notify(context["shop"]["owner_id"], context["shop_id"], "Leave request", f"{user['name']} requested {data.reason} leave on {data.date.isoformat()}.", "leave_request")
    return record


@router.get("/my/leave")
async def my_leave(context: dict = Depends(get_staff_shop_context)):
    return await db.staff_leave_requests.find({"shop_id": context["shop_id"], "staff_id": context["user_id"]}, {"_id": 0}).sort("date", -1).to_list(100)

@router.get("/leave")
async def owner_leave(context: dict = Depends(get_admin_shop_context)):
    return await db.staff_leave_requests.find({"shop_id": context["shop_id"], "status": "pending"}, {"_id": 0}).sort("date", 1).to_list(200)

class LeaveDecision(BaseModel):
    status: Literal["approved", "declined"]

@router.patch("/leave/{request_id}")
async def decide_leave(request_id: str, data: LeaveDecision, context: dict = Depends(get_admin_shop_context)):
    record = await db.staff_leave_requests.find_one_and_update({"id": request_id, "shop_id": context["shop_id"], "status": "pending"}, {"$set": {"status": data.status, "decided_by": context["user_id"], "decided_at": datetime.now(timezone.utc).isoformat()}}, projection={"_id": 0}, return_document=True)
    if not record:
        raise HTTPException(404, detail="Pending request not found")
    await notify(record["staff_id"], context["shop_id"], "Leave request updated", f"Your leave request for {record['date']} was {data.status}.", "leave_decision")
    return record