"""Auth router - Login, profile, address, role management."""
from fastapi import APIRouter, HTTPException, Depends
from database import db
from auth import (
    get_current_user, get_admin_user, get_super_admin,
    get_default_roles, create_token, ADMIN_PHONE,
    ROLE_CUSTOMER, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN, ALL_ROLES
)
from services.helpers import format_service_address
from models.schemas import UserCreate, AddressUpdate, RoleUpdate
from datetime import datetime, timezone
import uuid

router = APIRouter(tags=["auth"])


@router.post("/auth/login")
async def login(user_data: UserCreate):
    is_admin = user_data.phone == ADMIN_PHONE
    
    existing_user = await db.users.find_one({"phone": user_data.phone}, {"_id": 0})
    
    if existing_user:
        # Update name if changed
        if existing_user["name"] != user_data.name:
            await db.users.update_one(
                {"phone": user_data.phone},
                {"$set": {"name": user_data.name}}
            )
            existing_user["name"] = user_data.name
        
        # Ensure roles exist (migration)
        if "roles" not in existing_user:
            roles = get_default_roles(user_data.phone)
            await db.users.update_one(
                {"id": existing_user["id"]},
                {"$set": {"roles": roles}}
            )
            existing_user["roles"] = roles
        
        # Backward compat
        existing_user["is_admin"] = is_admin
        token = create_token(
            existing_user["id"], user_data.phone, is_admin,
            existing_user.get("roles", get_default_roles(user_data.phone))
        )
        return {"token": token, "user": existing_user}
    else:
        # Create new user
        roles = get_default_roles(user_data.phone)
        user = {
            "id": str(uuid.uuid4()),
            "name": user_data.name,
            "phone": user_data.phone,
            "city": user_data.city,
            "is_admin": is_admin,
            "roles": roles,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(user)
        
        # Auto-link any AMC plans created for this phone before registration
        unlinked_plans = await db.amc_plans.find(
            {"customer_phone": user_data.phone, "customer_id": None}
        ).to_list(50)
        if unlinked_plans:
            service_address = format_service_address(user)
            await db.amc_plans.update_many(
                {"customer_phone": user_data.phone, "customer_id": None},
                {"$set": {"customer_id": user["id"], "customer_name": user["name"]}}
            )
            await db.bookings.update_many(
                {"user_phone": user_data.phone, "is_amc": True, "linked": False},
                {"$set": {"user_id": user["id"], "user_name": user["name"], "service_address": service_address or "", "linked": True}}
            )
        
        user.pop("_id", None)
        token = create_token(user["id"], user_data.phone, is_admin, roles)
        return {"token": token, "user": user}


@router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user["is_admin"] = user.get("is_admin", False)
    if "roles" not in user:
        user["roles"] = get_default_roles(user.get("phone", ""))
    return user


@router.put("/auth/address")
async def update_address(address: AddressUpdate, current_user: dict = Depends(get_current_user)):
    result = await db.users.find_one_and_update(
        {"id": current_user["user_id"]},
        {"$set": {
            "address_line1": address.address_line1,
            "address_line2": address.address_line2,
            "landmark": address.landmark,
            "city": address.city,
            "pincode": address.pincode,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    result.pop("_id", None)
    return result


@router.get("/auth/roles")
async def get_my_roles(current_user: dict = Depends(get_current_user)):
    """Get current user's roles and available dashboards."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    roles = user.get("roles", [ROLE_CUSTOMER])
    active_role = current_user.get("active_role", roles[0] if roles else ROLE_CUSTOMER)
    
    dashboards = []
    if ROLE_CUSTOMER in roles:
        dashboards.append({"role": ROLE_CUSTOMER, "label": "Customer", "path": "/customer"})
    if ROLE_EMPLOYEE in roles:
        dashboards.append({"role": ROLE_EMPLOYEE, "label": "Staff", "path": "/staff"})
    if ROLE_SHOP_ADMIN in roles:
        dashboards.append({"role": ROLE_SHOP_ADMIN, "label": "Shop Admin", "path": "/shop"})
    if ROLE_SUPER_ADMIN in roles:
        dashboards.append({"role": ROLE_SUPER_ADMIN, "label": "Super Admin", "path": "/super-admin"})
    
    return {"roles": roles, "dashboards": dashboards, "active_role": active_role}


@router.patch("/admin/users/{user_id}/roles")
async def update_user_roles(user_id: str, role_update: RoleUpdate, current_user: dict = Depends(get_super_admin)):
    """Assign roles to a user (Super Admin only)."""
    for role in role_update.roles:
        if role not in ALL_ROLES:
            raise HTTPException(status_code=400, detail=f"Invalid role: {role}")
    if ROLE_CUSTOMER not in role_update.roles:
        role_update.roles.insert(0, ROLE_CUSTOMER)
    
    result = await db.users.find_one_and_update(
        {"id": user_id},
        {"$set": {"roles": role_update.roles, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    result.pop("_id", None)
    return result


@router.post("/auth/switch-role")
async def switch_role(role_data: dict, current_user: dict = Depends(get_current_user)):
    """Switch active role for the current user."""
    new_role = role_data.get("role")
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if new_role not in user.get("roles", []):
        raise HTTPException(status_code=400, detail="You don't have this role")
    
    # Generate new token with active_role
    is_admin = user.get("is_admin", False) or ROLE_SHOP_ADMIN in user.get("roles", []) or ROLE_SUPER_ADMIN in user.get("roles", [])
    token = create_token(
        user["id"], user["phone"], is_admin,
        user.get("roles", [ROLE_CUSTOMER]),
        active_role=new_role
    )
    
    return {"token": token, "active_role": new_role}


@router.get("/admin/users")
async def get_all_users(current_user: dict = Depends(get_admin_user)):
    """Get all users (admin)."""
    users = await db.users.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return users


@router.get("/admin/staff")
async def get_staff_users(current_user: dict = Depends(get_admin_user)):
    """Get all users with staff roles (admin)."""
    staff = await db.users.find(
        {"roles": {"$in": [ROLE_EMPLOYEE, ROLE_SHOP_ADMIN]}},
        {"_id": 0}
    ).sort("created_at", -1).to_list(500)
    return staff



# ===========================================
# MY TANKS (Customer Tank Management)
# ===========================================

@router.get("/auth/tanks")
async def get_my_tanks(current_user: dict = Depends(get_current_user)):
    """Get current user's tanks."""
    tanks = await db.user_tanks.find(
        {"user_id": current_user["user_id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(10)
    return tanks


@router.post("/auth/tanks")
async def create_tank(tank_data: dict, current_user: dict = Depends(get_current_user)):
    """Add a new tank (max 10 per user)."""
    # Check tank limit
    existing_count = await db.user_tanks.count_documents({"user_id": current_user["user_id"]})
    if existing_count >= 10:
        raise HTTPException(status_code=400, detail="Maximum 10 tanks allowed per user")
    
    tank = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["user_id"],
        "name": tank_data.get("name", "My Tank"),
        "size": tank_data.get("size", ""),
        "fish": tank_data.get("fish", ""),
        "plants": tank_data.get("plants", ""),
        "filter": tank_data.get("filter", ""),
        "lights": tank_data.get("lights", ""),
        "notes": tank_data.get("notes", ""),
        "image_url": tank_data.get("image_url", ""),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.user_tanks.insert_one(tank)
    tank.pop("_id", None)
    return tank


@router.put("/auth/tanks/{tank_id}")
async def update_tank(tank_id: str, tank_data: dict, current_user: dict = Depends(get_current_user)):
    """Update a tank."""
    result = await db.user_tanks.find_one_and_update(
        {"id": tank_id, "user_id": current_user["user_id"]},
        {"$set": {
            "name": tank_data.get("name"),
            "size": tank_data.get("size"),
            "fish": tank_data.get("fish"),
            "plants": tank_data.get("plants"),
            "filter": tank_data.get("filter"),
            "lights": tank_data.get("lights"),
            "notes": tank_data.get("notes"),
            "image_url": tank_data.get("image_url"),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Tank not found")
    result.pop("_id", None)
    return result


@router.delete("/auth/tanks/{tank_id}")
async def delete_tank(tank_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a tank."""
    result = await db.user_tanks.delete_one({"id": tank_id, "user_id": current_user["user_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Tank not found")
    return {"message": "Tank deleted"}


@router.get("/admin/user/{user_id}/tanks")
async def get_user_tanks_admin(user_id: str, current_user: dict = Depends(get_admin_user)):
    """Get a specific user's tanks (for shop admin/staff during service)."""
    tanks = await db.user_tanks.find(
        {"user_id": user_id},
        {"_id": 0}
    ).to_list(10)
    return tanks
