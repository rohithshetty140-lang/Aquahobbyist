"""
Attendance Router - Staff Attendance API Endpoints

TENANT SECURITY:
- All endpoints use centralized shop_context authorization
- Staff can only view/manage own attendance
- Owner can view shop attendance and make corrections
- Super Admin follows existing authorization rules
- shop_id and staff_id derived server-side, never from request body

CONCURRENCY PROTECTION:
- Check-in/check-out use atomic MongoDB operations
- Duplicate simultaneous requests are safely rejected

TIMESTAMP RULES:
- Server UTC is the only source of truth
- Device/client time is NEVER trusted
- Shop timezone determines local attendance date
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Request
from database import db
from auth import get_current_user, get_admin_user, get_staff_user, get_super_admin
from shop_context import (
    get_admin_shop_context, get_staff_shop_context, get_shop_context
)
from services.attendance_service import AttendanceService, COMMON_TIMEZONES
from datetime import datetime, timezone
from typing import Optional
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/attendance", tags=["attendance"])


# ============== HELPER: Get active staff membership ==============

async def verify_active_staff_membership(user_id: str, shop_id: str) -> dict:
    """Verify staff has active membership in shop."""
    # Check shop_staff collection
    membership = await db.shop_staff.find_one(
        {"shop_id": shop_id, "staff_id": user_id, "status": "active"},
        {"_id": 0}
    )
    
    if membership:
        return membership
    if await db.shop_staff.find_one({"shop_id": shop_id, "staff_id": user_id}, {"_id": 0, "id": 1}):
        return None
    
    return None


# ============== STAFF ENDPOINTS ==============

@router.post("/check-in")
async def staff_check_in(
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Staff check-in.
    
    RULES:
    - Authenticated active staff only
    - Must have active shop_staff membership
    - shop_id from authorized context (never request body)
    - Server UTC timestamp only
    - Creates/updates today's attendance record
    - Rejects if already checked in
    """
    staff_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    # Verify active membership
    membership = await verify_active_staff_membership(staff_id, shop_id)
    if not membership:
        raise HTTPException(
            status_code=403,
            detail="You don't have active staff membership for this shop"
        )
    
    # Get staff name
    user = await db.users.find_one({"id": staff_id}, {"_id": 0, "name": 1})
    staff_name = user.get("name", "Unknown") if user else "Unknown"
    
    try:
        from services.staff_membership import staff_operation_lock
        async with staff_operation_lock(staff_id):
            if not await verify_active_staff_membership(staff_id, shop_id):
                raise HTTPException(403, detail="Staff membership is no longer active")
            result = await AttendanceService.check_in(staff_id=staff_id, shop_id=shop_id, staff_name=staff_name)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/check-out")
