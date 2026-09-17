"""One active product checkout and payment lifecycle. Legacy V2 records remain readable."""
import os
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from database import db
from auth import get_current_user
from shop_context import get_shop_context, get_admin_shop_context, get_staff_shop_context, get_optional_shop_context, LEGACY_SHOP_ID
from models.commerce import CheckoutInput, OrderStatusInput, PaymentVerification, CollectionInput
from services.checkout_service import checkout, change_order_status
from services.commerce_lock import commerce_lock
from services.razorpay_gateway import client_for, create_gateway_order, verify_callback, reconcile_payment

router = APIRouter(tags=['orders'])

async def customer_order(order_id, user):
    order = await db.product_orders.find_one({"id": order_id, "user_id": user['user_id']}, {"_id": 0})
    if not order:
        raise HTTPException(404, detail="Order not found")
    return order

async def managed_order(order_id, context):
    order = await db.product_orders.find_one({"id": order_id, "shop_id": context['shop_id']}, {"_id": 0})
    if not order:
        raise HTTPException(404, detail="Order not found")
    if not (context.get('is_owner') or context.get('is_super_admin')):
        assigned = await db.work_items.find_one({"shop_id": context['shop_id'], "order_ids": order_id, "staff_assignments.staff_id": context['user_id'], "is_archived": {"$ne": True}}, {"_id": 0, "id": 1})
        if not assigned:
            raise HTTPException(403, detail="Only the owner or assigned staff can manage this order")
    return order

@router.post('/orders')
async def create_order(data: CheckoutInput, context: dict = Depends(get_shop_context)):
    return await checkout(data, context)

@router.get('/orders')
async def my_orders(context: dict = Depends(get_optional_shop_context), user: dict = Depends(get_current_user)):
    query = {"user_id": user['user_id'], "shop_id": context['shop_id'] if context else {"$ne": LEGACY_SHOP_ID}, "status": {"$ne": 'creating'}}
    return await db.product_orders.find(query, {"_id": 0}).sort('created_at', -1).to_list(200)

@router.get('/orders/{order_id}')
async def my_order(order_id: str, user: dict = Depends(get_current_user)):
    return await customer_order(order_id, user)

@router.get('/admin/orders')
async def shop_orders(context: dict = Depends(get_admin_shop_context)):
    return await db.product_orders.find({"shop_id": context['shop_id'], "status": {"$ne": 'creating'}}, {"_id": 0}).sort('created_at', -1).to_list(500)

@router.get('/admin/orders/{order_id}')
async def order_detail(order_id: str, context: dict = Depends(get_staff_shop_context)):
    return await managed_order(order_id, context)

@router.patch('/admin/orders/{order_id}')
async def order_status(order_id: str, data: OrderStatusInput, context: dict = Depends(get_staff_shop_context)):
    async with commerce_lock(f'order:{order_id}'):
        return await change_order_status(await managed_order(order_id, context), data.status, context['user_id'])

@router.patch('/admin/orders/{order_id}/status')
async def legacy_order_status(order_id: str, status: str, context: dict = Depends(get_staff_shop_context)):
    return await order_status(order_id, OrderStatusInput(status=status), context)

@router.patch('/orders/{order_id}/cancel')
async def cancel_order(order_id: str, user: dict = Depends(get_current_user)):
    async with commerce_lock(f'order:{order_id}'):
        order = await customer_order(order_id, user)
        if order.get('status') not in ['pending', 'confirmed', 'cancelled']:
            raise HTTPException(409, detail="This order can no longer be cancelled by the customer")
        return await change_order_status(order, 'cancelled', user['user_id'])

@router.post('/orders/{order_id}/payment/start')
async def payment_start(order_id: str, user: dict = Depends(get_current_user)):
    async with commerce_lock(f'order:{order_id}'):
        order = await customer_order(order_id, user)
        if order['payment_method'] != 'razorpay' or order['status'] == 'cancelled':
            raise HTTPException(409, detail="Online checkout is not available for this order")
        if order.get('payment_status') in ['paid', 'refunded']:
            return {"already_verified": True, "order": order}
        if order.get('razorpay_order_id'):
            current = await reconcile_payment(order)
            if current.get('payment_status') == 'paid':
                return {"already_verified": True, "order": current}
            return {"key_id": os.environ['RAZORPAY_KEY_ID'], "razorpay_order_id": order['razorpay_order_id'], "amount": order['total_paise'], "currency": 'INR', "test_mode": os.environ['RAZORPAY_KEY_ID'].startswith('rzp_test_')}
        return await create_gateway_order(order)

@router.post('/orders/{order_id}/payment/verify')
async def payment_verify(order_id: str, data: PaymentVerification, user: dict = Depends(get_current_user)):
    async with commerce_lock(f'order:{order_id}'):
        order = await customer_order(order_id, user)
        return await verify_callback(order, data)

@router.post('/orders/{order_id}/payment/reconcile')
async def payment_reconcile(order_id: str, user: dict = Depends(get_current_user)):
    async with commerce_lock(f'order:{order_id}'):
        order = await customer_order(order_id, user)
        if not order.get('razorpay_order_id'):
            return order
        return await reconcile_payment(order)

