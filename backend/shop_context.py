"""
Shop Context and Tenant Security Module
========================================

CENTRAL TENANT AUTHORIZATION MECHANISM for multi-shop architecture.

This module provides the SINGLE SOURCE OF TRUTH for shop-scoped authorization.
All shop-scoped routers MUST use these dependencies to ensure:

1. Authenticated user validation
2. Requested shop validation  
3. User's authorization for that shop (never trust X-Shop-Id alone)
4. Cross-shop access prevention (reads, updates, deletes)
5. Shop ID manipulation prevention
6. Legacy/System shop protection
7. Non-leaky error responses (404 instead of 403 for cross-shop)

AUTHORIZATION MODEL:
====================

1. SUPER ADMIN (ROLE_SUPER_ADMIN):
   - Can access any shop for administrative purposes
   - Still subject to explicit shop context requirement
   - Can access Legacy/System shop

2. SHOP OWNER:
   - shops.owner_id == user.id
   - Full admin access to their shop only
   - Cannot access other shops' data

3. STAFF (EMPLOYEE):
   - Mapped via shop_staff collection (staff_id, shop_id, status=active)
   - Legacy users.shop_id / associated_shop_id are metadata, not staff authorization
   - Can only access their assigned shop's data
   - Cannot access other shops' data

4. CUSTOMER:
   - Connected via users.connected_shops[] array
   - Can view/book services at connected shops
   - Global identity - not owned by any shop
   - Tanks are customer-owned, not shop-owned
   - Same tank can be used with multiple shops

USAGE:
======

For admin endpoints (shop owner or super admin):
    @router.get("/admin/items")
    async def get_items(shop_ctx: dict = Depends(get_admin_shop_context)):
        shop_id = shop_ctx["shop_id"]
        items = await get_shop_scoped_list("items", shop_id)
        return items

For staff endpoints (employee, shop owner, or super admin):
    @router.patch("/staff/items/{item_id}")
    async def update_item(item_id: str, shop_ctx: dict = Depends(get_staff_shop_context)):
        item = await validate_and_get_shop_resource("items", item_id, shop_ctx["shop_id"])
        # ... update logic

For customer endpoints:
    @router.post("/bookings")
    async def create_booking(data: dict, shop_ctx: dict = Depends(get_shop_context)):
        # shop_ctx["shop_id"] is validated - user has access to this shop
        # shop_ctx["user_role_in_shop"] tells you the user's role

DATABASE QUERY PATTERN:
=======================

READ:   query = {"shop_id": authorized_shop_id, ...other_filters}
UPDATE: query = {"id": record_id, "shop_id": authorized_shop_id}
DELETE: query = {"id": record_id, "shop_id": authorized_shop_id}
CREATE: record["shop_id"] = authorized_shop_id  # NEVER trust frontend shop_id

CROSS-SHOP PROTECTION:
======================

When a user tries to access another shop's data:
- Return 404 "Resource not found" (not 403)
- Do NOT reveal that the resource exists in another shop
- Log the attempt for security monitoring
"""

from fastapi import Depends, HTTPException, Header, Request
from typing import Optional, List, Dict, Any, Tuple
from database import db
from auth import (
    get_current_user, get_admin_user, get_staff_user,
    ROLE_SUPER_ADMIN, ROLE_SHOP_ADMIN, ROLE_EMPLOYEE, ROLE_CUSTOMER
)
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# ============== CONSTANTS ==============

# Legacy/System shop ID - MUST be excluded from normal operations
LEGACY_SHOP_ID = "00000000-0000-0000-0000-000000000001"

# Shop statuses that allow normal access
ACTIVE_SHOP_STATUSES = ["active"]

# System shop status (only super admin can access)
SYSTEM_SHOP_STATUS = "system"


# ============== AUTHORIZATION RESULT TYPES ==============

