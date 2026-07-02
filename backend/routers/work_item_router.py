"""
Work Item Router - API endpoints for the Unified Work Assignment Engine.

This router provides endpoints for:
1. Work Item CRUD operations
2. Merge suggestions and execution
3. Staff assignment and recommendations
4. Daily planner for Shop Owners
5. Staff work item views
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from database import db
from auth import get_current_user, get_admin_user, get_staff_user
from services.work_assignment_engine import WorkAssignmentEngine
from services.staff_availability_engine import StaffAvailabilityEngine
from datetime import datetime, timezone
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["work-items"])


# ============== WORK ITEM CRUD ==============

@router.post("/work-items")
async def create_work_item(
    work_item_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """
    Create a new work item.
    
    Body:
        customer_id: str (required)
        shop_id: str (optional)
        booking_ids: List[str] (optional)
        order_ids: List[str] (optional)
        amc_visit_ids: List[str] (optional)
        schedule_date: str (optional, auto-detected from tasks)
        time_slot: str (optional)
        priority: str (low/normal/high/urgent)
        notes: str (optional)
    
    Returns:
        work_item: Created work item
        merge_suggestion: If a merge is suggested (null otherwise)
    """
    try:
        work_item, merge_suggestion = await WorkAssignmentEngine.create_work_item(
            customer_id=work_item_data.get("customer_id"),
            shop_id=work_item_data.get("shop_id"),
            booking_ids=work_item_data.get("booking_ids", []),
            order_ids=work_item_data.get("order_ids", []),
            amc_visit_ids=work_item_data.get("amc_visit_ids", []),
            schedule_date=work_item_data.get("schedule_date"),
            time_slot=work_item_data.get("time_slot"),
            priority=work_item_data.get("priority", "normal"),
            notes=work_item_data.get("notes", "")
        )
        
        return {
            "work_item": work_item,
            "merge_suggestion": merge_suggestion
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/work-items")
async def get_work_items(
    status: Optional[str] = None,
    date: Optional[str] = None,
    customer_id: Optional[str] = None,
    limit: int = Query(default=100, le=500),
    current_user: dict = Depends(get_admin_user)
):
    """Get work items with optional filters."""
    query = {}
    
    if status:
        query["status"] = status
    else:
        query["status"] = {"$nin": ["closed", "cancelled"]}
    
    if date:
        query["schedule_date"] = date
    
    if customer_id:
        query["customer_id"] = customer_id
    
    items = await db.work_items.find(query, {"_id": 0}).sort("created_at", -1).to_list(limit)
    return items


# Note: Static routes MUST come before dynamic routes with path parameters

@router.get("/work-items/merge-suggestions")
async def get_merge_suggestions(
    current_user: dict = Depends(get_admin_user)
):
    """Get all pending merge suggestions."""
    suggestions = await db.merge_suggestions.find({}, {"_id": 0}).sort("suggested_at", -1).to_list(50)
    return suggestions


@router.get("/work-items/{work_item_id}")
async def get_work_item(
    work_item_id: str,
    hydrate: bool = Query(default=True, description="Include full task details"),
    current_user: dict = Depends(get_admin_user)
):
    """Get a specific work item with optional task hydration."""
    if hydrate:
        work_item = await WorkAssignmentEngine.get_work_item_with_tasks(work_item_id)
    else:
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    return work_item


@router.patch("/work-items/{work_item_id}")
async def update_work_item(
    work_item_id: str,
    update_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """
    Update a work item.
    
    Allowed fields: status, priority, schedule_date, time_slot, notes
    """
    work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    allowed_fields = ["priority", "schedule_date", "time_slot", "notes"]
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    for field in allowed_fields:
        if field in update_data and update_data[field] is not None:
            update_fields[field] = update_data[field]
    
    # Handle status separately with validation
    if "status" in update_data:
        try:
            result = await WorkAssignmentEngine.update_status(
                work_item_id,
                update_data["status"],
                update_data.get("cancellation_reason", "")
            )
            return result
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    
    await db.work_items.update_one({"id": work_item_id}, {"$set": update_fields})
    
    result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    return result


@router.patch("/work-items/{work_item_id}/status")
async def update_work_item_status(
    work_item_id: str,
    status_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """Update work item status with validation."""
    try:
        result = await WorkAssignmentEngine.update_status(
            work_item_id,
            status_data.get("status"),
            status_data.get("reason", "")
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============== MERGE OPERATIONS ==============


@router.post("/work-items/merge")
async def merge_work_items(
    merge_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """
    Merge two work items.
    
    Body:
        source_id: str - Work item to merge FROM (will be cancelled)
        target_id: str - Work item to merge INTO (will receive all tasks)
    """
    source_id = merge_data.get("source_id")
    target_id = merge_data.get("target_id")
    
    if not source_id or not target_id:
        raise HTTPException(status_code=400, detail="source_id and target_id required")
    
    try:
        result = await WorkAssignmentEngine.merge_work_items(
            source_id=source_id,
            target_id=target_id,
            merged_by=current_user["user_id"]
        )
        return {"success": True, "merged_work_item": result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/work-items/{work_item_id}/split")
async def split_work_item(
    work_item_id: str,
    split_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """
    Split tasks from a work item into a new work item.
    
    Body:
        task_ids: List[str] - IDs of tasks to split out
        task_type: str - Type of tasks (booking, order, amc_visit)
    """
    try:
        new_work_item = await WorkAssignmentEngine.split_work_item(
            work_item_id=work_item_id,
            task_ids_to_split=split_data.get("task_ids", []),
            task_type=split_data.get("task_type", "booking"),
            split_by=current_user["user_id"]
        )
        return {"success": True, "new_work_item": new_work_item}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/merge-suggestions/{suggestion_id}")
async def dismiss_merge_suggestion(
    suggestion_id: str,
    current_user: dict = Depends(get_admin_user)
):
    """Dismiss a merge suggestion without merging."""
    result = await db.merge_suggestions.delete_one({"source_work_item_id": suggestion_id})
    if result.deleted_count == 0:
        # Try by target
        result = await db.merge_suggestions.delete_one({"target_work_item_id": suggestion_id})
    
    return {"success": True, "dismissed": result.deleted_count > 0}


# ============== STAFF ASSIGNMENT ==============

@router.get("/work-items/{work_item_id}/staff-recommendations")
async def get_staff_recommendations(
    work_item_id: str,
    role: str = Query(default="service", description="service, delivery, or both"),
    limit: int = Query(default=5, le=20),
    current_user: dict = Depends(get_admin_user)
):
    """Get smart staff recommendations for a work item."""
    try:
        recommendations = await StaffAvailabilityEngine.get_staff_recommendations(
            work_item_id=work_item_id,
            role=role,
            limit=limit
        )
        return {"recommendations": recommendations}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/work-items/{work_item_id}/assign")
async def assign_staff_to_work_item(
    work_item_id: str,
    assignment_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """
    Assign a staff member to a work item.
    
    Body:
        staff_id: str (required)
        role: str (service, delivery, both) - default: service
    """
    staff_id = assignment_data.get("staff_id")
    if not staff_id:
        raise HTTPException(status_code=400, detail="staff_id required")
    
    try:
        result = await StaffAvailabilityEngine.assign_staff_to_work_item(
            work_item_id=work_item_id,
            staff_id=staff_id,
            role=assignment_data.get("role", "service"),
            assigned_by=current_user["user_id"]
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/work-items/{work_item_id}/assign/{staff_id}")
async def remove_staff_from_work_item(
    work_item_id: str,
    staff_id: str,
    current_user: dict = Depends(get_admin_user)
):
    """Remove a staff member from a work item."""
    try:
        result = await StaffAvailabilityEngine.remove_staff_from_work_item(
            work_item_id=work_item_id,
            staff_id=staff_id
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============== STAFF AVAILABILITY ==============

@router.get("/staff/availability")
async def get_all_staff_availability(
    date: Optional[str] = None,
    include_offline: bool = False,
    current_user: dict = Depends(get_admin_user)
):
    """Get availability status for all staff members."""
    staff_status = await StaffAvailabilityEngine.get_all_staff_status(
        date=date,
        include_offline=include_offline
    )
    return {"staff": staff_status, "date": date or datetime.now(timezone.utc).strftime("%Y-%m-%d")}


@router.get("/staff/{staff_id}/availability")
async def get_staff_availability(
    staff_id: str,
    date: Optional[str] = None,
    current_user: dict = Depends(get_admin_user)
):
    """Get availability for a specific staff member."""
    try:
        availability = await StaffAvailabilityEngine.get_staff_availability(staff_id, date)
        return availability
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/staff/{staff_id}/availability")
async def update_staff_availability(
    staff_id: str,
    availability_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """
    Update staff availability settings.
    
    Body (all optional):
        status: str (free, busy, fully_occupied, on_leave, offline)
        leave_start: str (YYYY-MM-DD)
        leave_end: str (YYYY-MM-DD)
        max_daily_jobs: int
        current_location: {lat: float, lng: float}
        notes: str
    """
    try:
        result = await StaffAvailabilityEngine.update_availability(
            staff_id=staff_id,
            status=availability_data.get("status"),
            leave_start=availability_data.get("leave_start"),
            leave_end=availability_data.get("leave_end"),
            max_daily_jobs=availability_data.get("max_daily_jobs"),
            current_location=availability_data.get("current_location"),
            notes=availability_data.get("notes")
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/staff/{staff_id}/performance")
async def get_staff_performance(
    staff_id: str,
    days: int = Query(default=30, le=365),
    current_user: dict = Depends(get_admin_user)
):
    """Get staff performance metrics."""
    performance = await StaffAvailabilityEngine.get_staff_performance(staff_id, days)
    return performance


# ============== DAILY PLANNER (Shop Owner View) ==============

@router.get("/daily-planner")
async def get_daily_planner(
    date: Optional[str] = None,
    current_user: dict = Depends(get_admin_user)
):
    """
    Get daily planner view - work items grouped by area/location.
    
    This is the "Daily Planner" feature for Shop Owners.
    Groups work items by customer area for efficient route planning.
    """
    planner_date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    grouped = await WorkAssignmentEngine.get_daily_planner(planner_date)
    
    # Calculate summary stats
    total_items = sum(len(items) for items in grouped.values())
    assigned_count = 0
    pending_count = 0
    
    for area, items in grouped.items():
        for item in items:
            if item.get("staff_assignments"):
                assigned_count += 1
            else:
                pending_count += 1
    
    return {
        "date": planner_date,
        "areas": grouped,
        "summary": {
            "total_work_items": total_items,
            "assigned": assigned_count,
            "pending_assignment": pending_count,
            "areas_count": len(grouped)
        }
    }


# ============== STAFF DASHBOARD ENDPOINTS ==============

@router.get("/staff/my-work")
async def get_my_work_items(
    date: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(get_staff_user)
):
    """Get work items assigned to the current staff member."""
    items = await StaffAvailabilityEngine.get_staff_work_items(
        staff_id=current_user["user_id"],
        date=date,
        status=status
    )
    
    # Hydrate each item with task details
    hydrated_items = []
    for item in items:
        hydrated = await WorkAssignmentEngine.get_work_item_with_tasks(item["id"])
        if hydrated:
            hydrated_items.append(hydrated)
    
    return hydrated_items


@router.get("/staff/my-work/{work_item_id}")
async def get_my_work_item_detail(
    work_item_id: str,
    current_user: dict = Depends(get_staff_user)
):
    """Get detailed view of a work item for staff."""
    work_item = await WorkAssignmentEngine.get_work_item_with_tasks(work_item_id)
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    # Verify staff is assigned
    assigned_staff_ids = [a.get("staff_id") for a in work_item.get("staff_assignments", [])]
    if current_user["user_id"] not in assigned_staff_ids:
        raise HTTPException(status_code=403, detail="Not assigned to this work item")
    
    return work_item


@router.patch("/staff/my-work/{work_item_id}/start")
async def start_work(
    work_item_id: str,
    current_user: dict = Depends(get_staff_user)
):
    """Staff marks work as started (in_progress)."""
    work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    # Verify staff is assigned
    assigned_staff_ids = [a.get("staff_id") for a in work_item.get("staff_assignments", [])]
    if current_user["user_id"] not in assigned_staff_ids:
        raise HTTPException(status_code=403, detail="Not assigned to this work item")
    
    try:
        # Transition: confirmed -> in_progress
        if work_item["status"] in ["assigned", "confirmed"]:
            result = await WorkAssignmentEngine.update_status(work_item_id, "in_progress")
        else:
            result = await WorkAssignmentEngine.update_status(work_item_id, "in_progress")
        
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/staff/my-work/{work_item_id}/complete")
async def complete_work(
    work_item_id: str,
    completion_data: dict,
    current_user: dict = Depends(get_staff_user)
):
    """
    Staff marks work as completed.
    
    Body (optional):
        notes: str - Completion notes
        photos: List[str] - URLs of completion photos
    """
    work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    # Verify staff is assigned
    assigned_staff_ids = [a.get("staff_id") for a in work_item.get("staff_assignments", [])]
    if current_user["user_id"] not in assigned_staff_ids:
        raise HTTPException(status_code=403, detail="Not assigned to this work item")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Update completion data
    update_fields = {
        "completion_notes": completion_data.get("notes", ""),
        "completed_by": current_user["user_id"],
        "updated_at": now
    }
    
    if completion_data.get("photos"):
        update_fields["completion_photos"] = completion_data["photos"]
    
    await db.work_items.update_one({"id": work_item_id}, {"$set": update_fields})
    
    try:
        result = await WorkAssignmentEngine.update_status(work_item_id, "completed")
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/staff/my-availability")
async def get_my_availability(
    date: Optional[str] = None,
    current_user: dict = Depends(get_staff_user)
):
    """Get current staff member's availability."""
    try:
        availability = await StaffAvailabilityEngine.get_staff_availability(
            current_user["user_id"],
            date
        )
        return availability
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/staff/my-performance")
async def get_my_performance(
    days: int = Query(default=30, le=365),
    current_user: dict = Depends(get_staff_user)
):
    """Get current staff member's performance metrics."""
    performance = await StaffAvailabilityEngine.get_staff_performance(
        current_user["user_id"],
        days
    )
    return performance


