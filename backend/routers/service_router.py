"""Service router - Services, extra charges, pricing with TENANT SECURITY."""
from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from database import db
from auth import get_current_user, get_admin_user
from shop_context import get_admin_shop_context, LEGACY_SHOP_ID
from datetime import datetime, timezone
import uuid
from models.service_config import ServiceInput, ChargeInput
from pydantic import ValidationError


def validated(model, data):
    try:
        return model.model_validate(data).model_dump()
    except ValidationError as error:
        raise HTTPException(422, detail="; ".join(e["msg"] for e in error.errors()))

router = APIRouter(tags=["services"])


@router.get("/services")
async def get_active_services(x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")):
    """Get all active services - SHOP-SCOPED if header provided."""
    query = {"is_active": True}
    
    if x_shop_id:
        query["shop_id"] = x_shop_id
    else:
        return []
    
    services = await db.services.find(query, {"_id": 0}).to_list(50)
    return services


@router.get("/admin/services")
async def get_all_services(shop_context: dict = Depends(get_admin_shop_context)):
    """Get all services for admin's shop - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    services = await db.services.find(
        {"shop_id": shop_id},
        {"_id": 0}
    ).to_list(50)
    return services


@router.post("/admin/services")
async def create_service(
    service_data: dict,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Create a new service - SCOPED TO ADMIN'S SHOP."""
    shop_id = shop_context["shop_id"]
    now = datetime.now(timezone.utc).isoformat()
    service_data = validated(ServiceInput, service_data)
    duplicate = await db.services.find_one({"shop_id": shop_id, "service_key": service_data["service_key"]}, {"_id": 0, "id": 1})
    if duplicate:
        raise HTTPException(409, detail="A service with this key already exists in this shop")
    
    pricing = service_data.get("pricing", {})
    if hasattr(pricing, "dict"):
        pricing = pricing.dict()
    
    service = {
        "id": str(uuid.uuid4()),
        "shop_id": shop_id,  # TENANT ISOLATION
        "name": service_data.get("name"),
        "service_key": service_data.get("service_key"),
        "description": service_data.get("description", ""),
        "pricing": pricing,
        "category": service_data["category"],
        "tank_size": service_data["tank_size"],
        "unit": service_data["unit"],
        "price": service_data["price"],
        "is_active": service_data.get("is_active", True),
        "created_at": now,
        "updated_at": now
    }
    await db.services.insert_one(service)
    service.pop("_id", None)
    return service


@router.put("/admin/services/{service_id}")
async def update_service(
    service_id: str,
    service_data: dict,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update a service - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    # Verify service belongs to this shop
    existing = await db.services.find_one(
        {"id": service_id, "shop_id": shop_id},
        {"_id": 0}
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Service not found")
    service_data = validated(ServiceInput, {**existing, **service_data})
    duplicate = await db.services.find_one({"shop_id": shop_id, "service_key": service_data["service_key"], "id": {"$ne": service_id}}, {"_id": 0, "id": 1})
    if duplicate:
        raise HTTPException(409, detail="A service with this key already exists in this shop")
    
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    for field in ["name", "service_key", "description", "is_active", "category", "tank_size", "unit", "price"]:
        if field in service_data:
            update_fields[field] = service_data[field]
    
    if "pricing" in service_data:
        pricing = service_data["pricing"]
        if hasattr(pricing, "dict"):
            pricing = pricing.dict()
        update_fields["pricing"] = pricing
    
    result = await db.services.find_one_and_update(
        {"id": service_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": update_fields},
        return_document=True
    )
    if result:
        result.pop("_id", None)
    return result


@router.delete("/admin/services/{service_id}")
async def delete_service(
    service_id: str,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Soft delete a service - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    result = await db.services.update_one(
        {"id": service_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Service not found")
    return {"success": True}


# ============== EXTRA CHARGES ==============
@router.get("/extra-charges")
async def get_active_extra_charges(x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")):
    """Get all active extra charges - SHOP-SCOPED if header provided."""
    query = {"is_active": True}
    
    if x_shop_id:
        query["shop_id"] = x_shop_id
    else:
        return []
    
    charges = await db.extra_charges.find(query, {"_id": 0}).to_list(50)
    return charges


@router.get("/admin/extra-charges")
async def get_all_extra_charges(shop_context: dict = Depends(get_admin_shop_context)):
    """Get all extra charges for admin's shop - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    charges = await db.extra_charges.find(
        {"shop_id": shop_id},
        {"_id": 0}
    ).to_list(50)
    return charges


@router.post("/admin/extra-charges")
async def create_extra_charge(
    charge_data: dict,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Create a new extra charge - SCOPED TO ADMIN'S SHOP."""
    shop_id = shop_context["shop_id"]
    now = datetime.now(timezone.utc).isoformat()
    charge_data = validated(ChargeInput, charge_data)
    charge = {
        "id": str(uuid.uuid4()),
        "shop_id": shop_id,  # TENANT ISOLATION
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
async def update_extra_charge(
    charge_id: str,
    charge_data: dict,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update an extra charge - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    existing = await db.extra_charges.find_one({"id": charge_id, "shop_id": shop_id}, {"_id": 0})
    if not existing:
        raise HTTPException(404, detail="Extra charge not found")
    charge_data = validated(ChargeInput, {**existing, **charge_data})
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    for field in ["name", "description", "price", "is_active"]:
        if field in charge_data and charge_data[field] is not None:
            update_fields[field] = charge_data[field]
    
    result = await db.extra_charges.find_one_and_update(
        {"id": charge_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": update_fields},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Extra charge not found")
    result.pop("_id", None)
    return result


@router.delete("/admin/extra-charges/{charge_id}")
async def delete_extra_charge(
    charge_id: str,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Soft delete an extra charge - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    result = await db.extra_charges.update_one(
        {"id": charge_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Extra charge not found")
    return {"success": True}