@router.post('/admin/orders/{order_id}/collect-payment')
async def collect_payment(order_id: str, data: CollectionInput, context: dict = Depends(get_staff_shop_context)):
    async with commerce_lock(f'order:{order_id}'):
        order = await managed_order(order_id, context)
        if order.get('payment_method') not in ['cod', 'upi'] or order.get('status') == 'cancelled':
            raise HTTPException(409, detail="Only COD or direct UPI can be recorded manually")
        expected = order.get('total_paise', round(order.get('total', 0) * 100))
        if data.amount_paise != expected:
            raise HTTPException(422, detail="Received amount must match the order total")
        if order.get('payment_status') == 'paid':
            return order
        now = datetime.now(timezone.utc).isoformat()
        return await db.product_orders.find_one_and_update({"id": order_id, "shop_id": context['shop_id']}, {"$set": {"payment_status": 'paid', "payment_received_by": context['user_id'], "payment_received_at": now, "updated_at": now}, "$push": {"payment_history": {"action": 'collection_recorded', "by": context['user_id'], "amount_paise": expected, "reference": data.reference, "timestamp": now}}}, projection={"_id": 0}, return_document=True)

@router.patch('/orders/{order_id}/mark-paid')
async def submit_upi_reference(order_id: str, data: dict, user: dict = Depends(get_current_user)):
    order = await customer_order(order_id, user)
    if order.get('payment_method') != 'upi' or order.get('payment_status') == 'paid':
        raise HTTPException(409, detail="This order cannot accept a direct UPI reference")
    reference = str(data.get('reference', '')).strip()
    if not reference or len(reference) > 150:
        raise HTTPException(422, detail="Enter a payment reference")
    return await db.product_orders.find_one_and_update({"id": order_id, "user_id": user['user_id']}, {"$set": {"payment_reference": reference, "payment_status": 'pending', "updated_at": datetime.now(timezone.utc).isoformat()}}, projection={"_id": 0}, return_document=True)

@router.patch('/admin/orders/{order_id}/verify-payment')
async def legacy_manual_verification(order_id: str, verified: bool, context: dict = Depends(get_admin_shop_context)):
    order = await managed_order(order_id, context)
    if not verified:
        raise HTTPException(409, detail="Review the order payment reference; no payment is automatically marked failed")
    return await collect_payment(order_id, CollectionInput(amount_paise=order.get('total_paise', round(order.get('total', 0) * 100)), reference=order.get('payment_reference', '')), context)

@router.post('/payments/razorpay/webhook')
async def payment_webhook(request: Request):
    secret = os.environ.get('RAZORPAY_WEBHOOK_SECRET')
    if not secret:
        raise HTTPException(503, detail="Webhook verification has not been configured")
    body = await request.body()
    if len(body) > 2 * 1024 * 1024:
        raise HTTPException(413, detail="Payload too large")
    import razorpay
    try:
        raw = body.decode('utf-8')
        client_for(os.environ['RAZORPAY_SHOP_ID']).utility.verify_webhook_signature(raw, request.headers.get('X-Razorpay-Signature', ''), secret)
        event = json.loads(raw)
    except (ValueError, UnicodeDecodeError, razorpay.errors.SignatureVerificationError):
        raise HTTPException(400, detail="Invalid webhook signature or payload")
    entity = event.get('payload', {}).get('payment', {}).get('entity', {})
    refund = event.get('payload', {}).get('refund', {}).get('entity', {})
    query = {"shop_id": os.environ['RAZORPAY_SHOP_ID']}
    if entity.get('order_id'):
        query['razorpay_order_id'] = entity['order_id']
    elif refund.get('payment_id'):
        query['razorpay_payment_id'] = refund['payment_id']
    else:
        return {"received": True, "matched": False}
    order = await db.product_orders.find_one(query, {"_id": 0})
    if not order:
        return {"received": True, "matched": False}
    async with commerce_lock(f"order:{order['id']}"):
        await reconcile_payment(order, entity.get('id') or refund.get('payment_id'))
    return {"received": True}

# Retained historical reads; all new product orders use /orders above.
@router.get('/v2/orders')
async def old_orders(context: dict = Depends(get_optional_shop_context), user: dict = Depends(get_current_user)):
    query = {"user_id": user['user_id'], "shop_id": context['shop_id'] if context else {"$ne": LEGACY_SHOP_ID}}
    return await db.orders.find(query, {"_id": 0}).sort('created_at', -1).to_list(200)

@router.get('/v2/orders/{order_id}')
async def old_order(order_id: str, user: dict = Depends(get_current_user)):
    order = await db.orders.find_one({"id": order_id, "user_id": user['user_id']}, {"_id": 0})
    if not order:
        raise HTTPException(404, detail="Historical order not found")
    return order

@router.get('/v2/admin/orders')
async def old_shop_orders(context: dict = Depends(get_admin_shop_context)):
    return await db.orders.find({"shop_id": context['shop_id']}, {"_id": 0}).sort('created_at', -1).to_list(500)

@router.post('/v2/orders')
@router.post('/combined-order')
async def retired_checkout(user: dict = Depends(get_current_user)):
    raise HTTPException(410, detail="Use the standard cart checkout; service booking remains separate.")