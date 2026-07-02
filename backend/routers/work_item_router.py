"""
Work Item Router - API endpoints for the Unified Work Assignment Engine.

Enterprise Features:
1. Human-readable IDs (WI-000001)
2. Optimistic locking (version field)
3. Complete audit trail
4. Soft delete (archive only)
5. Pagination, search, filters, sorting on all list endpoints
6. Notification triggers
7. Timeline/Activity log access
"""
from fastapi import APIRouter, HTTPException, Depends, Query, Request
from database import db
from auth import get_current_user, get_admin_user, get_staff_user
from services.work_assignment_engine import WorkAssignmentEngine
from services.staff_availability_engine import StaffAvailabilityEngine
from datetime import datetime, timezone
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["work-items"])


def get_user_context(current_user: dict, request: Request = None) -> dict:
    """Extract user context for audit logging."""
    return {
        "user_id": current_user.get("user_id", "unknown"),
        "user_name": current_user.get("user_name", "Unknown"),
        "user_role": current_user.get("active_role", current_user.get("roles", ["unknown"])[0] if current_user.get("roles") else "unknown")
    }


def get_request_metadata(request: Request) -> tuple:
    """Extract IP and user agent from request."""
    ip_address = request.client.host if request and request.client else None
    user_agent = request.headers.get("user-agent") if request else None
    return ip_address, user_agent


# ============== WORK ITEM CRUD ==============