# ============== AUTO-CREATE WORK ITEMS ==============

@router.post("/work-items/auto-create")
async def auto_create_work_item_from_task(
    task_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Automatically create or add to a work item when a new task is created.
    This endpoint is called internally after booking/order creation.
    
    Body:
        task_type: str (booking, order, amc_visit)
        task_id: str
        customer_id: str
        schedule_date: str (optional)
    """
    task_type = task_data.get("task_type")
    task_id = task_data.get("task_id")
    customer_id = task_data.get("customer_id")
    
    if not all([task_type, task_id, customer_id]):
        raise HTTPException(status_code=400, detail="task_type, task_id, and customer_id required")
    
    try:
        # Check for existing mergeable work item for same customer
        existing = await db.work_items.find_one({
            "customer_id": customer_id,
            "status": {"$in": ["created", "pending_assignment", "assigned"]},
        }, {"_id": 0})
        
        if existing:
            # Add to existing work item
            id_field = f"{task_type}_ids" if task_type != "amc_visit" else "amc_visit_ids"
            if task_type == "booking":
                id_field = "booking_ids"
            elif task_type == "order":
                id_field = "order_ids"
            
            current_ids = existing.get(id_field, [])
            if task_id not in current_ids:
                current_ids.append(task_id)
                await db.work_items.update_one(
                    {"id": existing["id"]},
                    {"$set": {
                        id_field: current_ids,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
            
            result = await db.work_items.find_one({"id": existing["id"]}, {"_id": 0})
            return {"action": "added_to_existing", "work_item": result}
        
        # Create new work item
        booking_ids = [task_id] if task_type == "booking" else []
        order_ids = [task_id] if task_type == "order" else []
        amc_visit_ids = [task_id] if task_type == "amc_visit" else []
        
        work_item, merge_suggestion = await WorkAssignmentEngine.create_work_item(
            customer_id=customer_id,
            booking_ids=booking_ids,
            order_ids=order_ids,
            amc_visit_ids=amc_visit_ids,
            schedule_date=task_data.get("schedule_date")
        )
        
        return {
            "action": "created_new",
            "work_item": work_item,
            "merge_suggestion": merge_suggestion
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============== CONFIGURATION ==============

@router.get("/work-config")
async def get_work_config(current_user: dict = Depends(get_admin_user)):
    """Get work assignment engine configuration."""
    config = await db.settings.find_one({"type": "work_config"}, {"_id": 0})
    
    if not config:
        config = {
            "type": "work_config",
            "merge_window_days": 3,
            "auto_create_work_items": True,
            "auto_merge_suggestions": True
        }
    
    return config


@router.put("/work-config")
async def update_work_config(
    config_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """Update work assignment engine configuration."""
    config = {
        "type": "work_config",
        "merge_window_days": config_data.get("merge_window_days", 3),
        "auto_create_work_items": config_data.get("auto_create_work_items", True),
        "auto_merge_suggestions": config_data.get("auto_merge_suggestions", True),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.settings.update_one(
        {"type": "work_config"},
        {"$set": config},
        upsert=True
    )
    
    return config
