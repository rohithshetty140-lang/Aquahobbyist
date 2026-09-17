"""Config router - Business config, app settings, social links, UPI."""
from fastapi import APIRouter, HTTPException, Depends, Header, Request
from database import db
from auth import get_current_user, get_admin_user, get_super_admin
from shop_context import get_admin_shop_context, get_optional_shop_context
from datetime import datetime, timezone
from typing import List, Optional

router = APIRouter(tags=["config"])


# ============== DEFAULT BUSINESS CONFIGURATION ==============
def get_default_business_config():
    """Default business configuration - used as fallback."""
    return {
        "type": "business_config",
        "tank_sizes": [
            {"key": "small", "label": "Small (up to 20 gallons)", "sort_order": 1},
            {"key": "medium", "label": "Medium (20-50 gallons)", "sort_order": 2},
            {"key": "large", "label": "Large (50+ gallons)", "sort_order": 3}
        ],
        "time_slots": [
            {"slot": "09:00 AM", "label": "9:00 AM - 11:00 AM", "active": True, "sort_order": 1},
            {"slot": "10:00 AM", "label": "10:00 AM - 12:00 PM", "active": True, "sort_order": 2},
            {"slot": "11:00 AM", "label": "11:00 AM - 1:00 PM", "active": True, "sort_order": 3},
            {"slot": "12:00 PM", "label": "12:00 PM - 2:00 PM", "active": True, "sort_order": 4},
            {"slot": "02:00 PM", "label": "2:00 PM - 4:00 PM", "active": True, "sort_order": 5},
            {"slot": "03:00 PM", "label": "3:00 PM - 5:00 PM", "active": True, "sort_order": 6},
            {"slot": "04:00 PM", "label": "4:00 PM - 6:00 PM", "active": True, "sort_order": 7},
            {"slot": "05:00 PM", "label": "5:00 PM - 7:00 PM", "active": True, "sort_order": 8}
        ],
        "working_days": {
            "monday": True, "tuesday": True, "wednesday": True,
            "thursday": True, "friday": True, "saturday": True, "sunday": False
        },
        "booking_statuses": [
            {"key": "requested", "label": "Requested", "color": "amber", "sort_order": 1},
            {"key": "confirmed", "label": "Confirmed", "color": "emerald", "sort_order": 2},
            {"key": "rescheduled", "label": "Rescheduled", "color": "sky", "sort_order": 3},
            {"key": "completed", "label": "Completed", "color": "slate", "sort_order": 4},
            {"key": "cancelled", "label": "Cancelled", "color": "red", "sort_order": 5}
        ],
        "order_statuses": [
            {"key": "requested", "label": "Requested", "color": "amber", "sort_order": 1},
            {"key": "confirmed", "label": "Confirmed", "color": "emerald", "sort_order": 2},
            {"key": "in_progress", "label": "In Progress", "color": "sky", "sort_order": 3},
            {"key": "completed", "label": "Completed", "color": "slate", "sort_order": 4},
            {"key": "cancelled", "label": "Cancelled", "color": "red", "sort_order": 5}
        ],
        "payment_methods": [
            {"key": "cod", "label": "Cash on Delivery", "active": True},
            {"key": "upi", "label": "UPI Payment", "active": True}
        ],
        "product_categories": [
            {"key": "food", "label": "Fish Food", "sort_order": 1},
            {"key": "equipment", "label": "Equipment", "sort_order": 2},
            {"key": "decor", "label": "Decorations", "sort_order": 3},
            {"key": "medicine", "label": "Medicine & Treatments", "sort_order": 4},
            {"key": "accessories", "label": "Accessories", "sort_order": 5},
            {"key": "general", "label": "General", "sort_order": 6}
        ],
        "faq_responses": {
            "cycle": "New tanks need 4-6 weeks to cycle. Add fish slowly, test water weekly. Consider booking our setup service.",
            "dying": "Check water temperature, ammonia levels, and recent changes. For serious issues, book a maintenance visit with us.",
            "feeding": "Feed 1-2 times daily, only what fish can consume in 2-3 minutes. Overfeeding is common and harmful.",
            "tank size": "General rule: 1 inch of fish per gallon for small fish. Goldfish need 20+ gallons each.",
            "water change": "Change 10-25% water weekly. Use a dechlorinator and match temperature.",
            "filter": "Clean filter media monthly in old tank water. Never use tap water directly.",
            "plants": "Live plants help water quality. Start with hardy species like Java Fern or Anubias."
        },
        "business_info": {
            "name": "Aquaworld Nature Gallery",
            "tagline": "Professional Aquarium Service",
            "location": "Hiranandani, Thane",
            "whatsapp": "",
            "instagram": "",
            "email": ""
        }
    }


async def get_business_config():
    """Get business configuration from database with defaults."""
    config = await db.settings.find_one({"type": "business_config"}, {"_id": 0})
    if not config:
        return get_default_business_config()
    # Merge with defaults to ensure all keys exist
    defaults = get_default_business_config()
    for key in defaults:
        if key not in config:
            config[key] = defaults[key]
    return config


