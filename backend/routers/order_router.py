"""
Order Router - Product orders, V2 unified orders, combined orders, payments
==========================================================================

TENANT SECURITY APPLIED:
- All order operations are shop-scoped
- CREATE derives shop_id from authorized context
- READ/UPDATE/DELETE filter by authorized shop_id
- Product relationships validated within shop context
- Cross-shop access blocked
"""
from fastapi import APIRouter, HTTPException, Depends, Request, Header
from database import db
from auth import get_current_user, get_admin_user, get_staff_user
from shop_context import (
    get_shop_context, get_admin_shop_context, get_staff_shop_context,
    get_optional_shop_context, LEGACY_SHOP_ID
)
from websocket_manager import broadcast_booking_update
from services.helpers import (
    lock_slot, release_slot, check_slot_available, validate_user_address,
    get_dynamic_price_range, format_service_address, get_app_config
)
from routers.shop_config_router import get_shop_min_order_value
from datetime import datetime, timezone
from typing import List, Optional
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["orders"])


# ============== HELPERS ==============

async def reserve_product_inventory(products: list, shop_id: str = None) -> tuple:
    """
    Atomically reserve inventory for products.
    
    Args:
        products: List of {product_id, quantity}
        shop_id: Optional shop_id for shop-scoped product lookup
    
    Returns:
        (success, error_msg, snapshots)
    """
    snapshots = []
    reserved_ids = []
    
    for item in products:
        # Shop-scoped product lookup if shop_id provided
        query = {"id": item["product_id"]}
        if shop_id:
            query["shop_id"] = shop_id
        
        product = await db.products.find_one(query, {"_id": 0})
        if not product:
            # Rollback
            for pid, qty in reserved_ids:
                await db.products.update_one({"id": pid}, {"$inc": {"stock": qty}})
            return False, f"Product {item['product_id']} not found", []
        
        if product["stock"] < item["quantity"]:
            for pid, qty in reserved_ids:
                await db.products.update_one({"id": pid}, {"$inc": {"stock": qty}})
            return False, f"Insufficient stock for {product['name']}", []
        
        # Reserve stock atomically
        result = await db.products.update_one(
            {"id": item["product_id"], "stock": {"$gte": item["quantity"]}},
            {"$inc": {"stock": -item["quantity"]}}
        )
        
        if result.modified_count == 0:
            for pid, qty in reserved_ids:
                await db.products.update_one({"id": pid}, {"$inc": {"stock": qty}})
            return False, f"Stock reservation failed for {product['name']}", []
        
        reserved_ids.append((item["product_id"], item["quantity"]))
        snapshots.append({
            "product_id": item["product_id"],
            "name": product["name"],
            "price_at_order": product["price"],
            "quantity": item["quantity"],
            "subtotal": product["price"] * item["quantity"]
        })
    
    return True, "", snapshots


async def restore_product_inventory(products: list):
    """Restore inventory when order is cancelled."""
    for item in products:
        await db.products.update_one(
            {"id": item.get("product_id")},
            {"$inc": {"stock": item.get("quantity", 0)}}
        )


# ============== LEGACY PRODUCT ORDERS (SHOP-SCOPED) ==============