class ShopAuthorizationResult:
    """
    Encapsulates the result of shop authorization check.
    
    Attributes:
        authorized: Whether the user is authorized for the shop
        shop_id: The validated shop ID
        shop: Full shop document
        user_id: The authenticated user's ID
        user_role_in_shop: The user's role within this specific shop
        is_owner: Whether user owns this shop
        is_super_admin: Whether user is super admin
        error_message: Error message if not authorized (for logging only)
    """
    def __init__(
        self,
        authorized: bool,
        shop_id: str = None,
        shop: dict = None,
        user_id: str = None,
        user_role_in_shop: str = None,
        is_owner: bool = False,
        is_super_admin: bool = False,
        error_message: str = None
    ):
        self.authorized = authorized
        self.shop_id = shop_id
        self.shop = shop
        self.user_id = user_id
        self.user_role_in_shop = user_role_in_shop
        self.is_owner = is_owner
        self.is_super_admin = is_super_admin
        self.error_message = error_message
    
    def to_dict(self) -> dict:
        """Convert to dictionary for use in route handlers."""
        return {
            "shop_id": self.shop_id,
            "shop": self.shop,
            "user_id": self.user_id,
            "user_role_in_shop": self.user_role_in_shop,
            "is_owner": self.is_owner,
            "is_super_admin": self.is_super_admin
        }


# ============== CORE AUTHORIZATION FUNCTIONS ==============

async def _get_requested_shop_id(
    x_shop_id: Optional[str],
    user_id: str
) -> Optional[str]:
    """
    Determine the requested shop ID from header or user's stored context.
    
    Priority:
    1. X-Shop-Id header (explicit request)
    2. User's current_shop_id (stored context)
    
    Returns None if no shop context can be determined.
    """
    if x_shop_id:
        return x_shop_id
    
    # Fall back to user's stored current_shop_id
    user = await db.users.find_one(
        {"id": user_id},
        {"_id": 0, "current_shop_id": 1}
    )
    return user.get("current_shop_id") if user else None


async def _validate_shop_exists_and_accessible(
    shop_id: str,
    is_super_admin: bool
) -> Tuple[bool, Optional[dict], str]:
    """
    Validate that a shop exists and is accessible.
    
    Returns:
        (is_valid, shop_doc, error_message)
    """
    shop = await db.shops.find_one({"id": shop_id}, {"_id": 0})
    
    if not shop:
        return False, None, "Shop not found"
    
    # Block Legacy/System shop for non-super-admins
    if shop_id == LEGACY_SHOP_ID and not is_super_admin:
        return False, None, "Access denied to system shop"
    
    if shop.get("is_system") and not is_super_admin:
        return False, None, "Access denied to system shop"
    
    # Check shop status
    shop_status = shop.get("status", "")
    if shop_status == SYSTEM_SHOP_STATUS and not is_super_admin:
        return False, None, "Access denied to system shop"
    
    if shop_status not in ACTIVE_SHOP_STATUSES and shop_status != SYSTEM_SHOP_STATUS:
        if not is_super_admin:
            return False, None, f"Shop is not active (status: {shop_status})"
    
    return True, shop, ""


async def _check_user_shop_authorization(
    user_id: str,
    shop_id: str,
    shop: dict,
    roles: List[str],
    required_role_level: str = "any"
) -> Tuple[bool, str, bool]:
    """
    Check if user is authorized to access the shop.
    
    Args:
        user_id: The authenticated user's ID
        shop_id: The shop to check access for
        shop: The shop document
        roles: User's roles from JWT
        required_role_level: 
            "any" - customer, staff, owner, or super_admin
            "staff" - staff, owner, or super_admin (excludes customer)
            "admin" - owner or super_admin only
    
    Returns:
        (is_authorized, user_role_in_shop, is_owner)
    """
    is_super_admin = ROLE_SUPER_ADMIN in roles
    
    # Super admin can access any shop
    if is_super_admin:
        return True, "super_admin", False
    
    # Check if user is shop owner
    is_owner = shop.get("owner_id") == user_id
    if is_owner:
        return True, "shop_admin", True
    
    # For admin-level access, stop here if not owner/super_admin
    if required_role_level == "admin":
        return False, None, False
    
    # Check if user is staff of this shop
    # Method 1: shop_staff collection (preferred)
    staff_mapping = await db.shop_staff.find_one({
        "staff_id": user_id,
        "shop_id": shop_id
    })
    if staff_mapping and staff_mapping.get("status") == "active":
        staff_role = staff_mapping.get("role", "employee")
        return True, staff_role, False
    
    # For staff-level access, stop here
    if required_role_level == "staff":
        return False, None, False
    
    # Check if user is connected customer
    user = await db.users.find_one(
        {"id": user_id},
        {"_id": 0, "connected_shops": 1}
    )
    connected_shops = user.get("connected_shops", []) if user else []
    
    if shop_id in connected_shops:
        return True, "customer", False
    
    # Not authorized
    return False, None, False


