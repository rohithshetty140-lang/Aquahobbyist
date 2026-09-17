"""Shop router - Shops, role requests, notifications, customer shop connections."""
from fastapi import APIRouter, HTTPException, Depends, Query
from database import db
from auth import (
    get_current_user, get_admin_user, get_super_admin,
    ROLE_CUSTOMER, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN
)
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field
from typing import Literal
import uuid

router = APIRouter(tags=["shops"])


@router.get("/super-admin/shops")
async def list_platform_shops(page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), search: str = "", current_user: dict = Depends(get_super_admin)):
    import re
    query = {"is_system": {"$ne": True}}
    if search:
        query["name"] = {"$regex": re.escape(search[:100]), "$options": "i"}
    total = await db.shops.count_documents(query)
    shops = await db.shops.find(query, {"_id": 0}).sort("name", 1).skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    return {"shops": shops, "total": total, "page": page, "total_pages": max(1, (total + page_size - 1) // page_size)}


class ShopStatusUpdate(BaseModel):
    status: Literal["active", "suspended"]
    reason: str = Field(min_length=3, max_length=500)


@router.patch("/super-admin/shops/{shop_id}/status")
async def set_shop_status(shop_id: str, data: ShopStatusUpdate, current_user: dict = Depends(get_super_admin)):
    shop = await db.shops.find_one({"id": shop_id, "is_system": {"$ne": True}}, {"_id": 0})
    if not shop:
        raise HTTPException(404, detail="Shop not found")
    now = datetime.now(timezone.utc).isoformat()
    event = {"action": "shop_status_changed", "shop_id": shop_id, "user_id": current_user["user_id"], "old_value": shop.get("status"), "new_value": data.status, "reason": data.reason, "timestamp": now}
    result = await db.shops.find_one_and_update({"id": shop_id, "status": shop.get("status")}, {"$set": {"status": data.status, "updated_at": now}, "$push": {"status_history": event}}, projection={"_id": 0}, return_document=True)
    if not result:
        raise HTTPException(409, detail="Shop changed. Refresh before saving.")
    await db.audit_logs.insert_one(event.copy())
    return result


@router.get("/shop-contexts")
async def get_available_shop_contexts(current_user: dict = Depends(get_current_user)):
    """Selection options only; every resource still authorizes via shop_context.py."""
    uid = current_user["user_id"]
    projection = {"_id": 0, "id": 1, "name": 1, "timezone": 1, "status": 1, "logo_url": 1}
    owner_query = {"owner_id": uid, "status": "active"}
    if ROLE_SUPER_ADMIN in current_user.get("roles", []):
        owner_query = {"is_system": {"$ne": True}}
    owned = await db.shops.find(owner_query, projection).sort("name", 1).to_list(500)
    memberships = await db.shop_staff.find(
        {"staff_id": uid, "status": "active"}, {"_id": 0, "shop_id": 1}
    ).to_list(500)
    staffed = await db.shops.find(
        {"id": {"$in": [m["shop_id"] for m in memberships]}, "status": "active"}, projection
    ).to_list(500)
    preferences = await db.users.find_one({"id": uid}, {"_id": 0, "workspace_shops": 1})
    return {"owner_shops": owned, "staff_shops": staffed, "workspace_shops": (preferences or {}).get("workspace_shops", {})}


@router.post("/shop-contexts/select")
async def select_workspace(data: dict, current_user: dict = Depends(get_current_user)):
    from shop_context import authorize_shop_access
    mode = data.get("mode")
    if mode not in ["owner", "staff"] or not data.get("shop_id"):
        raise HTTPException(422, detail="Select a valid workspace")
    result = await authorize_shop_access(user_id=current_user["user_id"], roles=current_user.get("roles", []), x_shop_id=data["shop_id"], required_role_level="admin" if mode == "owner" else "staff")
    if not result.authorized:
        raise HTTPException(403, detail="Shop unavailable for this role")
    await db.users.update_one({"id": current_user["user_id"]}, {"$set": {f"workspace_shops.{mode}": data["shop_id"]}})
    return {"shop_id": data["shop_id"], "mode": mode}


# ============== CUSTOMER SHOP CONNECTIONS ==============

@router.get("/customer/shops")
async def get_customer_shops(current_user: dict = Depends(get_current_user)):
    """Get shops connected to this customer."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    connected_shop_ids = user.get("connected_shops", [])
    current_shop_id = user.get("current_shop_id")
    
    # No connections: no shop context at all, the app shows the connect prompt
    if not connected_shop_ids:
        return {
            "connected_shops": [],
            "current_shop": None,
            "current_shop_id": None,
            "has_connections": False
        }
    
    # Get connected shops
    shops = await db.shops.find(
        {"id": {"$in": connected_shop_ids}, "status": "active"}, 
        {"_id": 0}
    ).to_list(50)
    
    # Determine current shop
    current_shop = None
    if current_shop_id:
        current_shop = next((s for s in shops if s["id"] == current_shop_id), None)
    if not current_shop and shops:
        current_shop = shops[0]
        current_shop_id = current_shop["id"]
    
    return {
        "connected_shops": shops,
        "current_shop": current_shop,
        "current_shop_id": current_shop_id,
        "has_connections": True
    }


@router.post("/customer/shops/connect")
async def connect_to_shop(data: dict, current_user: dict = Depends(get_current_user)):
    """Connect customer to a shop."""
    shop_id = data.get("shop_id")
    if not shop_id:
        raise HTTPException(status_code=400, detail="shop_id required")
    
    # Verify shop exists and is active
    shop = await db.shops.find_one({"id": shop_id, "status": "active"}, {"_id": 0})
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found or not active")
    
    # Add to connected shops
    result = await db.users.update_one(
        {"id": current_user["user_id"]},
        {
            "$addToSet": {"connected_shops": shop_id},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    
    # If this is the first shop, set as current
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user.get("current_shop_id"):
        await db.users.update_one(
            {"id": current_user["user_id"]},
            {"$set": {"current_shop_id": shop_id}}
        )
    
    return {"message": f"Connected to {shop['name']}", "shop": shop}


@router.post("/customer/shops/disconnect")
async def disconnect_from_shop(data: dict, current_user: dict = Depends(get_current_user)):
    """Disconnect customer from a shop."""
    shop_id = data.get("shop_id")
    if not shop_id:
        raise HTTPException(status_code=400, detail="shop_id required")
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    connected_shops = user.get("connected_shops", [])
    
    if shop_id not in connected_shops:
        raise HTTPException(status_code=400, detail="Not connected to this shop")
    
    # Remove from connected shops
    await db.users.update_one(
        {"id": current_user["user_id"]},
        {
            "$pull": {"connected_shops": shop_id},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    
    # If this was current shop, switch to another
    if user.get("current_shop_id") == shop_id:
        remaining = [s for s in connected_shops if s != shop_id]
        new_current = remaining[0] if remaining else None
        await db.users.update_one(
            {"id": current_user["user_id"]},
            {"$set": {"current_shop_id": new_current}}
        )
    
    return {"message": "Disconnected from shop"}


@router.post("/customer/shops/switch")
async def switch_current_shop(data: dict, current_user: dict = Depends(get_current_user)):
    """Switch customer's current/active shop."""
    shop_id = data.get("shop_id")
    if not shop_id:
        raise HTTPException(status_code=400, detail="shop_id required")
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    connected_shops = user.get("connected_shops", [])
    
    # Allow switching even if not in connected_shops (for discovery)
    # But verify shop is active
    shop = await db.shops.find_one({"id": shop_id, "status": "active"}, {"_id": 0})
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found or not active")
    
    # Auto-connect if not connected
    if shop_id not in connected_shops:
        await db.users.update_one(
            {"id": current_user["user_id"]},
            {"$addToSet": {"connected_shops": shop_id}}
        )
    
    # Set as current shop
    await db.users.update_one(
        {"id": current_user["user_id"]},
        {"$set": {"current_shop_id": shop_id, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": f"Switched to {shop['name']}", "current_shop": shop}


@router.get("/customer/current-shop")
async def get_current_shop(current_user: dict = Depends(get_current_user)):
    """Get customer's current shop context."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    current_shop_id = user.get("current_shop_id")
    
    if current_shop_id:
        shop = await db.shops.find_one({"id": current_shop_id, "status": "active"}, {"_id": 0})
        if shop:
            return {"shop": shop}
    
    # No silent auto-connect: a new customer must choose their shop.
    return {"shop": None}


# ============== SHOPS ==============
@router.get("/shops")
async def get_active_shops(current_user: dict = Depends(get_current_user)):
    """Get all active shops."""
    shops = await db.shops.find({"status": "active"}, {"_id": 0}).to_list(100)
    return shops


@router.get("/shops/search")
async def search_shops(q: str = Query("", min_length=0), current_user: dict = Depends(get_current_user)):
    """Search shops by name."""
    if not q.strip():
        shops = await db.shops.find({"status": "active"}, {"_id": 0}).to_list(50)
    else:
        shops = await db.shops.find(
            {"status": "active", "name": {"$regex": q, "$options": "i"}},
            {"_id": 0}
        ).to_list(50)
    return shops


@router.get("/shops/{shop_id}")
async def get_shop(shop_id: str, current_user: dict = Depends(get_current_user)):
    """Get shop details."""
    shop = await db.shops.find_one({"id": shop_id}, {"_id": 0})
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    return shop


@router.get("/my-shop")
async def get_my_shop(current_user: dict = Depends(get_admin_user)):
    """Get the current admin's shop."""
    shop = await db.shops.find_one({"owner_id": current_user["user_id"], "status": "active"}, {"_id": 0})
    return shop


# ============== ROLE REQUESTS ==============
async def create_notification(user_id: str, title: str, message: str, notif_type: str = "info", link: str = None):
    """Create a notification for a user."""
    notif = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "title": title,
        "message": message,
        "type": notif_type,
        "link": link,
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notif)
    return notif


@router.post("/role-requests")
async def create_role_request(request_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a role request (shop_admin or employee)."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    requested_role = request_data.get("requested_role")
    if requested_role not in [ROLE_SHOP_ADMIN, ROLE_EMPLOYEE]:
        raise HTTPException(status_code=400, detail="Invalid role request. Can only request shop_admin or employee.")
    
    # Check if already has the role
    if requested_role in user.get("roles", []):
        raise HTTPException(status_code=400, detail=f"You already have the {requested_role} role.")
    
    # Check for existing pending request
    existing = await db.role_requests.find_one({
        "user_id": current_user["user_id"],
        "requested_role": requested_role,
        "status": "pending"
    })
    if existing:
        raise HTTPException(status_code=400, detail="You already have a pending request for this role.")
    
    now = datetime.now(timezone.utc).isoformat()
    request_id = str(uuid.uuid4())
    
    if requested_role == ROLE_SHOP_ADMIN:
        # Shop owner request - create shop first
        shop_details = request_data.get("shop_details", {})
        required = [("name", "Shop name"), ("owner_name", "Owner name"), ("address", "Full address"),
                    ("city", "City"), ("state", "State"), ("pincode", "Pincode"), ("aadhar_url", "Aadhar card photo")]
        missing = [label for field, label in required if not str(shop_details.get(field, "")).strip()]
        if missing:
            raise HTTPException(status_code=400, detail=f"Please provide: {', '.join(missing)}")

        shop_id = str(uuid.uuid4())
        shop = {
            "id": shop_id,
            "name": shop_details.get("name"),
            "address": shop_details.get("address", ""),
            "city": shop_details.get("city", ""),
            "state": shop_details.get("state", ""),
            "pincode": shop_details.get("pincode", ""),
            "email": shop_details.get("email", ""),
            "gst_number": shop_details.get("gst_number", ""),
            "aadhar_url": shop_details.get("aadhar_url", ""),
            "business_phone": user["phone"],
            "description": shop_details.get("description", ""),
            "timezone": shop_details.get("timezone", "Asia/Kolkata"),
            "owner_id": current_user["user_id"],
            "owner_name": shop_details.get("owner_name") or user["name"],
            "owner_phone": user["phone"],
            "status": "pending",
            "created_at": now
        }
        await db.shops.insert_one(shop)

        role_request = {
            "id": request_id,
            "user_id": current_user["user_id"],
            "user_name": user["name"],
            "user_phone": user["phone"],
            "requested_role": ROLE_SHOP_ADMIN,
            "shop_id": shop_id,
            "shop_name": shop["name"],
            "target_shop_name": shop["name"],
            "shop_details": {k: v for k, v in shop.items() if k not in ["_id", "id", "owner_id", "status", "created_at"]},
            "request_message": str(request_data.get("request_message", ""))[:300],
            "status": "pending",
            "created_at": now
        }
        await db.role_requests.insert_one(role_request)
        
        # Notify super admins
        super_admins = await db.users.find({"roles": ROLE_SUPER_ADMIN}, {"_id": 0, "id": 1}).to_list(50)
        for admin in super_admins:
            await create_notification(
                admin["id"],
                "New Shop Registration",
                f"{user['name']} has applied to register '{shop['name']}' as a shop.",
                "info",
                "/admin/shop-requests"
            )
        
        role_request.pop("_id", None)
        shop.pop("_id", None)
        return {"message": "Shop registration submitted for approval", "request": role_request, "shop": shop}
    
    else:  # ROLE_EMPLOYEE
        target_shop_id = request_data.get("target_shop_id")
        if not target_shop_id:
            raise HTTPException(status_code=400, detail="target_shop_id required for employee request")
        
        shop = await db.shops.find_one({"id": target_shop_id, "status": "active"}, {"_id": 0})
        if not shop:
            raise HTTPException(status_code=404, detail="Shop not found or not active")
        
        role_request = {
            "id": request_id,
            "user_id": current_user["user_id"],
            "user_name": user["name"],
            "user_phone": user["phone"],
            "requested_role": ROLE_EMPLOYEE,
            "target_shop_id": target_shop_id,
            "shop_name": shop["name"],
            "status": "pending",
            "created_at": now
        }
        await db.role_requests.insert_one(role_request)
        
        # Notify shop owner
        if shop.get("owner_id"):
            await create_notification(
                shop["owner_id"],
                "New Staff Request",
                f"{user['name']} has requested to join your shop '{shop['name']}' as staff.",
                "info",
                "/admin/staff-requests"
            )
        
        role_request.pop("_id", None)
        return {"message": "Staff request submitted for approval", "request": role_request}


@router.get("/role-requests/my")
async def get_my_role_requests(current_user: dict = Depends(get_current_user)):
    """Get current user's role requests."""
    requests = await db.role_requests.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return requests


@router.get("/admin/role-requests/shop")
async def get_shop_role_requests(current_user: dict = Depends(get_super_admin)):
    """Get all shop registration requests (Super Admin)."""
    requests = await db.role_requests.find(
        {"requested_role": ROLE_SHOP_ADMIN}, {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return requests


@router.get("/shop-owner/staff-requests")
async def get_staff_requests(current_user: dict = Depends(get_admin_user)):
    """Get staff requests for shops owned by this admin."""
    # Find shops owned by this user
    shops = await db.shops.find({"owner_id": current_user["user_id"]}, {"_id": 0, "id": 1}).to_list(50)
    shop_ids = [s["id"] for s in shops]
    
    requests = await db.role_requests.find(
        {"requested_role": ROLE_EMPLOYEE, "target_shop_id": {"$in": shop_ids}}, {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return requests


@router.patch("/admin/role-requests/{request_id}")
async def review_shop_request(
    request_id: str,
    review_data: dict,
    current_user: dict = Depends(get_super_admin)
):
    """Review a shop registration request (Super Admin)."""
    role_request = await db.role_requests.find_one({"id": request_id}, {"_id": 0})
    if not role_request:
        raise HTTPException(status_code=404, detail="Request not found")
    if role_request["requested_role"] != ROLE_SHOP_ADMIN:
        raise HTTPException(status_code=400, detail="This endpoint is for shop requests only")
    if role_request["status"] != "pending":
        raise HTTPException(status_code=400, detail="Request already reviewed")
    
    action = review_data.get("action") or {"approved": "approve", "rejected": "reject"}.get(review_data.get("status"))
    if action not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")
    
    now = datetime.now(timezone.utc).isoformat()
    
    if action == "approve":
        # Update request
        await db.role_requests.update_one(
            {"id": request_id},
            {"$set": {"status": "approved", "reviewed_at": now, "reviewed_by": current_user["user_id"]}}
        )
        # Update shop status
        await db.shops.update_one(
            {"id": role_request["shop_id"]},
            {"$set": {"status": "active", "approved_at": now}}
        )
        # Add shop_admin role to user
        await db.users.update_one(
            {"id": role_request["user_id"]},
            {"$addToSet": {"roles": ROLE_SHOP_ADMIN}, "$set": {"associated_shop_id": role_request["shop_id"]}}
        )
        # Notify user
        await create_notification(
            role_request["user_id"],
            "Shop Registration Approved",
            f"Congratulations! Your shop '{role_request['shop_name']}' has been approved.",
            "success"
        )
        return {"message": "Shop request approved", "status": "approved"}
    else:
        remarks = review_data.get("remarks", "")
        await db.role_requests.update_one(
            {"id": request_id},
            {"$set": {"status": "rejected", "remarks": remarks, "reviewed_at": now, "reviewed_by": current_user["user_id"]}}
        )
        await db.shops.update_one(
            {"id": role_request["shop_id"]},
            {"$set": {"status": "rejected", "rejection_remarks": remarks}}
        )
        await create_notification(
            role_request["user_id"],
            "Shop Registration Rejected",
            f"Your shop registration for '{role_request['shop_name']}' was not approved. {remarks}",
            "error"
        )
        return {"message": "Shop request rejected", "status": "rejected"}


@router.patch("/shop-owner/staff-requests/{request_id}")
async def review_staff_request(
    request_id: str,
    review_data: dict,
    current_user: dict = Depends(get_admin_user)
):
    """Review a staff request (Shop Owner)."""
    role_request = await db.role_requests.find_one({"id": request_id}, {"_id": 0})
    if not role_request:
        raise HTTPException(status_code=404, detail="Request not found")
    if role_request["requested_role"] != ROLE_EMPLOYEE:
        raise HTTPException(status_code=400, detail="This endpoint is for staff requests only")
    if role_request["status"] != "pending":
        raise HTTPException(status_code=400, detail="Request already reviewed")
    
    # Verify ownership
    shop = await db.shops.find_one({"id": role_request["target_shop_id"], "owner_id": current_user["user_id"]})
    if not shop:
        raise HTTPException(status_code=403, detail="You don't own this shop")
    
    action = review_data.get("action") or {"approved": "approve", "rejected": "reject"}.get(review_data.get("status"))
    if action not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")
    
    now = datetime.now(timezone.utc).isoformat()
    
    if action == "approve":
        await db.role_requests.update_one(
            {"id": request_id},
            {"$set": {"status": "approved", "reviewed_at": now, "reviewed_by": current_user["user_id"]}}
        )
        await db.shop_staff.update_one(
            {"shop_id": role_request["target_shop_id"], "staff_id": role_request["user_id"]},
            {"$set": {"status": "active", "role": "staff", "joined_at": now, "left_at": None, "updated_at": now},
             "$setOnInsert": {"id": str(uuid.uuid4()), "shop_id": role_request["target_shop_id"], "staff_id": role_request["user_id"],
                              "created_at": now, "created_by": current_user["user_id"]}},
            upsert=True
        )
        await db.users.update_one(
            {"id": role_request["user_id"]},
            {"$addToSet": {"roles": ROLE_EMPLOYEE}, "$set": {"associated_shop_id": role_request["target_shop_id"]}}
        )
        await create_notification(
            role_request["user_id"],
            "Staff Request Approved",
            f"You've been approved as staff at '{role_request['shop_name']}'.",
            "success"
        )
        return {"message": "Staff request approved", "status": "approved"}
    else:
        remarks = review_data.get("remarks", "")
        await db.role_requests.update_one(
            {"id": request_id},
            {"$set": {"status": "rejected", "remarks": remarks, "reviewed_at": now, "reviewed_by": current_user["user_id"]}}
        )
        await create_notification(
            role_request["user_id"],
            "Staff Request Rejected",
            f"Your request to join '{role_request['shop_name']}' was not approved. {remarks}",
            "error"
        )
        return {"message": "Staff request rejected", "status": "rejected"}


# ============== NOTIFICATIONS ==============
@router.get("/notifications")
async def get_notifications(current_user: dict = Depends(get_current_user)):
    """Get user's notifications."""
    notifications = await db.notifications.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return notifications


@router.get("/notifications/unread-count")
async def get_unread_count(current_user: dict = Depends(get_current_user)):
    """Get count of unread notifications."""
    count = await db.notifications.count_documents({
        "user_id": current_user["user_id"],
        "read": False
    })
    return {"count": count}


@router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, current_user: dict = Depends(get_current_user)):
    """Mark a notification as read."""
    result = await db.notifications.update_one(
        {"id": notification_id, "user_id": current_user["user_id"]},
        {"$set": {"read": True}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"success": True}


@router.post("/notifications/mark-all-read")
async def mark_all_read(current_user: dict = Depends(get_current_user)):
    """Mark all notifications as read."""
    await db.notifications.update_many(
        {"user_id": current_user["user_id"], "read": False},
        {"$set": {"read": True}}
    )
    return {"success": True}