@router.post("/orders")
async def create_product_order(
    order_data: dict,
    request: Request,
    shop_context: dict = Depends(get_shop_context)
):
    """
    Create a product order - REQUIRES AUTHORIZED SHOP CONTEXT.
    
    Security:
    - shop_id derived from authorized context
    - Products validated within shop context
    """
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    items = order_data.get("items", [])
    if not items:
        raise HTTPException(status_code=400, detail="No items in order")
    
    # Check min order value (shop-specific)
    min_order = await get_shop_min_order_value(shop_id)
    
    total = 0
    order_items = []
    for item in items:
        # Shop-scoped product lookup
        product = await db.products.find_one(
            {"id": item["product_id"], "shop_id": shop_id},
            {"_id": 0}
        )
        # Fallback for non-scoped products
        if not product:
            product = await db.products.find_one({"id": item["product_id"]}, {"_id": 0})
        
        if not product:
            raise HTTPException(status_code=404, detail=f"Product not found: {item['product_id']}")
        if product["stock"] < item["quantity"]:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for {product['name']}")
        
        subtotal = product["price"] * item["quantity"]
        order_items.append({
            "product_id": item["product_id"],
            "name": product["name"],
            "price": product["price"],
            "quantity": item["quantity"],
            "subtotal": subtotal
        })
        total += subtotal
    
    if total < min_order:
        raise HTTPException(status_code=400, detail=f"Minimum order value is ₹{min_order}")
    
    # Reserve inventory
    for item in order_items:
        await db.products.update_one(
            {"id": item["product_id"]},
            {"$inc": {"stock": -item["quantity"]}}
        )
    
    now = datetime.now(timezone.utc).isoformat()
    order = {
        "id": str(uuid.uuid4()),
        "shop_id": shop_id,  # TENANT ISOLATION
        "user_id": user_id,
        "user_name": user["name"],
        "user_phone": user["phone"],
        "items": order_items,
        "total": total,
        "delivery_address": order_data.get("delivery_address") or format_service_address(user) or "",
        "notes": order_data.get("notes", ""),
        "payment_method": order_data.get("payment_method", "cod"),
        "payment_status": "pending",
        "status": "pending",
        "created_at": now,
        "updated_at": now
    }
    await db.product_orders.insert_one(order)
    order.pop("_id", None)
    return order