async def authorize_shop_access(
    user_id: str,
    roles: List[str],
    x_shop_id: Optional[str] = None,
    required_role_level: str = "any",
    request: Request = None
) -> ShopAuthorizationResult:
    """
    CENTRAL AUTHORIZATION FUNCTION
    
    Validates that the authenticated user has access to the requested shop.
    
    This is the core authorization logic used by all shop-scoped endpoints.
    
    Args:
        user_id: Authenticated user's ID
        roles: User's roles from JWT
        x_shop_id: Shop ID from X-Shop-Id header (optional)
        required_role_level: "any", "staff", or "admin"
        request: FastAPI request object (for logging)
    
    Returns:
        ShopAuthorizationResult with authorization details
    
    Security Properties:
        - Never trusts X-Shop-Id alone
        - Verifies actual user-shop relationship
        - Blocks Legacy/System shop for non-super-admins
        - Logs unauthorized access attempts
    """
    is_super_admin = ROLE_SUPER_ADMIN in roles
    
    # Step 1: Determine requested shop ID
    shop_id = await _get_requested_shop_id(x_shop_id, user_id)
    
    if not shop_id:
        return ShopAuthorizationResult(
            authorized=False,
            user_id=user_id,
            is_super_admin=is_super_admin,
            error_message="Shop context required. Please select a shop."
        )
    
    # Step 2: Validate shop exists and is accessible
    is_valid, shop, error = await _validate_shop_exists_and_accessible(
        shop_id, is_super_admin
    )
    
    if not is_valid:
        return ShopAuthorizationResult(
            authorized=False,
            user_id=user_id,
            is_super_admin=is_super_admin,
            error_message=error
        )
    
    # Step 3: Check user's authorization for this shop
    is_authorized, user_role, is_owner = await _check_user_shop_authorization(
        user_id, shop_id, shop, roles, required_role_level
    )
    
    if not is_authorized:
        # Log the unauthorized access attempt
        client_ip = request.client.host if request and request.client else "unknown"
        logger.warning(
            f"Unauthorized shop access attempt: user={user_id}, "
            f"shop={shop_id}, required_level={required_role_level}, ip={client_ip}"
        )
        
        return ShopAuthorizationResult(
            authorized=False,
            user_id=user_id,
            is_super_admin=is_super_admin,
            error_message="You are not authorized to access this shop"
        )
    
    # Authorization successful
    return ShopAuthorizationResult(
        authorized=True,
        shop_id=shop_id,
        shop=shop,
        user_id=user_id,
        user_role_in_shop=user_role,
        is_owner=is_owner,
        is_super_admin=is_super_admin
    )


# ============== FASTAPI DEPENDENCY FUNCTIONS ==============

