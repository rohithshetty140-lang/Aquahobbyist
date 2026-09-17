"""
Shop Config Router - Shop-specific configuration settings

TENANT SECURITY:
- All endpoints use centralized shop_context authorization
- Owner can read/update their authorized shop's config
- Staff can read config for business flows (tank sizes, etc.)
- Customer cannot modify config
- Super Admin follows existing authorization rules
- shop_id always derived from authorized context, never from request body

CONFIGURATION SCOPE:
This router manages shop-specific operational settings:
- tank_sizes: Available tank size options for this shop
- min_product_order_value: Minimum order amount for products
- reschedule_restriction_enabled: Whether booking reschedule has time limit
- reschedule_restriction_hours: Hours before booking when reschedule is blocked
- faq_responses: Shop-specific AI/FAQ context
"""

from fastapi import APIRouter, HTTPException, Depends, Request, Header
from database import db
from auth import get_current_user, get_admin_user
from shop_context import (
    get_admin_shop_context, get_shop_context, get_optional_shop_context
)
from datetime import datetime, timezone
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/shop-config", tags=["shop-config"])

SETTINGS_TYPE = "shop_config"


# ============== DEFAULT CONFIGURATION ==============

def get_default_shop_config(shop_id: str) -> dict:
    """Get default shop config values."""
    return {
        "type": SETTINGS_TYPE,
        "shop_id": shop_id,
        "tank_sizes": [
            {"key": "small", "label": "Small (up to 20 gallons)", "sort_order": 1},
            {"key": "medium", "label": "Medium (20-50 gallons)", "sort_order": 2},
            {"key": "large", "label": "Large (50+ gallons)", "sort_order": 3}
        ],
        "min_product_order_value": 0,  # Default: no minimum
        "reschedule_restriction_enabled": False,
        "reschedule_restriction_hours": 24,
        "faq_responses": {
            "cycle": "New tanks need 4-6 weeks to cycle. Add fish slowly, test water weekly.",
            "dying": "Check water temperature, ammonia levels, and recent changes.",
            "feeding": "Feed 1-2 times daily, only what fish can consume in 2-3 minutes.",
            "tank size": "General rule: 1 inch of fish per gallon for small fish.",
            "water change": "Change 10-25% water weekly. Use a dechlorinator.",
            "filter": "Clean filter media monthly in old tank water.",
            "plants": "Live plants help water quality. Start with hardy species."
        }
    }


async def get_shop_config(shop_id: str) -> dict:
    """
    Get shop configuration from database.
    
    Returns shop-specific config if exists, otherwise returns defaults.
    Always returns a valid config structure.
    """
    config = await db.settings.find_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {"_id": 0}
    )
    
    if config:
        # Merge with defaults to ensure all keys exist
        defaults = get_default_shop_config(shop_id)
        for key in defaults:
            if key not in config:
                config[key] = defaults[key]
        return config
    
    # Return defaults (not persisted until first update)
    return get_default_shop_config(shop_id)


async def get_shop_config_field(shop_id: str, field: str, default=None):
    """
    Get a specific field from shop config.
    
    Efficient single-field lookup with default fallback.
    """
    config = await db.settings.find_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {"_id": 0, field: 1}
    )
    
    if config and field in config:
        return config[field]
    
    # Get from defaults
    defaults = get_default_shop_config(shop_id)
    return defaults.get(field, default)


# ============== OWNER APIs ==============

