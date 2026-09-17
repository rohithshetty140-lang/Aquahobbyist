from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
import uuid
from fastapi import HTTPException
from database import db
from services.payment_settings import get_payment_settings, gateway_bound
from services.helpers import format_service_address, validate_user_address
from services.commerce_lock import commerce_lock

def paise(amount):
    return int((Decimal(str(amount)) * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

async def release_inventory(order):
    for item in order.get('items', []):
        key = f"order_reservations.{order['id']}"
        await db.products.update_one({"id": item['product_id'], "shop_id": order['shop_id'], key: item['quantity']}, {"$inc": {"stock": item['quantity']}, "$unset": {key: ''}})

async def ensure_order_work(order):
    existing = await db.work_items.find_one({"shop_id": order['shop_id'], "order_ids": order['id']}, {"_id": 0, "id": 1})
    if existing:
        return existing['id']
    identifier = str(uuid.uuid5(uuid.NAMESPACE_URL, 'matsya:product-order:' + order['id']))
    shop = await db.shops.find_one({"id": order['shop_id']}, {"_id": 0, "timezone": 1})
    from zoneinfo import ZoneInfo
    now = datetime.now(timezone.utc)
    created = datetime.fromisoformat(order.get('created_at', now.isoformat()).replace('Z', '+00:00'))
    task = {"id": identifier, "work_item_number": 'ORDER-' + (order.get('order_number') or order['id'][:8]), "shop_id": order['shop_id'], "customer_id": order['user_id'], "customer_name": order.get('user_name', 'Customer'), "customer_phone": order.get('user_phone', ''), "customer_address": order.get('delivery_address', ''),
        "order_ids": [order['id']], "booking_ids": [], "amc_visit_ids": [], "notes": order.get('notes', ''), "schedule_date": created.astimezone(ZoneInfo(shop['timezone'])).date().isoformat(), "time_slot": '', "status": 'completed' if order.get('status') == 'delivered' else 'pending_assignment', "staff_assignments": [], "activity_log": [], "version": 1, "is_archived": False, "created_at": order.get('created_at', now.isoformat()), "updated_at": now.isoformat()}
    await db.work_items.update_one({"id": identifier}, {"$setOnInsert": task}, upsert=True)
    return identifier

async def checkout(data, context):
    sid, uid = context['shop_id'], context['user_id']
    async with commerce_lock(f"checkout:{sid}:{uid}:{data.checkout_key}"):
        existing = await db.product_orders.find_one({"shop_id": sid, "user_id": uid, "checkout_key": data.checkout_key}, {"_id": 0})
        if existing:
            if existing.get('status') == 'creating':
                await release_inventory(existing)
                await db.product_orders.update_one({"id": existing['id']}, {"$set": {"status": 'cancelled', "order_status": 'cancelled', "cancellation_reason": 'Interrupted checkout safely released'}})
                raise HTTPException(409, detail="Interrupted checkout was cancelled safely. Please start a new checkout.")
            if existing.get('status') == 'cancelled':
                raise HTTPException(409, detail="This checkout was cancelled. Start a new checkout.")
            await ensure_order_work(existing)
            return existing
        config = await get_payment_settings(sid)
        if not config.get({'cod': 'cod_enabled', 'upi': 'upi_enabled', 'razorpay': 'online_enabled'}[data.payment_method]):
            raise HTTPException(422, detail="This payment method is disabled by the shop")
        if data.payment_method == 'razorpay' and not gateway_bound(sid):
            raise HTTPException(422, detail="Online payment is not connected to this shop")
        user = await db.users.find_one({"id": uid}, {"_id": 0})
        if not await validate_user_address(user):
            raise HTTPException(422, detail="Add your delivery address before checkout")
        quantities = {}
        for line in data.items:
            quantities[line.product_id] = quantities.get(line.product_id, 0) + line.quantity
        items = []
        for pid, quantity in sorted(quantities.items()):
            if quantity > 100:
                raise HTTPException(422, detail="Maximum quantity is 100 per product")
            product = await db.products.find_one({"id": pid, "shop_id": sid, "is_active": True}, {"_id": 0})
            if not product or product.get('stock', 0) < quantity:
                raise HTTPException(409, detail="A product is unavailable or has insufficient stock. Review your cart.")
            if product.get('category_id') and not await db.categories.find_one({"id": product['category_id'], "shop_id": sid, "is_active": True}, {"_id": 0, "id": 1}):
                raise HTTPException(409, detail="A product category is no longer available")
            unit = paise(product['price'])
            items.append({"product_id": pid, "name": product['name'], "image_url": product.get('image_url'), "category": product.get('category'), "quantity": quantity, "price": unit / 100, "unit_price_paise": unit, "subtotal": unit * quantity / 100, "subtotal_paise": unit * quantity, "unit_cost_paise": paise(product['cost_price']) if product.get('cost_price') is not None else None})
        subtotal = sum(i['subtotal_paise'] for i in items); delivery = paise(config['delivery_charge']); total = subtotal + delivery
        if subtotal < paise(config['min_product_order_value']):
            raise HTTPException(422, detail=f"Minimum product order is ₹{config['min_product_order_value']}")
        if total != data.expected_total_paise:
            raise HTTPException(409, detail="Prices or charges changed. Review your refreshed cart before paying.")
        now = datetime.now(timezone.utc); oid = str(uuid.uuid4())
        sequence = await db.counters.find_one_and_update({"_id": f"shop_order:{sid}"}, {"$inc": {"value": 1}}, upsert=True, return_document=True)
        order = {"id": oid, "order_number": str(sequence['value']).zfill(4), "shop_id": sid, "user_id": uid, "user_name": user['name'], "user_phone": user['phone'], "checkout_key": data.checkout_key,
            "items": items, "subtotal_paise": subtotal, "delivery_charge_paise": delivery, "total_paise": total, "total": total / 100, "delivery_address": format_service_address(user), "notes": data.notes,
            "payment_method": data.payment_method, "payment_status": 'cod' if data.payment_method == 'cod' else 'pending', "status": 'creating', "order_status": 'creating', "inventory_state": 'reserving',
            "created_at": now.isoformat(), "updated_at": now.isoformat(), "expires_at": (now + timedelta(minutes=20)).isoformat() if data.payment_method == 'razorpay' else None}
        await db.product_orders.insert_one(order.copy())
        try:
            for item in items:
                key = f"order_reservations.{oid}"
                result = await db.products.update_one({"id": item['product_id'], "shop_id": sid, "is_active": True, "stock": {"$gte": item['quantity']}, key: {"$exists": False}, "price": item['price']}, {"$inc": {"stock": -item['quantity']}, "$set": {key: item['quantity']}})
                if not result.modified_count:
                    raise HTTPException(409, detail="Stock or price changed. Review your cart and retry.")
            await db.product_orders.update_one({"id": oid}, {"$set": {"status": 'pending', "order_status": 'pending', "inventory_state": 'reserved'}})
            order.update(status='pending', order_status='pending', inventory_state='reserved')
            await ensure_order_work(order)
            return order
        except Exception:
            await release_inventory(order)
            await db.product_orders.update_one({"id": oid}, {"$set": {"status": 'cancelled', "order_status": 'cancelled', "inventory_state": 'released'}})
            raise

async def change_order_status(order, status, actor):
    current = order.get('order_status', order.get('status'))
    if current == status:
        return order
    if current in ['cancelled', 'delivered']:
        raise HTTPException(409, detail="This order is already closed")
    if status == 'cancelled' and order.get('payment_method') == 'razorpay' and order.get('payment_status') == 'paid':
        raise HTTPException(409, detail="A paid online order requires a verified refund before cancellation")
    now = datetime.now(timezone.utc).isoformat()
    result = await db.product_orders.find_one_and_update({"id": order['id'], "shop_id": order['shop_id'], "status": order['status']}, {"$set": {"status": status, "order_status": status, "updated_at": now}, "$push": {"status_history": {"from": current, "to": status, "by": actor, "timestamp": now}}}, projection={"_id": 0}, return_document=True)
    if not result:
        raise HTTPException(409, detail="Order changed. Please reload.")
    if status == 'cancelled':
        await release_inventory(order)
        await db.product_orders.update_one({"id": order['id']}, {"$set": {"inventory_state": 'released'}})
    task_status = 'completed' if status == 'delivered' else 'cancelled' if status == 'cancelled' else 'in_progress' if status in ['packed', 'out_for_delivery'] else None
    if task_status:
        await db.work_items.update_many({"shop_id": order['shop_id'], "order_ids": order['id']}, {"$set": {"status": task_status, "updated_at": now}, "$push": {"activity_log": {"action": 'order_status_changed', "status": status, "timestamp": now, "user_id": actor}}, "$inc": {"version": 1}})
    return result