async def get_shop_context(
    request: Request,
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id"),
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    Get and validate shop context for ANY authenticated user.
    
    Use this for endpoints accessible to customers, staff, and admins.
    
    Validates:
        - User is authenticated
        - Shop exists and is active
        - User has some relationship with the shop (customer, staff, or owner)
    
    Returns:
        dict with: shop_id, shop, user_id, user_role_in_shop, is_owner, is_super_admin
    
    Raises:
        HTTPException 400: No shop context provided
        HTTPException 403: User not authorized for this shop
        HTTPException 404: Shop not found
    """
    user_id = current_user["user_id"]
    roles = current_user.get("roles", [])
    
    result = await authorize_shop_access(
        user_id=user_id,
        roles=roles,
        x_shop_id=x_shop_id,
        required_role_level="any",
        request=request
    )
    
    if not result.authorized:
        if "Shop context required" in (result.error_message or ""):
            raise HTTPException(status_code=400, detail=result.error_message)
        elif "not found" in (result.error_message or "").lower():
            raise HTTPException(status_code=404, detail="Shop not found")
        else:
            # Don't reveal authorization details - return generic error
            raise HTTPException(status_code=403, detail="Access denied")
    
    return result.to_dict()


async def get_admin_shop_context(
    request: Request,
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id"),
    current_user: dict = Depends(get_admin_user)
) -> dict:
    """
    Get shop context for ADMIN operations (shop owner or super admin).
    
    Use this for endpoints that modify shop data or access admin-only info.
    
    Validates:
        - User is authenticated with admin role (shop_admin or super_admin)
        - Shop exists and is active
        - User owns this shop OR is super admin
    
    Returns:
        dict with: shop_id, shop, user_id, user_role_in_shop, is_owner, is_super_admin
    
    Raises:
        HTTPException 400: No shop context
        HTTPException 403: Not authorized to manage this shop
        HTTPException 404: Shop not found
    """
    if not x_shop_id:
        raise HTTPException(400, detail="Shop context required. Select the shop you want to manage.")
    user_id = current_user["user_id"]
    roles = current_user.get("roles", [])
    
    result = await authorize_shop_access(
        user_id=user_id,
        roles=roles,
        x_shop_id=x_shop_id,
        required_role_level="admin",
        request=request
    )
    
    if not result.authorized:
        if "Shop context required" in (result.error_message or ""):
            raise HTTPException(status_code=400, detail=result.error_message)
        elif "not found" in (result.error_message or "").lower():
            raise HTTPException(status_code=404, detail="Shop not found")
        else:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to manage this shop"
            )
    
    return result.to_dict()


async def get_staff_shop_context(
    request: Request,
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id"),
    current_user: dict = Depends(get_staff_user)
) -> dict:
    """
    Get shop context for STAFF operations (employee, shop owner, or super admin).
    
    Use this for endpoints where staff needs to view/update shop data.
    
    Validates:
        - User is authenticated with staff role (employee, shop_admin, super_admin)
        - Shop exists and is active
        - User is staff of this shop, owns it, or is super admin
    
    Returns:
        dict with: shop_id, shop, user_id, user_role_in_shop, is_owner, is_super_admin
    
    Raises:
        HTTPException 400: No shop context
        HTTPException 403: Not authorized as staff for this shop
        HTTPException 404: Shop not found
    """
    user_id = current_user["user_id"]
    roles = current_user.get("roles", [])
    
    result = await authorize_shop_access(
        user_id=user_id,
        roles=roles,
        x_shop_id=x_shop_id,
        required_role_level="staff",
        request=request
    )
    
    if not result.authorized:
        if "Shop context required" in (result.error_message or ""):
            raise HTTPException(status_code=400, detail=result.error_message)
        elif "not found" in (result.error_message or "").lower():
            raise HTTPException(status_code=404, detail="Shop not found")
        else:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to access this shop as staff"
            )
    
    return result.to_dict()


async def get_optional_shop_context(
    request: Request,
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id"),
    current_user: dict = Depends(get_current_user)
) -> Optional[dict]:
    """
    Get shop context if provided, otherwise return None.
    
    Use this for endpoints that can work with or without shop context.
    
    If X-Shop-Id is provided, validates the user's access.
    If not provided, returns None (caller handles accordingly).
    
    Returns:
        dict with shop context OR None if no shop specified
    
    Raises:
        HTTPException 403: If shop specified but user not authorized
    """
    if not x_shop_id:
        return None
    
    user_id = current_user["user_id"]
    roles = current_user.get("roles", [])
    
    result = await authorize_shop_access(
        user_id=user_id,
        roles=roles,
        x_shop_id=x_shop_id,
        required_role_level="any",
        request=request
    )
    
    if not result.authorized:
        if "not found" in (result.error_message or "").lower():
            raise HTTPException(status_code=404, detail="Shop not found")
        raise HTTPException(status_code=403, detail="Access denied")
    
    return result.to_dict()


# ============== RESOURCE VALIDATION HELPERS ==============

async def validate_and_get_shop_resource(
    collection_name: str,
    resource_id: str,
    authorized_shop_id: str
) -> dict:
    """
    Validate that a resource belongs to the authorized shop and return it.
    
    SECURITY: Uses both resource_id AND shop_id in query to prevent
    cross-shop access even if resource_id is guessed.
    
    Args:
        collection_name: MongoDB collection name
        resource_id: The resource's ID field
        authorized_shop_id: The validated/authorized shop ID
    
    Returns:
        The resource document
    
    Raises:
        HTTPException 404: Resource not found (also for cross-shop access)
    
    Note: Returns 404 for cross-shop access to avoid leaking information.
    """
    resource = await db[collection_name].find_one(
        {"id": resource_id, "shop_id": authorized_shop_id},
        {"_id": 0}
    )
    
    if not resource:
        # Don't reveal if resource exists in another shop
        raise HTTPException(status_code=404, detail="Resource not found")
    
    return resource


async def validate_shop_resource_exists(
    collection_name: str,
    resource_id: str,
    authorized_shop_id: str
) -> bool:
    """
    Check if a resource exists in the authorized shop.
    
    Returns:
        True if resource exists and belongs to shop, False otherwise
    """
    resource = await db[collection_name].find_one(
        {"id": resource_id, "shop_id": authorized_shop_id},
        {"_id": 0, "id": 1}
    )
    return resource is not None


async def validate_customer_tank(
    tank_id: str,
    customer_id: str
) -> dict:
    """
    Validate that a tank belongs to the customer.
    
    Tanks are CUSTOMER-OWNED, not shop-owned.
    The same tank can be used with multiple shops.
    
    Args:
        tank_id: The tank's ID
        customer_id: The customer's user ID
    
    Returns:
        The tank document
    
    Raises:
        HTTPException 404: Tank not found
        HTTPException 403: Tank doesn't belong to customer
    """
    tank = await db.user_tanks.find_one({"id": tank_id}, {"_id": 0})
    
    if not tank:
        raise HTTPException(status_code=404, detail="Tank not found")
    
    if tank.get("user_id") != customer_id:
        raise HTTPException(status_code=403, detail="Tank does not belong to you")
    
    return tank


async def validate_tank_context(tank_id: str, context: dict) -> dict:
    """A global tank is accessible through ownership or this shop's linked work."""
    tank = await db.user_tanks.find_one({"id": tank_id}, {"_id": 0})
    if not tank:
        raise HTTPException(404, detail="Tank not found")
    uid, sid = context["user_id"], context["shop_id"]
    if tank.get("user_id") == uid or context.get("is_super_admin"):
        return tank
    role = context["user_role_in_shop"]
    if role == "customer":
        raise HTTPException(404, detail="Tank not found")
    task_query = {"shop_id": sid, "tank_id": tank_id, "customer_id": tank.get("user_id")}
    if not context.get("is_owner"):
        task_query["staff_assignments.staff_id"] = uid
    task = await db.work_items.find_one(task_query, {"_id": 0, "id": 1})
    if task:
        return tank
    if context.get("is_owner"):
        for collection in ("bookings", "amc_plans"):
            linked = await db[collection].find_one({"shop_id": sid, "tank_id": tank_id, "user_id": tank.get("user_id")}, {"_id": 0, "id": 1})
            if linked:
                return tank
    raise HTTPException(404, detail="Tank not found")


async def validate_booking_access(
    booking_id: str,
    shop_context: dict,
    allow_customer_access: bool = False
) -> dict:
    """
    Validate access to a booking.
    
    Args:
        booking_id: The booking's ID
        shop_context: The validated shop context
        allow_customer_access: If True, customers can access their own bookings
    
    Returns:
        The booking document
    
    Raises:
        HTTPException 404: Booking not found (also for cross-shop)
        HTTPException 403: Access denied (customer trying to access non-owned booking)
    """
    authorized_shop_id = shop_context["shop_id"]
    user_id = shop_context["user_id"]
    user_role = shop_context["user_role_in_shop"]
    is_super_admin = shop_context.get("is_super_admin", False)
    
    # Query must include shop_id for tenant isolation
    booking = await db.bookings.find_one(
        {"id": booking_id, "shop_id": authorized_shop_id},
        {"_id": 0}
    )
    
    if not booking:
        # Don't reveal if booking exists in another shop
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # For customers, verify they own this booking
    if user_role == "customer":
        if not allow_customer_access:
            raise HTTPException(status_code=403, detail="Staff access required")
        if booking.get("user_id") != user_id:
            # Customer trying to access another customer's booking
            raise HTTPException(status_code=404, detail="Booking not found")
    
    return booking


# ============== SHOP-SCOPED DATABASE HELPERS ==============

def add_shop_filter(query: dict, shop_id: str) -> dict:
    """
    Add shop_id filter to a query dict.
    
    Use this to ensure all queries are shop-scoped.
    """
    query["shop_id"] = shop_id
    return query


async def get_shop_scoped_list(
    collection_name: str,
    shop_id: str,
    additional_filter: dict = None,
    projection: dict = None,
    sort: list = None,
    skip: int = 0,
    limit: int = 100
) -> List[dict]:
    """
    Get a list of documents scoped to a specific shop.
    
    ALWAYS enforces shop_id filter - cannot be bypassed.
    
    Args:
        collection_name: MongoDB collection name
        shop_id: The authorized shop ID
        additional_filter: Extra query filters (optional)
        projection: Fields to include/exclude (optional, _id always excluded)
        sort: Sort specification (optional)
        skip: Number of documents to skip (pagination)
        limit: Maximum documents to return
    
    Returns:
        List of documents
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
    
    if skip > 0:
        cursor = cursor.skip(skip)
    
    return await cursor.limit(limit).to_list(limit)


async def count_shop_scoped(
    collection_name: str,
    shop_id: str,
    additional_filter: dict = None
) -> int:
    """
    Count documents scoped to a specific shop.
    
    Args:
        collection_name: MongoDB collection name
        shop_id: The authorized shop ID
        additional_filter: Extra query filters (optional)
    
    Returns:
        Document count
    """
    query = {"shop_id": shop_id}
    if additional_filter:
        query.update(additional_filter)
    
    return await db[collection_name].count_documents(query)


async def update_shop_scoped_resource(
    collection_name: str,
    resource_id: str,
    shop_id: str,
    update_data: dict,
    return_document: bool = True
) -> Optional[dict]:
    """
    Update a shop-scoped resource with tenant isolation.
    
    SECURITY: Query uses BOTH resource_id AND shop_id.
    Cannot update resources from other shops.
    
    Args:
        collection_name: MongoDB collection name
        resource_id: The resource's ID field
        shop_id: The authorized shop ID
        update_data: Fields to update (will be wrapped in $set)
        return_document: Whether to return the updated document
    
    Returns:
        Updated document if found and updated, None otherwise
    """
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db[collection_name].find_one_and_update(
        {"id": resource_id, "shop_id": shop_id},  # TENANT ISOLATION
        {"$set": update_data},
        return_document=return_document
    )
    
    if result:
        result.pop("_id", None)
    
    return result


async def delete_shop_scoped_resource(
    collection_name: str,
    resource_id: str,
    shop_id: str,
    soft_delete: bool = True
) -> bool:
    """
    Delete a shop-scoped resource with tenant isolation.
    
    SECURITY: Query uses BOTH resource_id AND shop_id.
    Cannot delete resources from other shops.
    
    Args:
        collection_name: MongoDB collection name
        resource_id: The resource's ID field
        shop_id: The authorized shop ID
        soft_delete: If True, sets is_active=False. If False, hard deletes.
    
    Returns:
        True if resource was found and deleted/deactivated
    """
    if soft_delete:
        result = await db[collection_name].update_one(
            {"id": resource_id, "shop_id": shop_id},
            {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        return result.modified_count > 0
    else:
        result = await db[collection_name].delete_one(
            {"id": resource_id, "shop_id": shop_id}
        )
        return result.deleted_count > 0


# ============== TANK SHOP NOTES ==============

async def get_tank_shop_note(
    tank_id: str,
    shop_id: str
) -> Optional[dict]:
    """
    Get the shop-specific note for a tank.
    
    Returns the note document or None if no note exists.
    """
    return await db.tank_shop_notes.find_one(
        {"tank_id": tank_id, "shop_id": shop_id},
        {"_id": 0}
    )


async def update_tank_shop_note(
    tank_id: str,
    shop_id: str,
    shop_note: str,
    updated_by: str,
    updated_by_role: str
) -> dict:
    """
    Update or create the shop-specific note for a tank.
    
    PERMISSION MODEL:
    - Shop owner/admin: Can edit shop_note
    - Staff: View only
    - Customer: Cannot see shop_note (only their own customer_note on tank)
    
    Args:
        tank_id: The tank's ID
        shop_id: The authorized shop ID
        shop_note: The note content
        updated_by: User ID making the update
        updated_by_role: User's role (for audit)
    
    Returns:
        The updated/created note document
    """
    now = datetime.now(timezone.utc).isoformat()
    
    result = await db.tank_shop_notes.update_one(
        {"tank_id": tank_id, "shop_id": shop_id},
        {
            "$set": {
                "shop_note": shop_note,
                "updated_by": updated_by,
                "updated_by_role": updated_by_role,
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
        "updated_by": updated_by,
        "updated_at": now
    }


# ============== CROSS-SHOP PROTECTION UTILITIES ==============

def verify_shop_id_not_in_body(
    body_data: dict,
    authorized_shop_id: str,
    allow_match: bool = True
) -> None:
    """
    Verify that body data doesn't contain unauthorized shop_id.
    
    For CREATE operations, the shop_id should come from authorized context,
    not from the request body (which could be manipulated).
    
    Args:
        body_data: Request body data
        authorized_shop_id: The validated shop ID from context
        allow_match: If True, allows body shop_id if it matches authorized
    
    Raises:
        HTTPException 400: If body contains different shop_id
    """
    body_shop_id = body_data.get("shop_id")
    
    if body_shop_id is not None:
        if not allow_match or body_shop_id != authorized_shop_id:
            logger.warning(
                f"Shop ID manipulation attempt: body={body_shop_id}, "
                f"authorized={authorized_shop_id}"
            )
            raise HTTPException(
                status_code=400,
                detail="Invalid request: shop_id cannot be specified in body"
            )


def exclude_legacy_shop_filter() -> dict:
    """
    Return a filter that excludes the Legacy/System shop.
    
    Use this for customer-facing shop lists.
    """
    return {
        "$and": [
            {"id": {"$ne": LEGACY_SHOP_ID}},
            {"is_system": {"$ne": True}},
            {"status": {"$ne": SYSTEM_SHOP_STATUS}}
        ]
    }


async def get_user_accessible_shops(
    user_id: str,
    roles: List[str],
    include_all_for_super_admin: bool = False
) -> List[dict]:
    """
    Get list of shops the user can access.
    
    Args:
        user_id: The user's ID
        roles: User's roles
        include_all_for_super_admin: If True, super admin sees all shops
    
    Returns:
        List of accessible shop documents
    """
    is_super_admin = ROLE_SUPER_ADMIN in roles
    
    if is_super_admin and include_all_for_super_admin:
        # Super admin can see all shops
        return await db.shops.find(
            {},
            {"_id": 0}
        ).to_list(500)
    
    accessible_shop_ids = set()
    
    # Shops user owns
    owned_shops = await db.shops.find(
        {"owner_id": user_id},
        {"_id": 0, "id": 1}
    ).to_list(100)
    accessible_shop_ids.update(s["id"] for s in owned_shops)
    
    # Shops user is staff of
    staff_mappings = await db.shop_staff.find(
        {"staff_id": user_id, "status": "active"},
        {"_id": 0, "shop_id": 1}
    ).to_list(100)
    accessible_shop_ids.update(sm["shop_id"] for sm in staff_mappings)
    
    # Shops user is connected to as customer
    user = await db.users.find_one(
        {"id": user_id},
        {"_id": 0, "connected_shops": 1}
    )
    if user:
        accessible_shop_ids.update(user.get("connected_shops", []))
    
    # Remove Legacy shop for non-super-admin
    if not is_super_admin:
        accessible_shop_ids.discard(LEGACY_SHOP_ID)
    
    if not accessible_shop_ids:
        return []
    
    # Fetch shop details
    shops = await db.shops.find(
        {"id": {"$in": list(accessible_shop_ids)}},
        {"_id": 0}
    ).to_list(100)
    
    # Filter out system shops for non-super-admin
    if not is_super_admin:
        shops = [s for s in shops if not s.get("is_system") and s.get("status") != SYSTEM_SHOP_STATUS]
    
    return shops


# ============== LOGGING AND AUDIT ==============

async def log_cross_shop_attempt(
    user_id: str,
    requested_shop_id: str,
    authorized_shop_id: str,
    resource_type: str,
    resource_id: str = None,
    action: str = "access"
):
    """
    Log a cross-shop access attempt for security monitoring.
    
    This should be called when a user attempts to access resources
    from a shop they're not authorized for.
    """
    logger.warning(
        f"CROSS-SHOP ATTEMPT: user={user_id}, action={action}, "
        f"resource_type={resource_type}, resource_id={resource_id}, "
        f"requested_shop={requested_shop_id}, authorized_shop={authorized_shop_id}"
    )
    
    # Optionally store in audit collection
    await db.security_audit_logs.insert_one({
        "event_type": "cross_shop_attempt",
        "user_id": user_id,
        "requested_shop_id": requested_shop_id,
        "authorized_shop_id": authorized_shop_id,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "action": action,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