# ============== PUBLIC CONFIG ==============
@router.get("/config/public")
async def get_public_config(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """
    Get public configuration (no auth required).
    
    If X-Shop-Id provided, returns shop-specific tank_sizes, min_order, and UPI.
    Otherwise falls back to global business_config/app_config.
    UPI settings are ONLY returned if shop-specific config exists.
    """
    config = await get_business_config()
    
    # Get app config for AI settings (platform-wide)
    app_config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    ai_enabled = True  # Default to enabled
    if app_config:
        ai_enabled = app_config.get("ai_enabled", True)
    
    # Get shop-specific values if shop_id provided
    if x_shop_id:
        from routers.shop_config_router import get_shop_tank_sizes, get_shop_min_order_value
        tank_sizes = await get_shop_tank_sizes(x_shop_id)
        min_order = await get_shop_min_order_value(x_shop_id)
        
        # Get shop-specific UPI settings (NO global fallback for security)
        upi_settings = await db.settings.find_one(
            {"type": "upi_settings", "shop_id": x_shop_id}, 
            {"_id": 0}
        )
    else:
        tank_sizes = config.get("tank_sizes", [])
        min_order = app_config.get("min_product_order_value", 0) if app_config else 0
        # No UPI for unidentified shop context
        upi_settings = None
    
    return {
        "tank_sizes": tank_sizes,
        "time_slots": config.get("time_slots", []),
        "working_days": config.get("working_days", {}),
        "payment_methods": config.get("payment_methods", []),
        "product_categories": config.get("product_categories", []),
        "business_info": config.get("business_info", {}),
        "min_product_order_value": min_order,
        "ai_enabled": ai_enabled,
        "upi_enabled": upi_settings.get("upi_enabled", False) if upi_settings else False,
        "upi_id": upi_settings.get("upi_id", "") if upi_settings else "",
        "upi_number": upi_settings.get("upi_number", "") if upi_settings else "",
        "upi_qr_url": upi_settings.get("upi_qr_url", "") if upi_settings else "",
        "upi_configured": upi_settings is not None  # NEW: indicates if UPI is configured for this shop
    }


@router.get("/config/business")
async def get_business_config_endpoint():
    """Get business config (auth required)."""
    config = await get_business_config()
    return {
        "tank_sizes": config.get("tank_sizes", []),
        "time_slots": config.get("time_slots", []),
        "payment_methods": config.get("payment_methods", []),
        "product_categories": config.get("product_categories", []),
        "business_info": config.get("business_info", {})
    }


# ============== ADMIN CONFIG ==============
@router.get("/admin/config/business")
async def get_business_config_admin(current_user: dict = Depends(get_admin_user)):
    """Get full business configuration (admin)."""
    return await get_business_config()


@router.put("/admin/config/business")
async def update_business_config(
    update_data: dict,
    current_user: dict = Depends(get_super_admin)
):
    """Update business configuration (Super Admin only)."""
    current = await get_business_config()
    
    for key, value in update_data.items():
        if key != "_id" and key != "type":
            current[key] = value
    
    current["type"] = "business_config"
    current["updated_at"] = datetime.now(timezone.utc).isoformat()
    current["updated_by"] = current_user["user_id"]
    
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": current},
        upsert=True
    )
    
    current.pop("_id", None)
    return current


@router.put("/admin/config/business/tank-sizes")
async def update_tank_sizes(
    tank_sizes: List[dict],
    current_user: dict = Depends(get_admin_user)
):
    """Update tank sizes configuration."""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"tank_sizes": tank_sizes, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "tank_sizes": tank_sizes}


@router.put("/admin/config/business/time-slots")
async def update_time_slots_config(
    time_slots: List[dict],
    current_user: dict = Depends(get_admin_user)
):
    """Update time slots configuration."""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"time_slots": time_slots, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "time_slots": time_slots}


@router.put("/admin/config/business/categories")
async def update_product_categories(
    product_categories: List[dict],
    current_user: dict = Depends(get_admin_user)
):
    """Update product categories configuration."""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"product_categories": product_categories, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "product_categories": product_categories}


@router.put("/admin/config/business/faq")
async def update_faq_responses(
    faq_responses: dict,
    current_user: dict = Depends(get_super_admin)
):
    """Update FAQ responses (Super Admin only - affects AI)."""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"faq_responses": faq_responses, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "faq_responses": faq_responses}