async def staff_check_out(
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Staff check-out.
    
    RULES:
    - Authenticated active staff only
    - Must have today's attendance record
    - Must have active check-in
    - Cannot check out without prior check-in
    - Server UTC timestamp only
    - Updates last_check_out and total_minutes
    """
    staff_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    # Verify active membership
    membership = await verify_active_staff_membership(staff_id, shop_id)
    if not membership:
        raise HTTPException(
            status_code=403,
            detail="You don't have active staff membership for this shop"
        )
    
    try:
        from services.staff_membership import staff_operation_lock
        async with staff_operation_lock(staff_id):
            if not await verify_active_staff_membership(staff_id, shop_id):
                raise HTTPException(403, detail="Staff membership is no longer active")
            result = await AttendanceService.check_out(staff_id=staff_id, shop_id=shop_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/my/today")
async def get_my_today(
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Get staff's attendance for today.
    
    Returns:
    - attendance date (shop local)
    - first check-in time
    - last check-out time  
    - currently checked-in state
    - check events history
    - total minutes
    - auto checkout flag
    """
    staff_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    try:
        result = await AttendanceService.get_my_today(
            staff_id=staff_id,
            shop_id=shop_id
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/my/history")
async def get_my_history(
    request: Request,
    start_date: Optional[str] = Query(None, description="Start date YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="End date YYYY-MM-DD"),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Get staff's attendance history for authorized shop.
    
    No cross-shop data exposed.
    """
    staff_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    result = await AttendanceService.get_my_history(
        staff_id=staff_id,
        shop_id=shop_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size
    )
    return result


# ============== OWNER/ADMIN ENDPOINTS ==============

@router.get("")
async def get_shop_attendance(
    request: Request,
    date: Optional[str] = Query(None, description="Date YYYY-MM-DD (default: today)"),
    staff_id: Optional[str] = Query(None, description="Filter by staff ID"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Owner/Admin view of shop attendance.
    
    Returns attendance records for authorized shop only.
    Super Admin follows existing authorization rules.
    """
    shop_id = shop_context["shop_id"]
    
    try:
        result = await AttendanceService.get_shop_attendance(
            shop_id=shop_id,
            date=date,
            staff_id=staff_id,
            page=page,
            page_size=page_size
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{attendance_id}/correct")
async def correct_attendance(
    attendance_id: str,
    correction_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Owner/Admin attendance correction with audit trail.
    
    Staff CANNOT correct attendance.
    
    RULES:
    - Validate attendance belongs to authorized shop
    - Require correction reason
    - Retain original value
    - Record old value, new value, corrected_by, corrected_at (UTC)
    - Never silently overwrite
    
    Body:
        field: str (first_check_in, last_check_out, total_minutes)
        new_value: any
        reason: str (required)
    """
    shop_id = shop_context["shop_id"]
    user_id = shop_context["user_id"]
    
    field = correction_data.get("field")
    new_value = correction_data.get("new_value")
    reason = correction_data.get("reason")
    
    if not field:
        raise HTTPException(status_code=400, detail="field is required")
    if new_value is None:
        raise HTTPException(status_code=400, detail="new_value is required")
    if not reason:
        raise HTTPException(status_code=400, detail="reason is required")
    
    # Get admin name
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "name": 1})
    user_name = user.get("name", "Unknown") if user else "Unknown"
    
    try:
        result = await AttendanceService.correct_attendance(
            attendance_id=attendance_id,
            shop_id=shop_id,
            field=field,
            new_value=new_value,
            reason=reason,
            corrected_by=user_id,
            corrected_by_name=user_name
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{attendance_id}")
async def get_attendance_detail(
    attendance_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Get detailed attendance record including correction history.
    Owner/Admin only.
    """
    shop_id = shop_context["shop_id"]
    
    attendance = await db.attendance.find_one(
        {"id": attendance_id, "shop_id": shop_id},
        {"_id": 0}
    )
    
    if not attendance:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    
    # Hydrate staff name if missing
    if not attendance.get("staff_name"):
        staff = await db.users.find_one(
            {"id": attendance.get("staff_id")},
            {"_id": 0, "name": 1}
        )
        if staff:
            attendance["staff_name"] = staff.get("name", "Unknown")
    
    return attendance


# ============== SHOP TIMEZONE MANAGEMENT ==============

@router.get("/shop/timezone")
async def get_shop_timezone(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get shop timezone configuration."""
    shop_id = shop_context["shop_id"]
    
    shop = await db.shops.find_one(
        {"id": shop_id},
        {"_id": 0, "id": 1, "name": 1, "timezone": 1}
    )
    
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    
    return {
        "shop_id": shop["id"],
        "shop_name": shop.get("name"),
        "timezone": shop.get("timezone"),
        "common_timezones": COMMON_TIMEZONES
    }


@router.patch("/shop/{shop_id}/timezone")
async def set_shop_timezone(
    shop_id: str,
    timezone_data: dict,
    current_user: dict = Depends(get_super_admin)
):
    """
    Set shop timezone.
    
    SUPER ADMIN ONLY.
    Owner/Staff/Customer cannot modify timezone.
    Uses IANA timezone names (e.g., 'Asia/Kolkata').
    
    The shop_id in URL is validated against actual shop existence.
    """
    # Verify shop exists
    shop = await db.shops.find_one({"id": shop_id}, {"_id": 0, "id": 1, "name": 1})
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    
    timezone_name = timezone_data.get("timezone")
    if not timezone_name:
        raise HTTPException(status_code=400, detail="timezone is required")
    
    try:
        success = await AttendanceService.set_shop_timezone(shop_id, timezone_name)
        if not success:
            raise HTTPException(status_code=404, detail="Shop not found")
        
        return {
            "success": True,
            "message": f"Shop timezone set to {timezone_name}",
            "shop_id": shop_id,
            "shop_name": shop.get("name"),
            "timezone": timezone_name
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============== UTILITY: Auto-checkout trigger (for testing/manual use) ==============

@router.post("/admin/auto-checkout")
async def trigger_auto_checkout(
    checkout_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Manually trigger auto-checkout for testing.
    
    Admin/Owner only.
    In production, this will be called by scheduler at 23:59:59 shop local time.
    
    Body:
        date: str (YYYY-MM-DD) - The local date to process
    """
    shop_id = shop_context["shop_id"]
    
    local_date = checkout_data.get("date")
    if not local_date:
        raise HTTPException(status_code=400, detail="date is required (YYYY-MM-DD)")
    
    try:
        result = await AttendanceService.auto_checkout_open_attendance(
            shop_id=shop_id,
            local_date=local_date
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
