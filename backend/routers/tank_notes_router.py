"""
Tank Shop Notes Router - Shop-specific notes on customer tanks
==============================================================

PERMISSION MODEL:
- Customer Note: Only the customer who owns the tank can create/edit
- Shop Note: Only the Shop Owner/Admin for that specific shop can create/edit
- Staff: View only (both customer note visible if set, shop note visible)
- Cross-shop: Shop A MUST NEVER read or modify Shop B's tank_shop_notes

Tank remains CUSTOMER-OWNED and GLOBAL.
This endpoint manages shop-specific notes/comments about a tank.
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from database import db
from auth import get_current_user
from shop_context import (
    get_shop_context, get_admin_shop_context, get_staff_shop_context,
    validate_customer_tank, validate_tank_context
)
from datetime import datetime, timezone
from typing import Optional
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["tank-notes"])


@router.get("/tanks/{tank_id}")
async def get_linked_tank(tank_id: str, shop_context: dict = Depends(get_shop_context)):
    return await validate_tank_context(tank_id, shop_context)


@router.get("/tanks/{tank_id}/shop-notes")
async def get_tank_shop_note(
    tank_id: str,
    request: Request,
    shop_context: dict = Depends(get_shop_context)
):
    """
    Get the shop-specific note for a tank - SHOP-SCOPED.
    
    Returns the note for the authorized shop only.
    Customer sees their own customer_note (from tank).
    Staff/Admin sees shop_note.
    """
    shop_id = shop_context["shop_id"]
    user_id = shop_context["user_id"]
    user_role = shop_context["user_role_in_shop"]
    
    # Get the tank to verify it exists
    tank = await validate_tank_context(tank_id, shop_context)
    if not tank:
        raise HTTPException(status_code=404, detail="Tank not found")
    
    # Get shop-specific note for THIS shop only
    shop_note = await db.tank_shop_notes.find_one(
        {"tank_id": tank_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    
    result = {
        "tank_id": tank_id,
        "shop_id": shop_id,
        "tank_name": tank.get("name"),
        "tank_owner_id": tank.get("user_id"),
        "customer_note": tank.get("notes", ""),  # From tank itself
        "shop_note": shop_note.get("shop_note", "") if shop_note else "",
        "shop_note_updated_at": shop_note.get("updated_at") if shop_note else None,
        "shop_note_updated_by": shop_note.get("updated_by") if shop_note else None
    }
    
    # If user is the tank owner, they can see they own it
    if tank.get("user_id") == user_id:
        result["is_owner"] = True
    
    return result


@router.put("/tanks/{tank_id}/shop-notes")
async def update_tank_shop_note(
    tank_id: str,
    note_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Update the shop-specific note for a tank - ADMIN ONLY, SHOP-SCOPED.
    
    Only the Shop Owner/Admin for this specific shop can edit.
    The note is private to this shop - other shops cannot see it.
    
    Body:
        shop_note: str - The shop's private note about this tank
    """
    shop_id = shop_context["shop_id"]
    user_id = shop_context["user_id"]
    is_owner = shop_context["is_owner"]
    is_super_admin = shop_context["is_super_admin"]
    
    # Verify tank exists
    tank = await validate_tank_context(tank_id, shop_context)
    if not tank:
        raise HTTPException(status_code=404, detail="Tank not found")
    
    shop_note = note_data.get("shop_note", "")
    if not isinstance(shop_note, str) or len(shop_note) > 5000:
        raise HTTPException(422, detail="Shop note must be text up to 5000 characters")
    now = datetime.now(timezone.utc).isoformat()
    
    # Upsert the shop note
    result = await db.tank_shop_notes.update_one(
        {"tank_id": tank_id, "shop_id": shop_id},  # TENANT FILTER
        {
            "$set": {
                "shop_note": shop_note,
                "updated_by": user_id,
                "updated_by_role": "shop_admin" if is_owner else "super_admin" if is_super_admin else "admin",
                "updated_at": now
            },
            "$setOnInsert": {
                "id": str(uuid.uuid4()),
                "tank_id": tank_id,
                "shop_id": shop_id,
                "created_at": now
            }
        },
        upsert=True
    )
    
    logger.info(f"Updated shop note for tank {tank_id} in shop {shop_id} by user {user_id}")
    
    return {
        "success": True,
        "tank_id": tank_id,
        "shop_id": shop_id,
        "shop_note": shop_note,
        "updated_at": now,
        "updated_by": user_id
    }