@router.put("/admin/config/business/info")
async def update_business_info(
    business_info: dict,
    current_user: dict = Depends(get_admin_user)
):
    """Update business information (name, tagline, contact)."""
    await db.settings.update_one(
        {"type": "business_config"},
        {"$set": {"business_info": business_info, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"success": True, "business_info": business_info}


# ============== SOCIAL LINKS ==============
@router.get("/settings/social")
async def get_social_links():
    """Get social media links (public)."""
    settings = await db.settings.find_one({"type": "social_links"}, {"_id": 0})
    if not settings:
        return {
            "whatsapp": "",
            "whatsapp_number": "",
            "whatsapp_link": "",
            "instagram": "",
            "instagram_link": "",
            "facebook": "",
            "youtube": "",
            "whatsapp_active": False,
            "instagram_active": False
        }
    # Ensure both formats are available for backward compatibility
    return {
        "whatsapp": settings.get("whatsapp", ""),
        "whatsapp_number": settings.get("whatsapp_number", settings.get("whatsapp", "")),
        "whatsapp_link": settings.get("whatsapp_link", ""),
        "instagram": settings.get("instagram", ""),
        "instagram_link": settings.get("instagram_link", settings.get("instagram", "")),
        "facebook": settings.get("facebook", ""),
        "youtube": settings.get("youtube", ""),
        "whatsapp_active": bool(settings.get("whatsapp_number") or settings.get("whatsapp") or settings.get("whatsapp_link")),
        "instagram_active": bool(settings.get("instagram_link") or settings.get("instagram"))
    }


@router.put("/admin/settings/social")
async def update_social_links(links: dict, current_user: dict = Depends(get_admin_user)):
    """Update social media links."""
    # Support both old and new field names
    whatsapp_number = links.get("whatsapp_number") or links.get("whatsapp", "")
    whatsapp_link = links.get("whatsapp_link", "")
    instagram_link = links.get("instagram_link") or links.get("instagram", "")
    
    social = {
        "type": "social_links",
        "whatsapp": whatsapp_number,  # Legacy field
        "whatsapp_number": whatsapp_number,
        "whatsapp_link": whatsapp_link,
        "instagram": instagram_link,  # Legacy field
        "instagram_link": instagram_link,
        "facebook": links.get("facebook", ""),
        "youtube": links.get("youtube", ""),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.settings.update_one({"type": "social_links"}, {"$set": social}, upsert=True)
    return {
        **social,
        "whatsapp_active": bool(whatsapp_number or whatsapp_link),
        "instagram_active": bool(instagram_link)
    }


# ============== APP CONFIG (Admin Control Center) ==============
@router.get("/admin/config")
async def get_app_config(current_user: dict = Depends(get_admin_user)):
    """Get app configuration."""
    config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    return config or {
        "admin_phone": "9221802706",
        "ai_enabled": True,
        "ai_daily_limit": 3,
        "reschedule_restriction_enabled": False,
        "reschedule_restriction_hours": 24,
        "min_product_order_value": 500
    }


@router.put("/admin/config")
async def update_app_config(config_data: dict, current_user: dict = Depends(get_super_admin)):
    """Update app configuration (Super Admin only)."""
    current = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    if not current:
        current = {
            "admin_phone": "9221802706",
            "ai_enabled": True,
            "ai_daily_limit": 3,
            "reschedule_restriction_enabled": False,
            "reschedule_restriction_hours": 24,
            "min_product_order_value": 500
        }
    
    for key, value in config_data.items():
        if value is not None and key not in ["_id", "type"]:
            current[key] = value
    
    current["type"] = "app_config"
    current["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.settings.update_one({"type": "app_config"}, {"$set": current}, upsert=True)
    return current


# ============== UPI SETTINGS (SHOP-SCOPED) ==============

@router.get("/admin/upi-settings")
async def get_upi_settings(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Get UPI payment settings for authorized shop.
    
    TENANT SECURITY:
    - shop_id derived from authorized context (NOT from request)
    - Owner can only access their own shop's UPI
    - Super Admin can access via shop context
    """
    shop_id = shop_context["shop_id"]
    
    # Get shop-specific UPI settings
    settings = await db.settings.find_one(
        {"type": "upi_settings", "shop_id": shop_id}, 
        {"_id": 0}
    )
    
    if settings:
        return settings
    
    # Return empty/not configured state (NOT global fallback)
    return {
        "upi_enabled": False, 
        "upi_id": "", 
        "upi_number": "", 
        "upi_qr_url": "",
        "shop_id": shop_id,
        "configured": False,
        "message": "UPI not configured for this shop"
    }


@router.put("/admin/upi-settings")
async def update_upi_settings(
    settings: dict, 
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Update UPI payment settings for authorized shop.
    
    TENANT SECURITY:
    - shop_id derived from authorized context (NOT from request body)
    - Owner can only update their own shop's UPI
    - Body shop_id is IGNORED for security
    """
    shop_id = shop_context["shop_id"]
    user_id = shop_context.get("user_id")
    
    upi = {
        "type": "upi_settings",
        "shop_id": shop_id,  # Always from authorized context
        "upi_enabled": settings.get("upi_enabled", False),
        "upi_id": settings.get("upi_id", ""),
        "upi_number": settings.get("upi_number", ""),
        "upi_qr_url": settings.get("upi_qr_url", ""),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_by": user_id
    }
    
    # Upsert shop-specific UPI settings
    await db.settings.update_one(
        {"type": "upi_settings", "shop_id": shop_id}, 
        {"$set": upi}, 
        upsert=True
    )
    
    return {**upi, "configured": True}
