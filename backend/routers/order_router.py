"""Order router - Product orders, V2 unified orders, combined orders, payments."""
from fastapi import APIRouter, HTTPException, Depends
from database import db
from auth import get_current_user, get_admin_user, get_staff_user
from websocket_manager import broadcast_booking_update
from services.helpers import (
    lock_slot, release_slot, check_slot_available, validate_user_address,
    get_dynamic_price_range, format_service_address, get_app_config
)
from datetime import datetime, timezone
from typing import List, Optional
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["orders"])


# ============== HELPERS ==============
async def reserve_product_inventory(products: list) -> tuple:
    """Atomically reserve inventory for products. Returns (success, error_msg, snapshots)."""
    snapshots = []
    reserved_ids = []
    
    for item in products:
        product = await db.products.find_one({"id": item["product_id"]}, {"_id": 0})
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


# ============== LEGACY PRODUCT ORDERS ==============
@router.post("/orders")
async def create_product_order(order_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a product order (legacy endpoint)."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    items = order_data.get("items", [])
    if not items:
        raise HTTPException(status_code=400, detail="No items in order")
    
    # Check min order value
    config = await get_app_config()
    min_order = config.get("min_product_order_value", 500)
    
    total = 0
    order_items = []
    for item in items:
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
        "user_id": current_user["user_id"],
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
async def get_my_orders(current_user: dict = Depends(get_current_user)):
    """Get current user's orders."""
    orders = await db.product_orders.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return orders


@router.get("/admin/orders")
async def get_all_orders(current_user: dict = Depends(get_admin_user)):
    """Get all orders (admin)."""
    orders = await db.product_orders.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return orders


@router.patch("/admin/orders/{order_id}")
async def admin_update_order(order_id: str, update_data: dict, current_user: dict = Depends(get_admin_user)):
    """Update order status (admin)."""
    order = await db.product_orders.find_one({"id": order_id}, {"_id": 0})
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
        {"id": order_id},
        {"$set": update_fields},
        return_document=True
    )
    result.pop("_id", None)
    return result


