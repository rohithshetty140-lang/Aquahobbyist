"""Service router - Services, extra charges, and pricing management."""
from fastapi import APIRouter, HTTPException, Depends
from database import db
from auth import get_current_user, get_admin_user
from datetime import datetime, timezone
import uuid

router = APIRouter(tags=["services"])


@router.get("/services")
async def get_active_services():
    """Get all active services (public)."""
    services = await db.services.find({"is_active": True}, {"_id": 0}).to_list(50)
    return services


@router.get("/admin/services")
async def get_all_services(current_user: dict = Depends(get_admin_user)):
    """Get all services including inactive (admin)."""
    services = await db.services.find({}, {"_id": 0}).to_list(50)
    return services


@router.post("/admin/services")
async def create_service(service_data: dict, current_user: dict = Depends(get_admin_user)):
    """Create a new service."""
    now = datetime.now(timezone.utc).isoformat()
    
    # Convert pricing if it's a Pydantic model
    pricing = service_data.get("pricing", {})
    if hasattr(pricing, "dict"):
        pricing = pricing.dict()
    
    service = {
        "id": str(uuid.uuid4()),
        "name": service_data.get("name"),
        "service_key": service_data.get("service_key"),
        "description": service_data.get("description", ""),
        "pricing": pricing,
        "is_active": service_data.get("is_active", True),
        "created_at": now,
        "updated_at": now
    }
    await db.services.insert_one(service)
    service.pop("_id", None)
    return service


@router.put("/admin/services/{service_id}")
async def update_service(service_id: str, service_data: dict, current_user: dict = Depends(get_admin_user)):
    """Update a service."""
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    for field in ["name", "service_key", "description", "is_active"]:
        if field in service_data and service_data[field] is not None:
            update_fields[field] = service_data[field]
    
    if "pricing" in service_data:
        pricing = service_data["pricing"]
        if hasattr(pricing, "dict"):
            pricing = pricing.dict()
        update_fields["pricing"] = pricing
    
    result = await db.services.find_one_and_update(
        {"id": service_id},
        {"$set": update_fields},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Service not found")
    result.pop("_id", None)
    return result


@router.delete("/admin/services/{service_id}")
async def delete_service(service_id: str, current_user: dict = Depends(get_admin_user)):
    """Soft delete a service (set inactive)."""
    result = await db.services.update_one(
        {"id": service_id},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Service not found")
    return {"success": True}


# ============== EXTRA CHARGES ==============
@router.get("/extra-charges")
async def get_active_extra_charges():
    """Get all active extra charges (public)."""
    charges = await db.extra_charges.find({"is_active": True}, {"_id": 0}).to_list(50)
    return charges


@router.get("/admin/extra-charges")
async def get_all_extra_charges(current_user: dict = Depends(get_admin_user)):
    """Get all extra charges including inactive (admin)."""
    charges = await db.extra_charges.find({}, {"_id": 0}).to_list(50)
    return charges


@router.post("/admin/extra-charges")
async def create_extra_charge(charge_data: dict, current_user: dict = Depends(get_admin_user)):
    """Create a new extra charge."""
    now = datetime.now(timezone.utc).isoformat()
    charge = {
        "id": str(uuid.uuid4()),
        "name": charge_data.get("name"),
        "description": charge_data.get("description", ""),
        "price": charge_data.get("price", 0),
        "is_active": charge_data.get("is_active", True),
        "created_at": now
    }
    await db.extra_charges.insert_one(charge)
    charge.pop("_id", None)
    return charge


@router.put("/admin/extra-charges/{charge_id}")
async def update_extra_charge(charge_id: str, charge_data: dict, current_user: dict = Depends(get_admin_user)):
    """Update an extra charge."""
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    for field in ["name", "description", "price", "is_active"]:
        if field in charge_data and charge_data[field] is not None:
            update_fields[field] = charge_data[field]
    
    result = await db.extra_charges.find_one_and_update(
        {"id": charge_id},
        {"$set": update_fields},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Extra charge not found")
    result.pop("_id", None)
    return result


@router.delete("/admin/extra-charges/{charge_id}")
async def delete_extra_charge(charge_id: str, current_user: dict = Depends(get_admin_user)):
    """Soft delete an extra charge (set inactive)."""
    result = await db.extra_charges.update_one(
        {"id": charge_id},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Extra charge not found")
    return {"success": True}