@router.delete("/tanks/{tank_id}/shop-notes")
async def delete_tank_shop_note(
    tank_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Delete the shop-specific note for a tank - ADMIN ONLY, SHOP-SCOPED.
    
    Only removes this shop's note - doesn't affect other shops' notes.
    """
    shop_id = shop_context["shop_id"]
    await validate_tank_context(tank_id, shop_context)
    result = await db.tank_shop_notes.delete_one(
        {"tank_id": tank_id, "shop_id": shop_id}  # TENANT FILTER
    )
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Shop note not found for this tank")
    
    logger.info(f"Deleted shop note for tank {tank_id} in shop {shop_id}")
    
    return {"success": True, "tank_id": tank_id, "shop_id": shop_id}


# ============== CUSTOMER ENDPOINTS ==============

@router.put("/tanks/{tank_id}/customer-note")
async def update_tank_customer_note(
    tank_id: str,
    note_data: dict,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Update the customer's own note on their tank.
    
    Only the tank OWNER can edit their customer note.
    This is stored on the tank itself, not in tank_shop_notes.
    """
    user_id = current_user["user_id"]
    
    # Verify tank belongs to this customer
    tank = await validate_customer_tank(tank_id, user_id)
    
    customer_note = note_data.get("customer_note", note_data.get("notes", ""))
    now = datetime.now(timezone.utc).isoformat()
    
    result = await db.user_tanks.find_one_and_update(
        {"id": tank_id, "user_id": user_id},  # Owner verification
        {"$set": {"notes": customer_note, "updated_at": now}},
        return_document=True
    )
    
    if not result:
        raise HTTPException(status_code=404, detail="Tank not found")
    
    result.pop("_id", None)
    return result


# ============== ADMIN VIEW - ALL NOTES FOR SHOP ==============

@router.get("/admin/tank-notes")
async def get_all_tank_notes_for_shop(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Get all tank notes for admin's shop - TENANT ISOLATED.
    
    Returns only notes for this shop.
    """
    shop_id = shop_context["shop_id"]
    
    notes = await db.tank_shop_notes.find(
        {"shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    ).to_list(500)
    
    # Enrich with tank details
    for note in notes:
        tank = await db.user_tanks.find_one(
            {"id": note["tank_id"]},
            {"_id": 0, "name": 1, "user_id": 1}
        )
        if tank:
            note["tank_name"] = tank.get("name")
            note["tank_owner_id"] = tank.get("user_id")
            
            # Get owner name
            owner = await db.users.find_one(
                {"id": tank.get("user_id")},
                {"_id": 0, "name": 1}
            )
            note["tank_owner_name"] = owner.get("name") if owner else "Unknown"
    
    return notes


# ============== STAFF VIEW ==============

@router.get("/staff/tanks/{tank_id}/notes")
async def staff_get_tank_notes(
    tank_id: str,
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """
    Staff view of tank notes - READ ONLY, SHOP-SCOPED.
    
    Staff can view both customer note and shop note for their shop.
    Staff CANNOT edit either note.
    """
    shop_id = shop_context["shop_id"]
    
    # Get the tank
    tank = await validate_tank_context(tank_id, shop_context)
    if not tank:
        raise HTTPException(status_code=404, detail="Tank not found")
    
    # Get shop-specific note for THIS shop only
    shop_note = await db.tank_shop_notes.find_one(
        {"tank_id": tank_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    
    return {
        "tank_id": tank_id,
        "tank_name": tank.get("name"),
        "tank_type": tank.get("tank_type"),
        "tank_size": tank.get("size"),
        "customer_note": tank.get("notes", ""),
        "shop_note": shop_note.get("shop_note", "") if shop_note else "",
        "shop_note_updated_at": shop_note.get("updated_at") if shop_note else None,
        "read_only": True  # Staff cannot edit
    }