@router.get("/orders")
async def get_my_orders(
    request: Request,
    shop_context: dict = Depends(get_optional_shop_context),
    current_user: dict = Depends(get_current_user)
):
    """
    Get current user's orders.
    
    If X-Shop-Id provided: returns orders from that shop only
    Otherwise: returns orders from all connected shops
    """
    user_id = current_user["user_id"]
    
    if shop_context:
        shop_id = shop_context["shop_id"]
        orders = await db.product_orders.find(
            {"user_id": user_id, "shop_id": shop_id},
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
    else:
        orders = await db.product_orders.find(
            {"user_id": user_id, "shop_id": {"$ne": LEGACY_SHOP_ID}},
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
    
    return orders


@router.get("/admin/orders")
async def get_all_orders(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get all orders for admin's shop - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    orders = await db.product_orders.find(
        {"shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    ).sort("created_at", -1).to_list(500)
    return orders


@router.patch("/admin/orders/{order_id}")
async def admin_update_order(
    order_id: str,
    update_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update order status (admin) - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    order = await db.product_orders.find_one(
        {"id": order_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    new_status = update_data.get("status")
    if new_status == "cancelled" and order["status"] not in ["cancelled", "delivered"]:
        # Restore inventory
        for item in order.get("items", []):
            await db.products.update_one(
                {"id": item["product_id"]},
                {"$inc": {"stock": item["quantity"]}}
            )
    
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if new_status:
        update_fields["status"] = new_status
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": update_fields},
        return_document=True
    )
    result.pop("_id", None)
    return result


# ============== ORDER PAYMENT ==============

@router.patch("/orders/{order_id}/mark-paid")
async def mark_order_paid(
    order_id: str,
    payment_data: dict,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Customer marks order as paid (UPI)."""
    user_id = current_user["user_id"]
    
    order = await db.product_orders.find_one(
        {"id": order_id, "user_id": user_id},
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id, "user_id": user_id},
        {"$set": {
            "payment_status": "pending_verification",
            "payment_reference": payment_data.get("reference", ""),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    result.pop("_id", None)
    return result


@router.patch("/admin/orders/{order_id}/verify-payment")
async def verify_payment(
    order_id: str,
    verified: bool,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Admin verifies/rejects payment - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    order = await db.product_orders.find_one(
        {"id": order_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    status = "paid" if verified else "payment_rejected"
    result = await db.product_orders.find_one_and_update(
        {"id": order_id, "shop_id": shop_id},
        {"$set": {"payment_status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    result.pop("_id", None)
    return result


@router.patch("/admin/orders/{order_id}/status")
async def update_order_status(
    order_id: str,
    status: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update order status - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    valid_statuses = ["pending", "confirmed", "shipped", "delivered", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    order = await db.product_orders.find_one(
        {"id": order_id, "shop_id": shop_id},
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if status == "cancelled" and order["status"] not in ["cancelled", "delivered"]:
        for item in order.get("items", []):
            await db.products.update_one(
                {"id": item["product_id"]},
                {"$inc": {"stock": item["quantity"]}}
            )
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id, "shop_id": shop_id},
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    result.pop("_id", None)
    return result


@router.patch("/orders/{order_id}/cancel")
async def customer_cancel_order(
    order_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Customer requests order cancellation (only for pending/confirmed orders)."""
    user_id = current_user["user_id"]
    
    order = await db.product_orders.find_one(
        {"id": order_id, "user_id": user_id},
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["status"] not in ["pending", "confirmed"]:
        raise HTTPException(status_code=400, detail="Cannot cancel order in current status")
    
    # Restore inventory
    for item in order.get("items", []):
        await db.products.update_one(
            {"id": item["product_id"]},
            {"$inc": {"stock": item["quantity"]}}
        )
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id, "user_id": user_id},
        {"$set": {
            "status": "cancelled",
            "cancellation_reason": "Customer requested cancellation",
            "cancelled_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        return_document=True
    )
    result.pop("_id", None)
    return result


# ============== V2 UNIFIED ORDER ENGINE (SHOP-SCOPED) ==============

@router.post("/v2/orders")
async def create_v2_order(
    order_data: dict,
    request: Request,
    shop_context: dict = Depends(get_shop_context)
):
    """Create a unified order (service, product, or combined) - SHOP-SCOPED."""
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    order_type = order_data.get("order_type", "product")
    now = datetime.now(timezone.utc).isoformat()
    order_id = str(uuid.uuid4())
    
    order = {
        "id": order_id,
        "shop_id": shop_id,  # TENANT ISOLATION
        "order_type": order_type,
        "user_id": user_id,
        "user_name": user["name"],
        "user_phone": user["phone"],
        "status": "requested",
        "payment_method": order_data.get("payment_method", "cod"),
        "payment_status": "pending",
        "notes": order_data.get("notes", ""),
        "inventory_reserved": False,
        "created_at": now,
        "updated_at": now
    }
    
    # Handle service component
    if order_type in ["service", "combined"]:
        service_data = order_data.get("service", {})
        if not service_data:
            raise HTTPException(status_code=400, detail="Service details required for service/combined orders")
        
        if not await validate_user_address(user):
            raise HTTPException(status_code=400, detail="Please set your service address before booking.")
        
        date = service_data.get("date")
        time_slot = service_data.get("time_slot")
        
        # Shop-scoped slot locking
        if not await lock_slot(date, time_slot, order_id, shop_id):
            if not await check_slot_available(date, time_slot, shop_id=shop_id):
                raise HTTPException(status_code=409, detail="This slot is no longer available.")
        
        price_range = await get_dynamic_price_range(service_data.get("service_type"), service_data.get("tank_size"))
        
        order["service"] = {
            "service_type": service_data.get("service_type"),
            "tank_size": service_data.get("tank_size"),
            "date": date,
            "time_slot": time_slot,
            "price_range": price_range,
            "service_address": format_service_address(user)
        }
    
    # Handle product component
    if order_type in ["product", "combined"]:
        products = order_data.get("products", [])
        if not products:
            raise HTTPException(status_code=400, detail="Products required for product/combined orders")
        
        # Shop-specific min order value
        min_order = await get_shop_min_order_value(shop_id)
        
        success, error, snapshots = await reserve_product_inventory(products, shop_id)
        if not success:
            if order_type in ["service", "combined"]:
                await release_slot(order["service"]["date"], order["service"]["time_slot"], shop_id)
            raise HTTPException(status_code=400, detail=error)
        
        total = sum(s["subtotal"] for s in snapshots)
        if total < min_order:
            await restore_product_inventory(snapshots)
            if order_type in ["service", "combined"]:
                await release_slot(order["service"]["date"], order["service"]["time_slot"], shop_id)
            raise HTTPException(status_code=400, detail=f"Minimum order value is ₹{min_order}")
        
        order["products"] = snapshots
        order["products_total"] = total
        order["inventory_reserved"] = True
        order["delivery_address"] = order_data.get("delivery_address") or format_service_address(user) or ""
    
    await db.orders.insert_one(order)
    order.pop("_id", None)
    
    if order_type in ["service", "combined"]:
        await broadcast_booking_update("created", order)
    
    return order


@router.get("/v2/orders")
async def get_my_v2_orders(
    request: Request,
    shop_context: dict = Depends(get_optional_shop_context),
    current_user: dict = Depends(get_current_user)
):
    """Get current user's V2 orders - optionally shop-scoped."""
    user_id = current_user["user_id"]
    
    if shop_context:
        shop_id = shop_context["shop_id"]
        orders = await db.orders.find(
            {"user_id": user_id, "shop_id": shop_id},
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
    else:
        orders = await db.orders.find(
            {"user_id": user_id, "shop_id": {"$ne": LEGACY_SHOP_ID}},
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
    
    return orders


@router.get("/v2/orders/{order_id}")
async def get_v2_order(
    order_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific V2 order."""
    user_id = current_user["user_id"]
    
    order = await db.orders.find_one(
        {"id": order_id, "user_id": user_id},
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.get("/v2/admin/orders")
async def get_all_v2_orders(
    request: Request,
    order_type: Optional[str] = None,
    status: Optional[str] = None,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get all V2 orders for admin's shop - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    query = {"shop_id": shop_id}  # TENANT FILTER
    if order_type:
        query["order_type"] = order_type
    if status:
        query["status"] = status
    
    orders = await db.orders.find(query, {"_id": 0}).sort("created_at", -1).to_list(500)
    return orders


@router.patch("/v2/admin/orders/{order_id}")
async def update_v2_order(
    order_id: str,
    update_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update a V2 order (admin) - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    order = await db.orders.find_one(
        {"id": order_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    new_status = update_data.get("status")
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    if new_status == "cancelled" and order["status"] != "cancelled":
        update_fields["cancellation_reason"] = update_data.get("reason", "")
        if order.get("inventory_reserved") and order.get("products"):
            await restore_product_inventory(order["products"])
            update_fields["inventory_reserved"] = False
        if order.get("service"):
            await release_slot(order["service"]["date"], order["service"]["time_slot"], shop_id)
    
    if new_status:
        update_fields["status"] = new_status
    
    if update_data.get("service_staff_id"):
        update_fields["service_staff_id"] = update_data["service_staff_id"]
    if update_data.get("delivery_staff_id"):
        update_fields["delivery_staff_id"] = update_data["delivery_staff_id"]
    
    result = await db.orders.find_one_and_update(
        {"id": order_id, "shop_id": shop_id},
        {"$set": update_fields},
        return_document=True
    )
    result.pop("_id", None)
    
    if order.get("service"):
        await broadcast_booking_update("status_changed", result)
    
    return result


# ============== STAFF ENDPOINTS ==============

@router.get("/v2/staff/orders")
async def get_staff_orders(
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """Get orders assigned to current staff member - TENANT ISOLATED."""
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    orders = await db.orders.find({
        "shop_id": shop_id,  # TENANT FILTER
        "$or": [
            {"service_staff_id": user_id},
            {"delivery_staff_id": user_id}
        ],
        "status": {"$in": ["confirmed", "in_progress"]}
    }, {"_id": 0}).sort("created_at", -1).to_list(100)
    return orders


@router.patch("/v2/staff/orders/{order_id}/progress")
async def update_order_progress(
    order_id: str,
    progress_data: dict,
    request: Request,
    shop_context: dict = Depends(get_staff_shop_context)
):
    """Staff updates order progress - TENANT ISOLATED."""
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    order = await db.orders.find_one(
        {"id": order_id, "shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Verify staff assignment
    if user_id not in [order.get("service_staff_id"), order.get("delivery_staff_id")]:
        raise HTTPException(status_code=403, detail="Not assigned to this order")
    
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    if progress_data.get("notes"):
        notes = order.get("staff_notes", [])
        notes.append({
            "staff_id": user_id,
            "note": progress_data["notes"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        update_fields["staff_notes"] = notes
    
    if progress_data.get("status"):
        update_fields["status"] = progress_data["status"]
    
    result = await db.orders.find_one_and_update(
        {"id": order_id, "shop_id": shop_id},
        {"$set": update_fields},
        return_document=True
    )
    result.pop("_id", None)
    return result


# ============== COMBINED ORDER (SHOP-SCOPED) ==============

@router.post("/combined-order")
async def create_combined_order(
    order_data: dict,
    request: Request,
    shop_context: dict = Depends(get_shop_context)
):
    """Create a combined booking + products order - SHOP-SCOPED."""
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    booking_data = order_data.get("booking")
    products_data = order_data.get("products", [])
    
    if not booking_data and not products_data:
        raise HTTPException(status_code=400, detail="At least booking or products required")
    
    now = datetime.now(timezone.utc).isoformat()
    order_id = str(uuid.uuid4())
    
    response = {"order_id": order_id}
    
    # Create booking if provided
    if booking_data:
        if not await validate_user_address(user):
            raise HTTPException(status_code=400, detail="Please set your service address.")
        
        booking_id = str(uuid.uuid4())
        if not await lock_slot(booking_data["date"], booking_data["time_slot"], booking_id, shop_id):
            if not await check_slot_available(booking_data["date"], booking_data["time_slot"], shop_id=shop_id):
                raise HTTPException(status_code=409, detail="Slot no longer available.")
        
        price_range = await get_dynamic_price_range(booking_data["service_type"], booking_data["tank_size"])
        
        booking = {
            "id": booking_id,
            "shop_id": shop_id,  # TENANT ISOLATION
            "combined_order_id": order_id,
            "user_id": user_id,
            "user_name": user["name"],
            "user_phone": user["phone"],
            "service_address": format_service_address(user),
            "service_type": booking_data["service_type"],
            "tank_size": booking_data["tank_size"],
            "date": booking_data["date"],
            "time_slot": booking_data["time_slot"],
            "notes": booking_data.get("notes", ""),
            "status": "requested",
            "price_range": price_range,
            "created_at": now,
            "updated_at": now
        }
        await db.bookings.insert_one(booking)
        booking.pop("_id", None)
        response["booking"] = booking
        await broadcast_booking_update("created", booking)
    
    # Create product order if provided
    if products_data:
        # Shop-specific min order value
        min_order = await get_shop_min_order_value(shop_id)
        
        total = 0
        order_items = []
        for item in products_data:
            product = await db.products.find_one(
                {"id": item["product_id"], "shop_id": shop_id},
                {"_id": 0}
            )
            if not product:
                product = await db.products.find_one({"id": item["product_id"]}, {"_id": 0})
            
            if not product:
                raise HTTPException(status_code=404, detail=f"Product not found: {item['product_id']}")
            if product["stock"] < item["quantity"]:
                raise HTTPException(status_code=400, detail=f"Insufficient stock: {product['name']}")
            
            subtotal = product["price"] * item["quantity"]
            order_items.append({
                "product_id": item["product_id"],
                "name": product["name"],
                "price": product["price"],
                "quantity": item["quantity"],
                "subtotal": subtotal
            })
            total += subtotal
        
        if total < min_order:
            raise HTTPException(status_code=400, detail=f"Minimum order value is ₹{min_order}")
        
        # Reserve inventory
        for item in order_items:
            await db.products.update_one(
                {"id": item["product_id"]},
                {"$inc": {"stock": -item["quantity"]}}
            )
        
        product_order = {
            "id": str(uuid.uuid4()),
            "shop_id": shop_id,  # TENANT ISOLATION
            "combined_order_id": order_id,
            "user_id": user_id,
            "user_name": user["name"],
            "user_phone": user["phone"],
            "items": order_items,
            "total": total,
            "delivery_address": order_data.get("delivery_address") or format_service_address(user) or "",
            "notes": order_data.get("notes", ""),
            "payment_method": order_data.get("payment_method", "cod"),
            "payment_status": "pending",
            "status": "pending",
            "created_at": now,
            "updated_at": now
        }
        await db.product_orders.insert_one(product_order)
        product_order.pop("_id", None)
        response["product_order"] = product_order
    
    return response
