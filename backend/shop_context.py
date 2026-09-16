"""Shop Context and Tenant Security Module

This module enforces strict tenant isolation for multi-shop architecture.
All shop-scoped operations MUST use these dependencies to ensure:
1. User has authorized relationship with the shop
2. Cross-shop data access is blocked
3. Shop context is validated server-side (never trust frontend)
"""

from fastapi import Depends, HTTPException, Header
from typing import Optional
from database import db
from auth import get_current_user, get_admin_user, get_staff_user, ROLE_SUPER_ADMIN, ROLE_SHOP_ADMIN, ROLE_EMPLOYEE
import logging

logger = logging.getLogger(__name__)

# Legacy/System shop ID - must be excluded from normal operations
LEGACY_SHOP_ID = "00000000-0000-0000-0000-000000000001"


# ============== SHOP CONTEXT VALIDATION ==============

async def get_shop_context(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id"),
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    Get and validate the active shop context for the current user.
    
    Returns a dict with:
    - shop_id: The validated shop ID
    - shop: The full shop document
    - user_role_in_shop: The user's role within this shop
    - is_owner: Whether user owns this shop
    
    Raises HTTPException if:
    - No shop context provided
    - User not authorized for the shop
    - Shop is system/legacy shop
    - Shop doesn't exist or is inactive
    """
    user_id = current_user["user_id"]
    roles = current_user.get("roles", [])
    
    # Super admin can access any shop (for admin purposes)
    is_super_admin = ROLE_SUPER_ADMIN in roles
    
    # Get shop_id from header or user's current_shop_id
    shop_id = x_shop_id
    if not shop_id:
        # Try to get from user's stored current_shop_id
        user = await db.users.find_one({"id": user_id}, {"current_shop_id": 1, "_id": 0})
        shop_id = user.get("current_shop_id") if user else None
    
    if not shop_id:
        raise HTTPException(
            status_code=400,
            detail="Shop context required. Please select a shop."
        )
    
    # Block access to Legacy/System shop through normal operations
    if shop_id == LEGACY_SHOP_ID and not is_super_admin:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )
    
    # Fetch shop and validate it exists and is active
    shop = await db.shops.find_one({"id": shop_id}, {"_id": 0})
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    
    # Block system shops from normal access
    if shop.get("is_system") and not is_super_admin:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if shop.get("status") not in ["active", "system"] and not is_super_admin:
        raise HTTPException(status_code=403, detail="Shop is not active")
    
    # Check user's authorization for this shop
    user_role_in_shop = None
    is_owner = False
    
    if is_super_admin:
        user_role_in_shop = "super_admin"
    else:
        # Check if user is shop owner
        if shop.get("owner_id") == user_id:
            is_owner = True
            user_role_in_shop = "shop_admin"
        else:
            # Check if user is connected customer
            user = await db.users.find_one({"id": user_id}, {"connected_shops": 1, "_id": 0})
            connected_shops = user.get("connected_shops", []) if user else []
            
            if shop_id in connected_shops:
                user_role_in_shop = "customer"
            else:
                # Check if user is staff of this shop
                staff_mapping = await db.shop_staff.find_one({
                    "staff_id": user_id,
                    "shop_id": shop_id,
                    "status": "active"
                })
                if staff_mapping:
                    user_role_in_shop = staff_mapping.get("role", "employee")
                elif ROLE_EMPLOYEE in roles or ROLE_SHOP_ADMIN in roles:
                    # Legacy: check if user has employee role and shop matches
                    # For backward compatibility
                    user_full = await db.users.find_one({"id": user_id}, {"_id": 0})
                    if user_full and user_full.get("shop_id") == shop_id:
                        user_role_in_shop = "employee"
    
    if not user_role_in_shop:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this shop"
        )
    
    return {
        "shop_id": shop_id,
        "shop": shop,
        "user_role_in_shop": user_role_in_shop,
        "is_owner": is_owner,
        "user_id": user_id,
        "is_super_admin": is_super_admin
    }


async def get_admin_shop_context(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id"),
    current_user: dict = Depends(get_admin_user)
) -> dict:
    """
    Get shop context for admin operations (shop_admin or super_admin).
    
    Requires the user to be either:
    - Super admin (can access any shop)
    - Shop admin/owner of the specific shop
    """
    user_id = current_user["user_id"]
    roles = current_user.get("roles", [])
    is_super_admin = ROLE_SUPER_ADMIN in roles
    
    shop_id = x_shop_id
    if not shop_id:
        user = await db.users.find_one({"id": user_id}, {"current_shop_id": 1, "_id": 0})
        shop_id = user.get("current_shop_id") if user else None
    
    if not shop_id:
        raise HTTPException(status_code=400, detail="Shop context required")
    
    # Block Legacy shop
    if shop_id == LEGACY_SHOP_ID and not is_super_admin:
        raise HTTPException(status_code=403, detail="Access denied")
    
    shop = await db.shops.find_one({"id": shop_id}, {"_id": 0})
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    
    if shop.get("is_system") and not is_super_admin:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Verify admin rights
    is_owner = shop.get("owner_id") == user_id
    
    if not is_super_admin and not is_owner:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to manage this shop"
        )
    
    return {
        "shop_id": shop_id,
        "shop": shop,
        "user_role_in_shop": "super_admin" if is_super_admin else "shop_admin",
        "is_owner": is_owner,
        "user_id": user_id,
        "is_super_admin": is_super_admin
    }


async def get_staff_shop_context(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id"),
    current_user: dict = Depends(get_staff_user)
) -> dict:
    """
    Get shop context for staff operations.
    
    Staff can only access shops where they are:
    - The owner
    - An assigned employee
    - Super admin
    """
    user_id = current_user["user_id"]
    roles = current_user.get("roles", [])
    is_super_admin = ROLE_SUPER_ADMIN in roles
    
    shop_id = x_shop_id
    if not shop_id:
        user = await db.users.find_one({"id": user_id}, {"current_shop_id": 1, "_id": 0})
        shop_id = user.get("current_shop_id") if user else None
    
    if not shop_id:
        raise HTTPException(status_code=400, detail="Shop context required")
    
    if shop_id == LEGACY_SHOP_ID and not is_super_admin:
        raise HTTPException(status_code=403, detail="Access denied")
    
    shop = await db.shops.find_one({"id": shop_id}, {"_id": 0})
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    
    if shop.get("is_system") and not is_super_admin:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Check staff authorization
    is_owner = shop.get("owner_id") == user_id
    is_staff = False
    
    if not is_super_admin and not is_owner:
        # Check staff mapping
        staff_mapping = await db.shop_staff.find_one({
            "staff_id": user_id,
            "shop_id": shop_id,
            "status": "active"
        })
        if staff_mapping:
            is_staff = True
        else:
            # Legacy check
            user_full = await db.users.find_one({"id": user_id}, {"shop_id": 1, "_id": 0})
            if user_full and user_full.get("shop_id") == shop_id:
                is_staff = True
    
    if not is_super_admin and not is_owner and not is_staff:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this shop as staff"
        )
    
    return {
        "shop_id": shop_id,
        "shop": shop,
        "user_role_in_shop": "super_admin" if is_super_admin else ("shop_admin" if is_owner else "employee"),
        "is_owner": is_owner,
        "user_id": user_id,
        "is_super_admin": is_super_admin
    }


# ============== TENANT VALIDATION HELPERS ==============

async def validate_shop_resource(collection_name: str, resource_id: str, shop_id: str) -> dict:
    """
    Validate that a resource belongs to the specified shop.
    
    Returns the resource document if valid, raises HTTPException if not.
    """
    resource = await db[collection_name].find_one({"id": resource_id}, {"_id": 0})
    
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    if resource.get("shop_id") != shop_id:
        # Don't leak information - just say not found
        raise HTTPException(status_code=404, detail="Resource not found")
    
    return resource


async def validate_customer_tank(tank_id: str, customer_id: str) -> dict:
    """
    Validate that a tank belongs to the customer.
    Tanks are customer-owned, NOT shop-owned.
    """
    tank = await db.user_tanks.find_one({"id": tank_id}, {"_id": 0})
    
    if not tank:
        raise HTTPException(status_code=404, detail="Tank not found")
    
    if tank.get("user_id") != customer_id:
        raise HTTPException(status_code=403, detail="Tank does not belong to you")
    
    return tank


async def validate_booking_access(booking_id: str, shop_context: dict, allow_customer: bool = False) -> dict:
    """
    Validate access to a booking based on shop context.
    
    For shop admins/staff: Must match shop_id
    For customers: Must match shop_id AND be the booking owner (if allow_customer=True)
    """
    booking = await db.bookings.find_one({"id": booking_id}, {"_id": 0})
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Check shop match
    if booking.get("shop_id") != shop_context["shop_id"]:
        # Super admin can access for administrative purposes
        if not shop_context.get("is_super_admin"):
            raise HTTPException(status_code=404, detail="Booking not found")
    
    # For customers, also verify ownership
    if shop_context["user_role_in_shop"] == "customer":
        if not allow_customer:
            raise HTTPException(status_code=403, detail="Staff access required")
        if booking.get("user_id") != shop_context["user_id"]:
            raise HTTPException(status_code=404, detail="Booking not found")
    
    return booking


# ============== SHOP-SCOPED QUERY HELPERS ==============

def add_shop_filter(query: dict, shop_id: str) -> dict:
    """Add shop_id filter to a query dict."""
    query["shop_id"] = shop_id
    return query


async def get_shop_scoped_list(
    collection_name: str,
    shop_id: str,
    additional_filter: dict = None,
    projection: dict = None,
    sort: list = None,
    limit: int = 100
) -> list:
    """
    Get a list of documents scoped to a specific shop.
    
    Always enforces shop_id filter.
    """
    query = {"shop_id": shop_id}
    if additional_filter:
        query.update(additional_filter)
    
    if projection is None:
        projection = {"_id": 0}
    elif "_id" not in projection:
        projection["_id"] = 0
    
    cursor = db[collection_name].find(query, projection)
    
    if sort:
        cursor = cursor.sort(sort)
    
    return await cursor.limit(limit).to_list(limit)


# ============== TANK SHOP NOTES HELPERS ==============

async def get_tank_shop_note(tank_id: str, shop_id: str) -> Optional[str]:
    """Get the shop-specific note for a tank."""
    note_doc = await db.tank_shop_notes.find_one(
        {"tank_id": tank_id, "shop_id": shop_id},
        {"_id": 0, "shop_note": 1}
    )
    return note_doc.get("shop_note") if note_doc else None


async def update_tank_shop_note(
    tank_id: str,
    shop_id: str,
    shop_note: str,
    updated_by: str
) -> dict:
    """
    Update or create the shop-specific note for a tank.
    
    Only shop owner/admin should call this.
    """
    from datetime import datetime, timezone
    
    now = datetime.now(timezone.utc).isoformat()
    
    result = await db.tank_shop_notes.update_one(
        {"tank_id": tank_id, "shop_id": shop_id},
        {
            "$set": {
                "shop_note": shop_note,
                "updated_by": updated_by,
                "updated_at": now
            },
            "$setOnInsert": {
                "tank_id": tank_id,
                "shop_id": shop_id,
                "created_at": now
            }
        },
        upsert=True
    )
    
    return {
        "tank_id": tank_id,
        "shop_id": shop_id,
        "shop_note": shop_note,
        "updated_at": now
    }


# ============== CROSS-SHOP PROTECTION UTILITIES ==============

async def verify_no_cross_shop_access(
    requested_shop_id: str,
    authorized_shop_id: str,
    resource_type: str = "resource"
):
    """
    Verify that the requested shop matches the authorized shop.
    
    Raises HTTPException if there's a cross-shop access attempt.
    """
    if requested_shop_id != authorized_shop_id:
        logger.warning(
            f"Cross-shop access attempt blocked: "
            f"requested={requested_shop_id}, authorized={authorized_shop_id}"
        )
        raise HTTPException(
            status_code=404,
            detail=f"{resource_type.capitalize()} not found"
        )


def exclude_legacy_shop_filter() -> dict:
    """Return a filter that excludes the Legacy/System shop."""
    return {"$and": [
        {"id": {"$ne": LEGACY_SHOP_ID}},
        {"is_system": {"$ne": True}}
    ]}
