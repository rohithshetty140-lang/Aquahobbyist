"""
Staff Management Router - Shop-specific Staff Management Foundation

TENANT SECURITY APPLIED:
- All staff operations are shop-scoped using central tenant authorization
- Owner can only manage staff for their own shop
- Staff can only view their own membership and assigned tasks
- Cross-shop staff management is blocked

Data Model (shop_staff):
{
    "id": str (UUID),
    "shop_id": str (UUID),
    "staff_id": str (UUID - references user),
    "role": str (employee, senior_staff, manager),
    "status": str (pending, active, inactive),
    "created_at": str (ISO datetime),
    "updated_at": str (ISO datetime),
    "created_by": str (user_id who added them),
    "created_by_name": str,
    "deactivated_at": str (ISO datetime, if inactive),
    "deactivated_by": str (user_id),
    "deactivation_reason": str
}

Critical Rules:
- Global user identity is preserved (users collection not modified with shop_id)
- Staff membership is shop-specific via shop_staff collection
- A user can be staff in multiple shops (different shop_staff records)
- Unique constraint: one active membership per user+shop combination
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Request
from database import db
from auth import (
    get_current_user, get_admin_user, get_staff_user,
    ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN
)
from shop_context import (
    get_admin_shop_context, get_staff_shop_context, get_shop_context,
    LEGACY_SHOP_ID
)
from datetime import datetime, timezone
from typing import Optional, List
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/staff", tags=["staff-management"])


# ============== DATA MODELS ==============

STAFF_ROLES = ["employee", "senior_staff", "manager"]
STAFF_STATUSES = ["pending", "active", "inactive"]


# ============== HELPER FUNCTIONS ==============

async def get_user_by_phone(phone: str) -> Optional[dict]:
    """Find user by phone number."""
    return await db.users.find_one({"phone": phone}, {"_id": 0})


async def get_user_by_id(user_id: str) -> Optional[dict]:
    """Find user by ID."""
    return await db.users.find_one({"id": user_id}, {"_id": 0})


async def get_shop_staff_membership(shop_id: str, staff_id: str) -> Optional[dict]:
    """Get specific staff membership for shop+user."""
    return await db.shop_staff.find_one(
        {"shop_id": shop_id, "staff_id": staff_id},
        {"_id": 0}
    )


async def get_active_staff_membership(shop_id: str, staff_id: str) -> Optional[dict]:
    """Get active staff membership only."""
    return await db.shop_staff.find_one(
        {"shop_id": shop_id, "staff_id": staff_id, "status": "active"},
        {"_id": 0}
    )


async def ensure_shop_staff_indexes():
    """Create necessary indexes for shop_staff collection."""
    try:
        # Unique compound index: one membership per user+shop
        await db.shop_staff.create_index(
            [("shop_id", 1), ("staff_id", 1)],
            unique=True,
            name="shop_staff_unique"
        )
        # Query efficiency indexes
        await db.shop_staff.create_index([("shop_id", 1), ("status", 1)], name="shop_status")
        await db.shop_staff.create_index([("staff_id", 1), ("status", 1)], name="staff_status")
        logger.info("shop_staff indexes ensured")
    except Exception as e:
        logger.warning(f"Index creation warning (may already exist): {e}")


# ============== OWNER ENDPOINTS: STAFF MANAGEMENT ==============

@router.get("")
async def list_shop_staff(
    request: Request,
    status: Optional[str] = Query(None, description="Filter by status: pending, active, inactive"),
    search: Optional[str] = Query(None, description="Search by name or phone"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    List staff members for the owner's shop.
    
    OWNER ONLY - Uses admin shop context for authorization.
    Returns staff with their details hydrated from users collection.
    """
    shop_id = shop_context["shop_id"]
    
    # Build query
    query = {"shop_id": shop_id}
    if status and status in STAFF_STATUSES:
        query["status"] = status
    
    # Count total
    total = await db.shop_staff.count_documents(query)
    
    # Fetch staff memberships
    skip = (page - 1) * page_size
    memberships = await db.shop_staff.find(query, {"_id": 0}).sort(
        "created_at", -1
    ).skip(skip).limit(page_size).to_list(page_size)
    
    # Hydrate with user details
    staff_list = []
    for membership in memberships:
        user = await get_user_by_id(membership["staff_id"])
        if user:
            staff_entry = {
                **membership,
                "staff_name": user.get("name", "Unknown"),
                "staff_phone": user.get("phone", ""),
                "staff_email": user.get("email", "")
            }
            
            # Apply search filter if provided
            if search:
                search_lower = search.lower()
                name_match = search_lower in staff_entry.get("staff_name", "").lower()
                phone_match = search_lower in staff_entry.get("staff_phone", "")
                if not (name_match or phone_match):
                    continue
            
            staff_list.append(staff_entry)
    
    return {
        "staff": staff_list,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
            "has_next": page * page_size < total,
            "has_prev": page > 1
        }
    }