@router.get("")
async def get_config(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Get shop configuration.
    
    Owner can read their authorized shop's config.
    """
    shop_id = shop_context["shop_id"]
    config = await get_shop_config(shop_id)
    
    # Remove internal fields from response
    response = {k: v for k, v in config.items() if k not in ["_id"]}
    return response


@router.put("")
async def update_config(
    config_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Update shop configuration.
    
    Owner can update their authorized shop's config.
    Only allowed fields are updated.
    """
    shop_id = shop_context["shop_id"]
    user_id = shop_context.get("user_id")
    if "min_product_order_value" in config_data:
        value = config_data["min_product_order_value"]
        import math
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise HTTPException(422, detail="Minimum order amount must be a non-negative number")
    if "reschedule_restriction_hours" in config_data and config_data["reschedule_restriction_hours"] not in [12, 24, 48]:
        raise HTTPException(422, detail="Reschedule restriction must be 12, 24 or 48 hours")
    # Get current config
    current = await get_shop_config(shop_id)
    
    # Allowed update fields
    allowed_fields = [
        "tank_sizes",
        "min_product_order_value",
        "reschedule_restriction_enabled",
        "reschedule_restriction_hours",
        "faq_responses"
    ]
    
    # Update only allowed fields
    for field in allowed_fields:
        if field in config_data:
            current[field] = config_data[field]
    
    # Set metadata
    current["type"] = SETTINGS_TYPE
    current["shop_id"] = shop_id
    current["updated_at"] = datetime.now(timezone.utc).isoformat()
    current["updated_by"] = user_id
    
    # Upsert (create or update)
    await db.settings.update_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {"$set": current},
        upsert=True
    )
    
    # Remove internal fields from response
    response = {k: v for k, v in current.items() if k not in ["_id"]}
    return response


@router.put("/tank-sizes")
async def update_tank_sizes(
    tank_sizes: List[dict],
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update tank sizes for shop."""
    shop_id = shop_context["shop_id"]
    user_id = shop_context.get("user_id")
    
    await db.settings.update_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {
            "$set": {
                "tank_sizes": tank_sizes,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "updated_by": user_id
            },
            "$setOnInsert": {
                "type": SETTINGS_TYPE,
                "shop_id": shop_id
            }
        },
        upsert=True
    )
    
    return {"success": True, "tank_sizes": tank_sizes}


@router.put("/order-settings")
async def update_order_settings(
    settings: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update order-related settings (min order value)."""
    shop_id = shop_context["shop_id"]
    user_id = shop_context.get("user_id")
    
    update_data = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_by": user_id
    }
    
    if "min_product_order_value" in settings:
        update_data["min_product_order_value"] = settings["min_product_order_value"]
    
    await db.settings.update_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {
            "$set": update_data,
            "$setOnInsert": {
                "type": SETTINGS_TYPE,
                "shop_id": shop_id
            }
        },
        upsert=True
    )
    
    return {"success": True, **update_data}


@router.put("/reschedule-settings")
async def update_reschedule_settings(
    settings: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update reschedule restriction settings."""
    shop_id = shop_context["shop_id"]
    user_id = shop_context.get("user_id")
    
    update_data = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_by": user_id
    }
    
    if "reschedule_restriction_enabled" in settings:
        update_data["reschedule_restriction_enabled"] = settings["reschedule_restriction_enabled"]
    if "reschedule_restriction_hours" in settings:
        update_data["reschedule_restriction_hours"] = settings["reschedule_restriction_hours"]
    
    await db.settings.update_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {
            "$set": update_data,
            "$setOnInsert": {
                "type": SETTINGS_TYPE,
                "shop_id": shop_id
            }
        },
        upsert=True
    )
    
    return {"success": True, **update_data}


@router.put("/faq-responses")
async def update_faq_responses(
    faq_responses: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update FAQ responses for AI context."""
    shop_id = shop_context["shop_id"]
    user_id = shop_context.get("user_id")
    
    await db.settings.update_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {
            "$set": {
                "faq_responses": faq_responses,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "updated_by": user_id
            },
            "$setOnInsert": {
                "type": SETTINGS_TYPE,
                "shop_id": shop_id
            }
        },
        upsert=True
    )
    
    return {"success": True, "faq_responses": faq_responses}


# ============== PUBLIC/CUSTOMER APIs ==============

