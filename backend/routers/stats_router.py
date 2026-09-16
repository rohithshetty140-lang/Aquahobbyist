"""
Stats Router - Admin statistics and exports with tenant isolation
=================================================================

TENANT SECURITY APPLIED (CRITICAL):
- All stats are shop-scoped - no global aggregation exposed to shop admins
- Exports only include authorized shop's data
- Super admin may access platform-level aggregation (with explicit flag)
- Cross-shop data aggregation blocked
"""
from fastapi import APIRouter, HTTPException, Depends, Request, Query
from database import db
from auth import get_admin_user, ROLE_SUPER_ADMIN
from shop_context import get_admin_shop_context, LEGACY_SHOP_ID
from datetime import datetime, timezone, timedelta
from typing import Optional
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["stats"])


@router.get("/admin/stats")
async def get_admin_stats(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Get dashboard statistics for admin's shop - TENANT ISOLATED.
    
    Returns only data for the authorized shop.
    Super admins see the same shop-scoped view (not platform-wide).
    """
    shop_id = shop_context["shop_id"]
    
    # All counts are shop-scoped
    stats = {
        "bookings": {
            "total": await db.bookings.count_documents({"shop_id": shop_id}),
            "requested": await db.bookings.count_documents({"shop_id": shop_id, "status": "requested"}),
            "confirmed": await db.bookings.count_documents({"shop_id": shop_id, "status": "confirmed"}),
            "completed": await db.bookings.count_documents({"shop_id": shop_id, "status": "completed"}),
            "cancelled": await db.bookings.count_documents({"shop_id": shop_id, "status": "cancelled"})
        },
        "orders": {
            "total": await db.product_orders.count_documents({"shop_id": shop_id}),
            "pending": await db.product_orders.count_documents({"shop_id": shop_id, "status": "pending"}),
            "confirmed": await db.product_orders.count_documents({"shop_id": shop_id, "status": "confirmed"}),
            "delivered": await db.product_orders.count_documents({"shop_id": shop_id, "status": "delivered"}),
            "cancelled": await db.product_orders.count_documents({"shop_id": shop_id, "status": "cancelled"})
        },
        "amc": {
            "total": await db.amc_plans.count_documents({"shop_id": shop_id}),
            "active": await db.amc_plans.count_documents({"shop_id": shop_id, "status": "active"}),
            "completed": await db.amc_plans.count_documents({"shop_id": shop_id, "status": "completed"})
        },
        "products": {
            "total": await db.products.count_documents({"shop_id": shop_id}),
            "active": await db.products.count_documents({"shop_id": shop_id, "is_active": True})
        },
        "services": {
            "total": await db.services.count_documents({"shop_id": shop_id}),
            "active": await db.services.count_documents({"shop_id": shop_id, "is_active": True})
        },
        "work_items": {
            "total": await db.work_items.count_documents({"shop_id": shop_id}),
            "pending": await db.work_items.count_documents({"shop_id": shop_id, "status": "pending"}),
            "in_progress": await db.work_items.count_documents({"shop_id": shop_id, "status": "in_progress"}),
            "completed": await db.work_items.count_documents({"shop_id": shop_id, "status": "completed"})
        },
        "reviews": {
            "total": await db.reviews.count_documents({"shop_id": shop_id}),
            "approved": await db.reviews.count_documents({"shop_id": shop_id, "status": "approved"}),
            "pending": await db.reviews.count_documents({"shop_id": shop_id, "status": "pending"})
        },
        "gallery": {
            "total": await db.gallery.count_documents({"shop_id": shop_id})
        },
        "shop_id": shop_id,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }
    
    return stats


@router.get("/admin/stats/revenue")
async def get_revenue_stats(
    request: Request,
    days: int = Query(default=30, le=365),
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get revenue statistics for admin's shop - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    
    # Shop-scoped revenue calculations
    completed_bookings = await db.bookings.find(
        {
            "shop_id": shop_id,
            "status": "completed",
            "final_price": {"$exists": True, "$ne": None},
            "created_at": {"$gte": cutoff_date}
        },
        {"_id": 0, "final_price": 1}
    ).to_list(1000)
    
    booking_revenue = sum(b.get("final_price", 0) for b in completed_bookings if b.get("final_price"))
    
    delivered_orders = await db.product_orders.find(
        {
            "shop_id": shop_id,
            "status": "delivered",
            "created_at": {"$gte": cutoff_date}
        },
        {"_id": 0, "total": 1}
    ).to_list(1000)
    
    order_revenue = sum(o.get("total", 0) for o in delivered_orders if o.get("total"))
    
    return {
        "period_days": days,
        "booking_revenue": booking_revenue,
        "order_revenue": order_revenue,
        "total_revenue": booking_revenue + order_revenue,
        "booking_count": len(completed_bookings),
        "order_count": len(delivered_orders),
        "shop_id": shop_id,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/admin/export/bookings")
async def export_bookings(
    request: Request,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    status: Optional[str] = None,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Export bookings for admin's shop - TENANT ISOLATED.
    
    Returns only the authorized shop's bookings.
    """
    shop_id = shop_context["shop_id"]
    
    query = {"shop_id": shop_id}  # TENANT FILTER - mandatory
    
    if date_from:
        query["date"] = {"$gte": date_from}
    if date_to:
        if "date" in query:
            query["date"]["$lte"] = date_to
        else:
            query["date"] = {"$lte": date_to}
    if status:
        query["status"] = status
    
    bookings = await db.bookings.find(
        query,
        {"_id": 0}
    ).sort("created_at", -1).to_list(5000)
    
    return {
        "export_type": "bookings",
        "shop_id": shop_id,
        "filters": {
            "date_from": date_from,
            "date_to": date_to,
            "status": status
        },
        "count": len(bookings),
        "data": bookings,
        "exported_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/admin/export/orders")
async def export_orders(
    request: Request,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    status: Optional[str] = None,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Export orders for admin's shop - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    query = {"shop_id": shop_id}  # TENANT FILTER
    
    if date_from:
        query["created_at"] = {"$gte": date_from}
    if date_to:
        if "created_at" in query:
            query["created_at"]["$lte"] = date_to
        else:
            query["created_at"] = {"$lte": date_to}
    if status:
        query["status"] = status
    
    orders = await db.product_orders.find(
        query,
        {"_id": 0}
    ).sort("created_at", -1).to_list(5000)
    
    return {
        "export_type": "orders",
        "shop_id": shop_id,
        "filters": {
            "date_from": date_from,
            "date_to": date_to,
            "status": status
        },
        "count": len(orders),
        "data": orders,
        "exported_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/admin/customer-activity")
async def get_customer_activity(
    request: Request,
    limit: int = Query(default=100, le=500),
    shop_context: dict = Depends(get_admin_shop_context)
):
    """
    Get customer activity for admin's shop - TENANT ISOLATED.
    
    Returns only customers who have transactions with this shop.
    """
    shop_id = shop_context["shop_id"]
    
    # Get unique customer IDs from this shop's bookings
    pipeline = [
        {"$match": {"shop_id": shop_id}},  # TENANT FILTER
        {"$group": {
            "_id": "$user_id",
            "booking_count": {"$sum": 1},
            "last_booking": {"$max": "$created_at"},
            "first_booking": {"$min": "$created_at"}
        }},
        {"$sort": {"booking_count": -1}},
        {"$limit": limit}
    ]
    
    activity = await db.bookings.aggregate(pipeline).to_list(limit)
    
    # Enrich with user details
    result = []
    for item in activity:
        user_id = item["_id"]
        if not user_id:
            continue
            
        user = await db.users.find_one(
            {"id": user_id},
            {"_id": 0, "name": 1, "phone": 1}
        )
        
        # Get order count for this shop
        order_count = await db.product_orders.count_documents({
            "user_id": user_id,
            "shop_id": shop_id
        })
        
        result.append({
            "user_id": user_id,
            "user_name": user.get("name") if user else "Unknown",
            "user_phone": user.get("phone") if user else None,
            "booking_count": item["booking_count"],
            "order_count": order_count,
            "first_activity": item["first_booking"],
            "last_activity": item["last_booking"]
        })
    
    return {
        "shop_id": shop_id,
        "customer_count": len(result),
        "customers": result,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }


# ============== SUPER ADMIN ONLY - Platform Stats ==============

@router.get("/super-admin/platform-stats")
async def get_platform_stats(
    request: Request,
    current_user: dict = Depends(get_admin_user)
):
    """
    Get platform-wide statistics - SUPER ADMIN ONLY.
    
    This endpoint aggregates across all shops and is only
    accessible to super administrators.
    """
    # Verify super admin role
    if ROLE_SUPER_ADMIN not in current_user.get("roles", []):
        raise HTTPException(status_code=403, detail="Super admin access required")
    
    stats = {
        "shops": {
            "total": await db.shops.count_documents({}),
            "active": await db.shops.count_documents({"status": "active"}),
            "system": await db.shops.count_documents({"is_system": True})
        },
        "users": {
            "total": await db.users.count_documents({})
        },
        "bookings": {
            "total": await db.bookings.count_documents({}),
            "legacy": await db.bookings.count_documents({"shop_id": LEGACY_SHOP_ID})
        },
        "orders": {
            "total": await db.product_orders.count_documents({}),
            "legacy": await db.product_orders.count_documents({"shop_id": LEGACY_SHOP_ID})
        },
        "is_platform_view": True,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }
    
    return stats