# ============== ORDER PAYMENT ==============
@router.patch("/orders/{order_id}/mark-paid")
async def mark_order_paid(order_id: str, payment_data: dict, current_user: dict = Depends(get_current_user)):
    """Customer marks order as paid (UPI)."""
    order = await db.product_orders.find_one({"id": order_id, "user_id": current_user["user_id"]})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id},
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
async def verify_payment(order_id: str, verified: bool, current_user: dict = Depends(get_admin_user)):
    """Admin verifies/rejects payment."""
    order = await db.product_orders.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    status = "paid" if verified else "payment_rejected"
    result = await db.product_orders.find_one_and_update(
        {"id": order_id},
        {"$set": {"payment_status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    result.pop("_id", None)
    return result


@router.patch("/admin/orders/{order_id}/status")
async def update_order_status(order_id: str, status: str, current_user: dict = Depends(get_admin_user)):
    """Update order status."""
    valid_statuses = ["pending", "confirmed", "shipped", "delivered", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    order = await db.product_orders.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if status == "cancelled" and order["status"] not in ["cancelled", "delivered"]:
        for item in order.get("items", []):
            await db.products.update_one(
                {"id": item["product_id"]},
                {"$inc": {"stock": item["quantity"]}}
            )
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id},
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    result.pop("_id", None)
    return result


@router.patch("/orders/{order_id}/cancel")
async def customer_cancel_order(order_id: str, current_user: dict = Depends(get_current_user)):
    """Customer requests order cancellation (only for pending/confirmed orders)."""
    order = await db.product_orders.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Verify the order belongs to this user
    if order.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized to cancel this order")
    
    # Only allow cancellation for pending/confirmed orders
    if order["status"] not in ["pending", "confirmed"]:
        raise HTTPException(status_code=400, detail="Cannot cancel order in current status")
    
    # Restore inventory
    for item in order.get("items", []):
        await db.products.update_one(
            {"id": item["product_id"]},
            {"$inc": {"stock": item["quantity"]}}
        )
    
    result = await db.product_orders.find_one_and_update(
        {"id": order_id},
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



# ============== V2 UNIFIED ORDER ENGINE ==============
@router.post("/v2/orders")
async def create_v2_order(order_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a unified order (service, product, or combined)."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    order_type = order_data.get("order_type", "product")
    now = datetime.now(timezone.utc).isoformat()
    order_id = str(uuid.uuid4())
    
    order = {
        "id": order_id,
        "order_type": order_type,
        "user_id": current_user["user_id"],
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
        
        # Check slot availability
        date = service_data.get("date")
        time_slot = service_data.get("time_slot")
        
        if not await lock_slot(date, time_slot, order_id):
            if not await check_slot_available(date, time_slot):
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
        
        config = await get_app_config()
        min_order = config.get("min_product_order_value", 500)
        
        success, error, snapshots = await reserve_product_inventory(products)
        if not success:
            # Release slot if it was locked
            if order_type in ["service", "combined"]:
                await release_slot(order["service"]["date"], order["service"]["time_slot"])
            raise HTTPException(status_code=400, detail=error)
        
        total = sum(s["subtotal"] for s in snapshots)
        if total < min_order:
            # Restore inventory and release slot
            await restore_product_inventory(snapshots)
            if order_type in ["service", "combined"]:
                await release_slot(order["service"]["date"], order["service"]["time_slot"])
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
async def get_my_v2_orders(current_user: dict = Depends(get_current_user)):
    """Get current user's V2 orders."""
    orders = await db.orders.find(
        {"user_id": current_user["user_id"]}, {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return orders


@router.get("/v2/orders/{order_id}")
async def get_v2_order(order_id: str, current_user: dict = Depends(get_current_user)):
    """Get a specific V2 order."""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    return order


@router.get("/v2/admin/orders")
async def get_all_v2_orders(
    order_type: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(get_admin_user)
):
    """Get all V2 orders with optional filters (admin)."""
    query = {}
    if order_type:
        query["order_type"] = order_type
    if status:
        query["status"] = status
    
    orders = await db.orders.find(query, {"_id": 0}).sort("created_at", -1).to_list(500)
    return orders


@router.patch("/v2/admin/orders/{order_id}")
async def update_v2_order(order_id: str, update_data: dict, current_user: dict = Depends(get_admin_user)):
    """Update a V2 order (admin)."""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    new_status = update_data.get("status")
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    # Handle cancellation
    if new_status == "cancelled" and order["status"] != "cancelled":
        update_fields["cancellation_reason"] = update_data.get("reason", "")
        # Restore inventory
        if order.get("inventory_reserved") and order.get("products"):
            await restore_product_inventory(order["products"])
            update_fields["inventory_reserved"] = False
        # Release slot
        if order.get("service"):
            await release_slot(order["service"]["date"], order["service"]["time_slot"])
    
    if new_status:
        update_fields["status"] = new_status
    
    # Staff assignment
    if update_data.get("service_staff_id"):
        update_fields["service_staff_id"] = update_data["service_staff_id"]
    if update_data.get("delivery_staff_id"):
        update_fields["delivery_staff_id"] = update_data["delivery_staff_id"]
    
    result = await db.orders.find_one_and_update(
        {"id": order_id},
        {"$set": update_fields},
        return_document=True
    )
    result.pop("_id", None)
    
    if order.get("service"):
        await broadcast_booking_update("status_changed", result)
    
    return result


# ============== STAFF ENDPOINTS ==============
@router.get("/v2/staff/orders")
async def get_staff_orders(current_user: dict = Depends(get_staff_user)):
    """Get orders assigned to current staff member."""
    orders = await db.orders.find({
        "$or": [
            {"service_staff_id": current_user["user_id"]},
            {"delivery_staff_id": current_user["user_id"]}
        ],
        "status": {"$in": ["confirmed", "in_progress"]}
    }, {"_id": 0}).sort("created_at", -1).to_list(100)
    return orders


@router.patch("/v2/staff/orders/{order_id}/progress")
async def update_order_progress(order_id: str, progress_data: dict, current_user: dict = Depends(get_staff_user)):
    """Staff updates order progress."""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Verify staff assignment
    if current_user["user_id"] not in [order.get("service_staff_id"), order.get("delivery_staff_id")]:
        raise HTTPException(status_code=403, detail="Not assigned to this order")
    
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    if progress_data.get("notes"):
        notes = order.get("staff_notes", [])
        notes.append({
            "staff_id": current_user["user_id"],
            "note": progress_data["notes"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        update_fields["staff_notes"] = notes
    
    if progress_data.get("status"):
        update_fields["status"] = progress_data["status"]
    
    result = await db.orders.find_one_and_update(
        {"id": order_id},
        {"$set": update_fields},
        return_document=True
    )
    result.pop("_id", None)
    return result


# ============== COMBINED ORDER ==============
@router.post("/combined-order")
async def create_combined_order(order_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a combined booking + products order."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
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
        if not await lock_slot(booking_data["date"], booking_data["time_slot"], booking_id):
            if not await check_slot_available(booking_data["date"], booking_data["time_slot"]):
                raise HTTPException(status_code=409, detail="Slot no longer available.")
        
        price_range = await get_dynamic_price_range(booking_data["service_type"], booking_data["tank_size"])
        
        booking = {
            "id": booking_id,
            "combined_order_id": order_id,
            "user_id": current_user["user_id"],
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
        config = await get_app_config()
        min_order = config.get("min_product_order_value", 500)
        
        total = 0
        order_items = []
        for item in products_data:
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
            "combined_order_id": order_id,
            "user_id": current_user["user_id"],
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