@router.get("/public")
async def get_public_config(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """
    Get public shop configuration (no auth required).
    
    Returns only public-safe fields:
    - tank_sizes (for booking/service forms)
    - min_product_order_value (for cart validation)
    
    If X-Shop-Id provided, returns shop-specific config.
    Otherwise falls back to global config.
    """
    if not x_shop_id:
        # No shop context - return global defaults for backward compatibility
        # This allows gradual migration
        app_config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
        business_config = await db.settings.find_one({"type": "business_config"}, {"_id": 0})
        
        return {
            "tank_sizes": business_config.get("tank_sizes", []) if business_config else [],
            "min_product_order_value": app_config.get("min_product_order_value", 0) if app_config else 0,
            "source": "global_fallback"
        }
    
    # Shop-specific config
    config = await get_shop_config(x_shop_id)
    
    return {
        "shop_id": x_shop_id,
        "tank_sizes": config.get("tank_sizes", []),
        "min_product_order_value": config.get("min_product_order_value", 0),
        "source": "shop_config"
    }


# ============== HELPER FUNCTIONS FOR OTHER ROUTERS ==============

async def get_shop_min_order_value(shop_id: str) -> int:
    """
    Get minimum order value for a shop.
    
    Used by order_router for validation.
    Falls back to global app_config if no shop_config exists.
    """
    # Try shop-specific config first
    config = await db.settings.find_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {"_id": 0, "min_product_order_value": 1}
    )
    
    if config and "min_product_order_value" in config:
        return config["min_product_order_value"]
    
    # Fallback to global app_config (during migration)
    app_config = await db.settings.find_one(
        {"type": "app_config"},
        {"_id": 0, "min_product_order_value": 1}
    )
    
    if app_config and "min_product_order_value" in app_config:
        return app_config["min_product_order_value"]
    
    return 0  # Default: no minimum


async def get_shop_reschedule_settings(shop_id: str) -> dict:
    """
    Get reschedule restriction settings for a shop.
    
    Used by booking_router for reschedule validation.
    Falls back to global app_config if no shop_config exists.
    """
    # Try shop-specific config first
    config = await db.settings.find_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {"_id": 0, "reschedule_restriction_enabled": 1, "reschedule_restriction_hours": 1}
    )
    
    if config and "reschedule_restriction_enabled" in config:
        return {
            "enabled": config.get("reschedule_restriction_enabled", False),
            "hours": config.get("reschedule_restriction_hours", 24)
        }
    
    # Fallback to global app_config (during migration)
    app_config = await db.settings.find_one(
        {"type": "app_config"},
        {"_id": 0, "reschedule_restriction_enabled": 1, "reschedule_restriction_hours": 1}
    )
    
    if app_config:
        return {
            "enabled": app_config.get("reschedule_restriction_enabled", False),
            "hours": app_config.get("reschedule_restriction_hours", 24)
        }
    
    return {"enabled": False, "hours": 24}


async def get_shop_tank_sizes(shop_id: str) -> list:
    """
    Get tank sizes for a shop.
    
    Used by public config and service forms.
    Falls back to global business_config if no shop_config exists.
    """
    # Try shop-specific config first
    config = await db.settings.find_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {"_id": 0, "tank_sizes": 1}
    )
    
    if config and "tank_sizes" in config:
        return config["tank_sizes"]
    
    # Fallback to global business_config (during migration)
    business_config = await db.settings.find_one(
        {"type": "business_config"},
        {"_id": 0, "tank_sizes": 1}
    )
    
    if business_config and "tank_sizes" in business_config:
        return business_config["tank_sizes"]
    
    # Default tank sizes
    return [
        {"key": "small", "label": "Small (up to 20 gallons)", "sort_order": 1},
        {"key": "medium", "label": "Medium (20-50 gallons)", "sort_order": 2},
        {"key": "large", "label": "Large (50+ gallons)", "sort_order": 3}
    ]


async def get_shop_faq_responses(shop_id: str) -> dict:
    """
    Get FAQ responses for a shop (AI context).
    
    Used by chat_router for AI responses.
    Falls back to global business_config if no shop_config exists.
    """
    # Try shop-specific config first
    config = await db.settings.find_one(
        {"type": SETTINGS_TYPE, "shop_id": shop_id},
        {"_id": 0, "faq_responses": 1}
    )
    
    if config and "faq_responses" in config:
        return config["faq_responses"]
    
    # Fallback to global business_config (during migration)
    business_config = await db.settings.find_one(
        {"type": "business_config"},
        {"_id": 0, "faq_responses": 1}
    )
    
    if business_config and "faq_responses" in business_config:
        return business_config["faq_responses"]
    
    return {}