@router.post("")
async def add_staff_to_shop(
    request: Request,
    staff_data: dict,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Add an existing user as staff to the shop.
    
    OWNER ONLY - Assigns existing Aquaworld user as staff.
    Does NOT create a new user or modify global user identity.
    
    Body:
        phone: str (required) - Phone number of existing user
        role: str (optional) - employee, senior_staff, manager (default: employee)
        
    Returns:
        Created staff membership record
    """
    from routers.staff_invitation_router import invite, InvitationInput
    return await invite(InvitationInput(**staff_data), shop_context)
    shop_id = shop_context["shop_id"]
    owner_id = shop_context["user_id"]
    
    phone = staff_data.get("phone")
    if not phone:
        raise HTTPException(status_code=400, detail="phone is required")
    
    role = staff_data.get("role", "employee")
    if role not in STAFF_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {STAFF_ROLES}")
    
    # Find user by phone
    user = await get_user_by_phone(phone)
    if not user:
        raise HTTPException(
            status_code=404, 
            detail="User not found. User must be registered in the app first."
        )
    
    staff_id = user["id"]
    
    # Check if already staff in this shop
    existing = await get_shop_staff_membership(shop_id, staff_id)
    if existing:
        if existing["status"] == "active":
            raise HTTPException(
                status_code=409, 
                detail="User is already active staff in this shop"
            )
        elif existing["status"] == "inactive":
            # Reactivate instead of creating duplicate
            now = datetime.now(timezone.utc).isoformat()
            await db.shop_staff.update_one(
                {"id": existing["id"]},
                {
                    "$set": {
                        "status": "active",
                        "role": role,
                        "updated_at": now,
                        "reactivated_at": now,
                        "reactivated_by": owner_id
                    },
                    "$unset": {
                        "deactivated_at": "",
                        "deactivated_by": "",
                        "deactivation_reason": ""
                    }
                }
            )
            updated = await get_shop_staff_membership(shop_id, staff_id)
            return {
                "message": f"Staff membership reactivated for {user['name']}",
                "staff_membership": updated,
                "reactivated": True
            }
        elif existing["status"] == "pending":
            raise HTTPException(
                status_code=409,
                detail="User already has a pending staff request for this shop"
            )
    
    # Get owner name
    owner = await get_user_by_id(owner_id)
    owner_name = owner.get("name", "Unknown") if owner else "Unknown"
    
    # Create staff membership
    now = datetime.now(timezone.utc).isoformat()
    membership_id = str(uuid.uuid4())
    
    membership = {
        "id": membership_id,
        "shop_id": shop_id,
        "staff_id": staff_id,
        "role": role,
        "status": "active",  # Owner-initiated = direct activation
        "created_at": now,
        "updated_at": now,
        "created_by": owner_id,
        "created_by_name": owner_name
    }
    
    try:
        await db.shop_staff.insert_one(membership)
    except Exception as e:
        if "duplicate key" in str(e).lower():
            raise HTTPException(status_code=409, detail="Staff membership already exists")
        raise
    
    # Ensure employee role on user (if not already)
    if ROLE_EMPLOYEE not in user.get("roles", []):
        await db.users.update_one(
            {"id": staff_id},
            {"$addToSet": {"roles": ROLE_EMPLOYEE}}
        )
    
    membership.pop("_id", None)
    
    return {
        "message": f"Successfully added {user['name']} as staff",
        "staff_membership": {
            **membership,
            "staff_name": user.get("name"),
            "staff_phone": user.get("phone")
        },
        "reactivated": False
    }


@router.get("/{staff_membership_id}")
async def get_staff_details(
    staff_membership_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Get detailed staff membership information.
    
    OWNER ONLY - View staff details for their shop.
    """
    shop_id = shop_context["shop_id"]
    
    # Find membership by ID and shop (tenant isolation)
    membership = await db.shop_staff.find_one(
        {"id": staff_membership_id, "shop_id": shop_id},
        {"_id": 0}
    )
    
    if not membership:
        raise HTTPException(status_code=404, detail="Staff membership not found")
    
    # Hydrate user details
    user = await get_user_by_id(membership["staff_id"])
    if user:
        membership["staff_name"] = user.get("name", "Unknown")
        membership["staff_phone"] = user.get("phone", "")
        membership["staff_email"] = user.get("email", "")
    
    # Get work stats for this staff in this shop
    work_stats = await db.work_items.aggregate([
        {"$match": {
            "shop_id": shop_id,
            "staff_assignments.staff_id": membership["staff_id"]
        }},
        {"$group": {
            "_id": "$status",
            "count": {"$sum": 1}
        }}
    ]).to_list(20)
    
    membership["work_stats"] = {item["_id"]: item["count"] for item in work_stats}
    
    return membership


@router.patch("/{staff_membership_id}/activate")
async def activate_staff(
    staff_membership_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Activate a staff membership.
    
    OWNER ONLY - Activate pending or inactive staff.
    """
    raise HTTPException(410, detail="Send a new invitation; staff acceptance is required to reactivate membership.")
    shop_id = shop_context["shop_id"]
    owner_id = shop_context["user_id"]
    
    membership = await db.shop_staff.find_one(
        {"id": staff_membership_id, "shop_id": shop_id},
        {"_id": 0}
    )
    
    if not membership:
        raise HTTPException(status_code=404, detail="Staff membership not found")
    
    if membership["status"] == "active":
        raise HTTPException(status_code=400, detail="Staff is already active")
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.shop_staff.update_one(
        {"id": staff_membership_id},
        {
            "$set": {
                "status": "active",
                "updated_at": now,
                "activated_at": now,
                "activated_by": owner_id
            },
            "$unset": {
                "deactivated_at": "",
                "deactivated_by": "",
                "deactivation_reason": ""
            }
        }
    )
    
    # Ensure employee role
    user = await get_user_by_id(membership["staff_id"])
    if user and ROLE_EMPLOYEE not in user.get("roles", []):
        await db.users.update_one(
            {"id": membership["staff_id"]},
            {"$addToSet": {"roles": ROLE_EMPLOYEE}}
        )
    
    return {
        "message": "Staff activated successfully",
        "staff_membership_id": staff_membership_id,
        "new_status": "active"
    }


@router.patch("/{staff_membership_id}/deactivate")
async def deactivate_staff(
    staff_membership_id: str,
    request: Request,
    deactivation_data: dict = None,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Deactivate a staff membership.
    
    OWNER ONLY - Deactivate active staff. Does not delete the record.
    
    Body (optional):
        reason: str - Reason for deactivation
    """
    shop_id = shop_context["shop_id"]
    owner_id = shop_context["user_id"]
    
    membership = await db.shop_staff.find_one(
        {"id": staff_membership_id, "shop_id": shop_id},
        {"_id": 0}
    )
    
    if not membership:
        raise HTTPException(status_code=404, detail="Staff membership not found")
    
    if membership["status"] == "inactive":
        raise HTTPException(status_code=400, detail="Staff is already inactive")
    
    now = datetime.now(timezone.utc).isoformat()
    reason = (deactivation_data or {}).get("reason", "")
    
    from services.staff_membership import archive_membership, staff_operation_lock
    async with staff_operation_lock(membership["staff_id"]):
        await archive_membership(membership, owner_id, reason or "owner_ended_membership")
    
    return {
        "message": "Staff deactivated successfully",
        "staff_membership_id": staff_membership_id,
        "new_status": "inactive"
    }


# ============== STAFF ENDPOINTS: VIEW OWN MEMBERSHIP & TASKS ==============

@router.get("/my/membership")
async def get_my_staff_membership(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Get current user's staff memberships across all shops.
    
    STAFF VIEW - Shows all shops where user is staff.
    """
    user_id = current_user["user_id"]
    
    # Get all memberships for this user
    memberships = await db.shop_staff.find(
        {"staff_id": user_id},
        {"_id": 0}
    ).to_list(50)
    
    # Hydrate shop details
    result = []
    for membership in memberships:
        shop = await db.shops.find_one(
            {"id": membership["shop_id"]},
            {"_id": 0, "id": 1, "name": 1, "address": 1, "city": 1}
        )
        if shop:
            result.append({
                **membership,
                "shop_name": shop.get("name", "Unknown"),
                "shop_address": shop.get("address", ""),
                "shop_city": shop.get("city", "")
            })
    
    return {
        "memberships": result,
        "active_count": len([m for m in result if m.get("status") == "active"])
    }


@router.get("/my/tasks")
async def get_my_assigned_tasks(
    request: Request,
    status: Optional[str] = Query(None, description="Filter by task status"),
    date: Optional[str] = Query(None, description="Filter by schedule date (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Get tasks assigned to current staff member for the active shop.
    
    STAFF VIEW - Uses staff shop context for authorization.
    Only shows tasks from authorized shop where staff has active membership.
    """
    shop_id = shop_context["shop_id"]
    staff_id = shop_context["user_id"]
    
    # Verify active membership
    membership = await get_active_staff_membership(shop_id, staff_id)
    if not membership:
        raise HTTPException(status_code=403, detail="You don't have active staff membership for this shop")
    
    # Build query
    query = {
        "shop_id": shop_id,
        "staff_assignments.staff_id": staff_id,
        "is_archived": {"$ne": True}
    }
    
    if status:
        query["status"] = status
    if date:
        query["schedule_date"] = date
    
    # Count total
    total = await db.work_items.count_documents(query)
    
    # Fetch work items
    skip = (page - 1) * page_size
    work_items = await db.work_items.find(query, {"_id": 0}).sort(
        [("schedule_date", 1), ("priority", -1), ("created_at", -1)]
    ).skip(skip).limit(page_size).to_list(page_size)
    
    # Hydrate customer and tank details for list view
    for item in work_items:
        customer = await db.users.find_one(
            {"id": item.get("customer_id")},
            {"_id": 0, "name": 1, "phone": 1, "address": 1}
        )
        if customer:
            item["customer_name"] = customer.get("name", "Unknown")
            item["customer_phone"] = customer.get("phone", "")
            item["customer_address"] = customer.get("address", "")
        
        # Hydrate tank summary for list view
        if item.get("tank_id"):
            tank = await db.user_tanks.find_one(
                {"id": item["tank_id"]},
                {"_id": 0, "name": 1, "size_liters": 1}
            )
            if tank:
                item["tank_name"] = tank.get("name", "")
                item["tank_size"] = tank.get("size_liters")
    
    return {
        "tasks": work_items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
            "has_next": page * page_size < total,
            "has_prev": page > 1
        }
    }


@router.get("/my/tasks/{work_item_id}")
async def get_my_task_detail(
    work_item_id: str,
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Get detail of a specific task assigned to staff.
    
    STAFF VIEW - Only shows task if assigned to this staff member.
    """
    shop_id = shop_context["shop_id"]
    staff_id = shop_context["user_id"]
    
    # Find task with tenant isolation AND staff assignment check
    work_item = await db.work_items.find_one(
        {
            "id": work_item_id,
            "shop_id": shop_id,
            "staff_assignments.staff_id": staff_id
        },
        {"_id": 0}
    )
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Task not found or not assigned to you")
    
    # Hydrate customer details
    customer = await db.users.find_one(
        {"id": work_item.get("customer_id")},
        {"_id": 0, "name": 1, "phone": 1, "address": 1, "city": 1}
    )
    if customer:
        work_item["customer_name"] = customer.get("name", "Unknown")
        work_item["customer_phone"] = customer.get("phone", "")
        work_item["customer_address"] = customer.get("address", "")
        work_item["customer_city"] = customer.get("city", "")
    
    # Hydrate tank details if present
    if work_item.get("tank_id"):
        tank = await db.user_tanks.find_one(
            {"id": work_item["tank_id"]},
            {"_id": 0}
        )
        if tank:
            work_item["tank"] = tank
            work_item["customer_note"] = tank.get("notes", "")
        shop_note = await db.tank_shop_notes.find_one({"tank_id": work_item["tank_id"], "shop_id": shop_id}, {"_id": 0, "shop_note": 1})
        work_item["shop_notes"] = shop_note.get("shop_note", "") if shop_note else ""
    
    return work_item


@router.patch("/my/tasks/{work_item_id}/status")
async def update_my_task_status(
    work_item_id: str,
    status_data: dict,
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Update status of a task assigned to staff.
    
    STAFF VIEW - Staff can update status of their assigned tasks.
    
    Body:
        status: str (required) - New status
        notes: str (optional) - Notes about status change
        completion_reason: str (optional) - Reason if marking incomplete/cancelled
    """
    from models.work_item import can_transition, WorkItemStatus
    
    shop_id = shop_context["shop_id"]
    staff_id = shop_context["user_id"]
    
    new_status = status_data.get("status")
    if not new_status:
        raise HTTPException(status_code=400, detail="status is required")
    
    # Validate status value
    valid_statuses = ["assigned", "in_progress", "completed", "not_completed"]
    if new_status not in valid_statuses:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )
    
    # Find task with tenant isolation AND staff assignment check
    work_item = await db.work_items.find_one(
        {
            "id": work_item_id,
            "shop_id": shop_id,
            "staff_assignments.staff_id": staff_id
        },
        {"_id": 0}
    )
    
    if not work_item:
        raise HTTPException(status_code=404, detail="Task not found or not assigned to you")
    
    current_status = work_item.get("status", "created")
    if new_status == "not_completed":
        reason = status_data.get("completion_reason")
        if reason not in ["customer_unavailable", "customer_reschedule", "material_unavailable", "access_issue", "fish_sick", "other"]:
            raise HTTPException(400, detail="A valid not-completed reason is required")
        if reason == "other" and not (status_data.get("notes") or "").strip():
            raise HTTPException(400, detail="An explanation is required for Other")
    
    # Assigned staff may correct any day; no age or transition-window restriction.
    if work_item.get("is_archived"):
        raise HTTPException(404, detail="Task is archived")
    
    # Get staff name
    staff = await get_user_by_id(staff_id)
    staff_name = staff.get("name", "Unknown") if staff else "Unknown"
    
    # Create audit entry
    now = datetime.now(timezone.utc).isoformat()
    audit_entry = {
        "action": "status_change",
        "timestamp": now,
        "user_id": staff_id,
        "user_name": staff_name,
        "user_role": "staff",
        "old_value": current_status,
        "new_value": new_status,
        "details": status_data.get("notes", "")
    }
    
    update_fields = {
        "status": new_status,
        "updated_at": now,
        "completed_at": now if new_status in ["completed", "not_completed"] else None,
        "completion_reason": status_data.get("completion_reason") if new_status == "not_completed" else None
    }
    
    # Add completion reason if provided
    if status_data.get("completion_reason"):
        update_fields["completion_reason"] = status_data["completion_reason"]
    
    # Add notes if provided
    if status_data.get("notes"):
        update_fields["staff_notes"] = status_data["notes"]
    
    result = await db.work_items.update_one(
        {"id": work_item_id, "shop_id": shop_id, "status": current_status, "staff_assignments.staff_id": staff_id, "version": work_item.get("version")},
        {
            "$set": update_fields,
            "$push": {"activity_log": audit_entry},
            "$inc": {"version": 1}
        }
    )
    if not result.modified_count:
        raise HTTPException(409, detail="Task changed. Refresh before updating.")
    from services.transaction_tasks import sync_task_bookings
    await sync_task_bookings(work_item, new_status, staff_id)
    
    return {
        "message": f"Task status updated to {new_status}",
        "work_item_id": work_item_id,
        "old_status": current_status,
        "new_status": new_status
    }


# ============== UTILITY: VALIDATE STAFF FOR TASK ASSIGNMENT ==============

@router.get("/validate/{staff_id}")
async def validate_staff_for_assignment(
    staff_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Validate that a staff member can be assigned tasks in this shop.
    
    OWNER USE - Check before assigning staff to work items.
    """
    shop_id = shop_context["shop_id"]
    
    # Check shop_staff membership
    membership = await get_active_staff_membership(shop_id, staff_id)
    
    user = await get_user_by_id(staff_id)
    if membership:
        return {
            "valid": True,
            "staff_id": staff_id,
            "staff_name": user.get("name", "Unknown") if user else "Unknown",
            "shop_id": shop_id,
            "membership_type": "shop_staff",
            "role": membership.get("role", "employee")
        }
    
    return {
        "valid": False,
        "staff_id": staff_id,
        "shop_id": shop_id,
        "reason": "User is not active staff in this shop"
    }


# ============== INITIALIZATION ==============

# Ensure indexes on module load
import asyncio
try:
    loop = asyncio.get_event_loop()
    if loop.is_running():
        loop.create_task(ensure_shop_staff_indexes())
    else:
        loop.run_until_complete(ensure_shop_staff_indexes())
except Exception as e:
    logger.warning(f"Could not ensure indexes on startup: {e}")