@router.post("/work-items")
async def create_work_item(
    work_item_data: dict,
    request: Request,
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
        work_item: Created work item with human-readable ID (WI-000001)
        merge_suggestion: If a merge is suggested (null otherwise)
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    # Get user name from DB
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    try:
        work_item, merge_suggestion = await WorkAssignmentEngine.create_work_item(
            customer_id=work_item_data.get("customer_id"),
            created_by_user=user_context,
            shop_id=work_item_data.get("shop_id"),
            booking_ids=work_item_data.get("booking_ids", []),
            order_ids=work_item_data.get("order_ids", []),
            amc_visit_ids=work_item_data.get("amc_visit_ids", []),
            schedule_date=work_item_data.get("schedule_date"),
            time_slot=work_item_data.get("time_slot"),
            priority=work_item_data.get("priority", "normal"),
            notes=work_item_data.get("notes", ""),
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return {
            "work_item": work_item,
            "merge_suggestion": merge_suggestion
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/work-items/merge-suggestions")
async def get_merge_suggestions(
    current_user: dict = Depends(get_admin_user)
):
    """Get all pending merge suggestions."""
    suggestions = await db.merge_suggestions.find({}, {"_id": 0}).sort("suggested_at", -1).to_list(50)
    return suggestions


@router.get("/work-items")
async def get_work_items(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    date: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    customer_id: Optional[str] = None,
    staff_id: Optional[str] = None,
    search: Optional[str] = None,
    include_archived: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc", regex="^(asc|desc)$"),
    current_user: dict = Depends(get_admin_user)
):
    """
    Get work items with pagination, search, filters, and sorting.
    
    Query params:
        status: Filter by status
        priority: Filter by priority
        date: Filter by exact schedule date
        date_from: Filter by schedule date >= 
        date_to: Filter by schedule date <=
        customer_id: Filter by customer
        staff_id: Filter by assigned staff
        search: Search in work_item_number, customer_name, phone, notes
        include_archived: Include archived work items
        page: Page number (default 1)
        page_size: Items per page (default 20, max 100)
        sort_by: Field to sort by
        sort_order: asc or desc
    """
    if search:
        filters = {
            "status": status,
            "priority": priority,
            "date_from": date_from or date,
            "date_to": date_to or date,
            "staff_id": staff_id,
            "customer_id": customer_id
        }
        filters = {k: v for k, v in filters.items() if v}
        
        result = await WorkAssignmentEngine.search_work_items(
            search_query=search,
            filters=filters,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=-1 if sort_order == "desc" else 1
        )
    else:
        result = await WorkAssignmentEngine.get_pending_work_items(
            status=status,
            date=date,
            include_archived=include_archived,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=-1 if sort_order == "desc" else 1
        )
    
    return result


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


@router.get("/work-items/{work_item_id}/timeline")
async def get_work_item_timeline(
    work_item_id: str,
    current_user: dict = Depends(get_admin_user)
):
    """Get the complete activity timeline for a work item."""
    work_item = await db.work_items.find_one(
        {"id": work_item_id}, 
        {"_id": 0, "activity_log": 1, "work_item_number": 1, "staff_assignment_history": 1}
    )
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    return {
        "work_item_number": work_item.get("work_item_number"),
        "activity_log": work_item.get("activity_log", []),
        "staff_assignment_history": work_item.get("staff_assignment_history", [])
    }


@router.patch("/work-items/{work_item_id}")
async def update_work_item(
    work_item_id: str,
    update_data: dict,
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """
    Update a work item with optimistic locking.
    
    Body:
        version: int (REQUIRED for optimistic locking)
        priority: str (optional)
        schedule_date: str (optional)
        time_slot: str (optional)
        notes: str (optional)
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    if work_item.get("is_archived"):
        raise HTTPException(status_code=400, detail="Cannot update archived work item")
    
    # Optimistic locking check
    expected_version = update_data.get("version")
    if expected_version is not None:
        current_version = work_item.get("version", 1)
        if current_version != expected_version:
            raise HTTPException(
                status_code=409,
                detail=f"Conflict: Work item was modified by another user. Expected version {expected_version}, current {current_version}. Please refresh."
            )
    
    allowed_fields = ["priority", "schedule_date", "time_slot", "notes"]
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    audit_entries = []
    
    from models.work_item import AuditAction
    
    for field in allowed_fields:
        if field in update_data and update_data[field] is not None:
            old_value = work_item.get(field)
            new_value = update_data[field]
            
            if old_value != new_value:
                update_fields[field] = new_value
                
                action = AuditAction.PRIORITY_CHANGE.value if field == "priority" else \
                         AuditAction.SCHEDULE_CHANGE.value if field in ["schedule_date", "time_slot"] else \
                         AuditAction.NOTES_UPDATED.value
                
                audit_entries.append(WorkAssignmentEngine.create_audit_entry(
                    action=action,
                    user_id=user_context["user_id"],
                    user_name=user_context["user_name"],
                    user_role=user_context["user_role"],
                    old_value=old_value,
                    new_value=new_value,
                    details=f"{field} updated",
                    ip_address=ip_address,
                    user_agent=user_agent
                ))
    
    if audit_entries:
        await db.work_items.update_one(
            {"id": work_item_id},
            {
                "$set": update_fields,
                "$push": {"activity_log": {"$each": audit_entries}},
                "$inc": {"version": 1}
            }
        )
    
    result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    return result


@router.patch("/work-items/{work_item_id}/status")
async def update_work_item_status(
    work_item_id: str,
    status_data: dict,
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """
    Update work item status with validation and optimistic locking.
    
    Body:
        status: str (required)
        reason: str (optional, for cancellation)
        version: int (optional, for optimistic locking)
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    try:
        result = await WorkAssignmentEngine.update_status(
            work_item_id,
            status_data.get("status"),
            user_context,
            reason=status_data.get("reason", ""),
            expected_version=status_data.get("version"),
            ip_address=ip_address,
            user_agent=user_agent
        )
        return result
    except ValueError as e:
        if "Conflict" in str(e):
            raise HTTPException(status_code=409, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


# ============== SOFT DELETE / ARCHIVE ==============

@router.post("/work-items/{work_item_id}/archive")
async def archive_work_item(
    work_item_id: str,
    archive_data: dict,
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """
    Archive a work item (soft delete).
    
    Body:
        reason: str (optional)
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    try:
        result = await WorkAssignmentEngine.archive_work_item(
            work_item_id,
            user_context,
            reason=archive_data.get("reason", ""),
            ip_address=ip_address,
            user_agent=user_agent
        )
        return {"success": True, "work_item": result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/work-items/{work_item_id}/restore")
async def restore_work_item(
    work_item_id: str,
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """Restore an archived work item."""
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    try:
        result = await WorkAssignmentEngine.restore_work_item(
            work_item_id,
            user_context,
            ip_address=ip_address,
            user_agent=user_agent
        )
        return {"success": True, "work_item": result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============== MERGE OPERATIONS ==============

@router.post("/work-items/merge")
async def merge_work_items(
    merge_data: dict,
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """
    Merge two work items. Source is archived, target receives all tasks.
    
    Body:
        source_id: str - Work item to merge FROM (will be archived)
        target_id: str - Work item to merge INTO
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    source_id = merge_data.get("source_id")
    target_id = merge_data.get("target_id")
    
    if not source_id or not target_id:
        raise HTTPException(status_code=400, detail="source_id and target_id required")
    
    try:
        result = await WorkAssignmentEngine.merge_work_items(
            source_id=source_id,
            target_id=target_id,
            merged_by_user=user_context,
            ip_address=ip_address,
            user_agent=user_agent
        )
        return {"success": True, "merged_work_item": result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/work-items/{work_item_id}/split")
async def split_work_item(
    work_item_id: str,
    split_data: dict,
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """
    Split tasks from a work item into a new work item.
    
    Body:
        task_ids: List[str] - IDs of tasks to split out
        task_type: str - Type of tasks (booking, order, amc_visit)
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    try:
        new_work_item = await WorkAssignmentEngine.split_work_item(
            work_item_id=work_item_id,
            task_ids_to_split=split_data.get("task_ids", []),
            task_type=split_data.get("task_type", "booking"),
            split_by_user=user_context,
            ip_address=ip_address,
            user_agent=user_agent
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
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """
    Assign a staff member to a work item with audit trail.
    
    Body:
        staff_id: str (required)
        role: str (service, delivery, both) - default: service
        version: int (optional, for optimistic locking)
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    staff_id = assignment_data.get("staff_id")
    if not staff_id:
        raise HTTPException(status_code=400, detail="staff_id required")
    
    try:
        result = await StaffAvailabilityEngine.assign_staff_to_work_item(
            work_item_id=work_item_id,
            staff_id=staff_id,
            role=assignment_data.get("role", "service"),
            assigned_by_user=user_context,
            expected_version=assignment_data.get("version"),
            ip_address=ip_address,
            user_agent=user_agent
        )
        return result
    except ValueError as e:
        if "Conflict" in str(e):
            raise HTTPException(status_code=409, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/work-items/{work_item_id}/assign/{staff_id}")
async def remove_staff_from_work_item(
    work_item_id: str,
    staff_id: str,
    request: Request,
    reason: str = Query(default=""),
    version: int = Query(default=None),
    current_user: dict = Depends(get_admin_user)
):
    """Remove a staff member from a work item with audit trail."""
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    try:
        result = await StaffAvailabilityEngine.remove_staff_from_work_item(
            work_item_id=work_item_id,
            staff_id=staff_id,
            removed_by_user=user_context,
            reason=reason,
            expected_version=version,
            ip_address=ip_address,
            user_agent=user_agent
        )
        return result
    except ValueError as e:
        if "Conflict" in str(e):
            raise HTTPException(status_code=409, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


# ============== STAFF AVAILABILITY ==============

@router.get("/staff/availability")
async def get_all_staff_availability(
    date: Optional[str] = None,
    include_offline: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    current_user: dict = Depends(get_admin_user)
):
    """Get availability status for all staff members with pagination."""
    result = await StaffAvailabilityEngine.get_all_staff_status(
        date=date,
        include_offline=include_offline,
        page=page,
        page_size=page_size
    )
    return result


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
    """Update staff availability settings."""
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
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    current_user: dict = Depends(get_admin_user)
):
    """
    Get daily planner view - work items grouped by area/location with pagination.
    """
    planner_date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    result = await WorkAssignmentEngine.get_daily_planner(
        planner_date,
        page=page,
        page_size=page_size
    )
    
    return result


# ============== STAFF DASHBOARD ENDPOINTS ==============

@router.get("/staff/my-work")
async def get_my_work_items(
    date: Optional[str] = None,
    status: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(get_staff_user)
):
    """Get work items assigned to the current staff member with pagination."""
    result = await StaffAvailabilityEngine.get_staff_work_items(
        staff_id=current_user["user_id"],
        date=date,
        status=status,
        page=page,
        page_size=page_size
    )
    
    # Hydrate each item with task details
    hydrated_items = []
    for item in result.get("items", []):
        hydrated = await WorkAssignmentEngine.get_work_item_with_tasks(item["id"])
        if hydrated:
            hydrated_items.append(hydrated)
    
    result["items"] = hydrated_items
    return result


@router.get("/staff/my-work/{work_item_id}")
async def get_my_work_item_detail(
    work_item_id: str,
    current_user: dict = Depends(get_staff_user)
):
    """Get detailed view of a work item for staff."""
    work_item = await WorkAssignmentEngine.get_work_item_with_tasks(work_item_id)
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    assigned_staff_ids = [a.get("staff_id") for a in work_item.get("staff_assignments", [])]
    if current_user["user_id"] not in assigned_staff_ids:
        raise HTTPException(status_code=403, detail="Not assigned to this work item")
    
    return work_item


@router.patch("/staff/my-work/{work_item_id}/start")
async def start_work(
    work_item_id: str,
    request: Request,
    current_user: dict = Depends(get_staff_user)
):
    """Staff marks work as started (in_progress)."""
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    assigned_staff_ids = [a.get("staff_id") for a in work_item.get("staff_assignments", [])]
    if current_user["user_id"] not in assigned_staff_ids:
        raise HTTPException(status_code=403, detail="Not assigned to this work item")
    
    try:
        result = await WorkAssignmentEngine.update_status(
            work_item_id, 
            "in_progress",
            user_context,
            ip_address=ip_address,
            user_agent=user_agent
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/staff/my-work/{work_item_id}/complete")
async def complete_work(
    work_item_id: str,
    completion_data: dict,
    request: Request,
    current_user: dict = Depends(get_staff_user)
):
    """
    Staff marks work as completed with audit trail.
    
    Body (optional):
        notes: str - Completion notes
        photos: List[str] - URLs of completion photos
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    assigned_staff_ids = [a.get("staff_id") for a in work_item.get("staff_assignments", [])]
    if current_user["user_id"] not in assigned_staff_ids:
        raise HTTPException(status_code=403, detail="Not assigned to this work item")
    
    now = datetime.now(timezone.utc).isoformat()
    
    from models.work_item import AuditAction
    
    completion_audit = WorkAssignmentEngine.create_audit_entry(
        action=AuditAction.COMPLETION.value,
        user_id=user_context["user_id"],
        user_name=user_context["user_name"],
        user_role=user_context["user_role"],
        old_value=None,
        new_value={
            "notes": completion_data.get("notes", ""),
            "photos_count": len(completion_data.get("photos", []))
        },
        details="Work completed by staff",
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    update_fields = {
        "completion_notes": completion_data.get("notes", ""),
        "completed_by": current_user["user_id"],
        "updated_at": now
    }
    
    if completion_data.get("photos"):
        update_fields["completion_photos"] = completion_data["photos"]
    
    await db.work_items.update_one(
        {"id": work_item_id},
        {
            "$set": update_fields,
            "$push": {"activity_log": completion_audit},
            "$inc": {"version": 1}
        }
    )
    
    try:
        result = await WorkAssignmentEngine.update_status(
            work_item_id, 
            "completed",
            user_context,
            ip_address=ip_address,
            user_agent=user_agent
        )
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


# ============== ADD TASKS TO WORK ITEM ==============

@router.post("/work-items/{work_item_id}/tasks")
async def add_task_to_work_item(
    work_item_id: str,
    task_data: dict,
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """
    Add a task (booking, order, AMC visit) to an existing work item.
    
    Body:
        task_type: str (booking, order, amc_visit)
        task_id: str
    """
    ip_address, user_agent = get_request_metadata(request)
    user_context = get_user_context(current_user, request)
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "name": 1})
    if user:
        user_context["user_name"] = user.get("name", "Unknown")
    
    task_type = task_data.get("task_type")
    task_id = task_data.get("task_id")
    
    if not task_type or not task_id:
        raise HTTPException(status_code=400, detail="task_type and task_id required")
    
    work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    if not work_item:
        raise HTTPException(status_code=404, detail="Work item not found")
    
    if work_item.get("is_archived"):
        raise HTTPException(status_code=400, detail="Cannot add tasks to archived work item")
    
    # Validate unique constraint
    is_valid, error_msg = await WorkAssignmentEngine.validate_unique_task_assignment(
        booking_ids=[task_id] if task_type == "booking" else [],
        order_ids=[task_id] if task_type == "order" else [],
        amc_visit_ids=[task_id] if task_type == "amc_visit" else [],
        exclude_work_item_id=work_item_id
    )
    
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Determine field
    if task_type == "booking":
        id_field = "booking_ids"
    elif task_type == "order":
        id_field = "order_ids"
    else:
        id_field = "amc_visit_ids"
    
    current_ids = work_item.get(id_field, [])
    if task_id in current_ids:
        return work_item  # Already added
    
    current_ids.append(task_id)
    
    from models.work_item import AuditAction
    
    audit_entry = WorkAssignmentEngine.create_audit_entry(
        action=AuditAction.TASK_ADDED.value,
        user_id=user_context["user_id"],
        user_name=user_context["user_name"],
        user_role=user_context["user_role"],
        old_value=None,
        new_value={"task_type": task_type, "task_id": task_id},
        details=f"Added {task_type} {task_id} to work item",
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    await db.work_items.update_one(
        {"id": work_item_id},
        {
            "$set": {id_field: current_ids, "updated_at": datetime.now(timezone.utc).isoformat()},
            "$push": {"activity_log": audit_entry},
            "$inc": {"version": 1}
        }
    )
    
    result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
    return result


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
