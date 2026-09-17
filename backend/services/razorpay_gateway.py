"""Standard Checkout only. No split payments/transfers or client-asserted Paid state."""
import os
from datetime import datetime, timezone
from starlette.concurrency import run_in_threadpool
from fastapi import HTTPException
import razorpay
from requests import RequestException
from database import db
from services.payment_settings import gateway_bound

def client_for(shop_id):
    if not gateway_bound(shop_id):
        raise HTTPException(422, detail="Online payments are not connected for this shop")
    return razorpay.Client(auth=(os.environ['RAZORPAY_KEY_ID'], os.environ['RAZORPAY_KEY_SECRET']))

async def create_gateway_order(order):
    client = client_for(order['shop_id'])
    if order['total_paise'] < 100:
        raise HTTPException(422, detail="Online payment minimum is ₹1")
    try:
        response = await run_in_threadpool(client.order.create, {"amount": order['total_paise'], "currency": "INR", "receipt": order['id'][:40], "payment_capture": 1, "notes": {"matsya_order_id": order['id'], "shop_id": order['shop_id']}})
    except (razorpay.errors.BadRequestError, razorpay.errors.GatewayError, razorpay.errors.ServerError, RequestException):
        raise HTTPException(502, detail="Razorpay could not start checkout. No payment was confirmed.")
    if response.get('amount') != order['total_paise'] or response.get('currency') != 'INR':
        raise HTTPException(502, detail="Gateway order amount mismatch")
    await db.product_orders.update_one({"id": order['id'], "shop_id": order['shop_id']}, {"$set": {"razorpay_order_id": response['id'], "payment_gateway": "razorpay", "test_mode": os.environ['RAZORPAY_KEY_ID'].startswith('rzp_test_')}})
    return {"key_id": os.environ['RAZORPAY_KEY_ID'], "razorpay_order_id": response['id'], "amount": response['amount'], "currency": "INR", "test_mode": os.environ['RAZORPAY_KEY_ID'].startswith('rzp_test_')}

async def reconcile_payment(order, payment_id=None):
    client = client_for(order['shop_id'])
    try:
        gateway_order = await run_in_threadpool(client.order.fetch, order['razorpay_order_id'])
        if payment_id:
            payment = await run_in_threadpool(client.payment.fetch, payment_id)
        elif order.get('razorpay_payment_id'):
            payment = await run_in_threadpool(client.payment.fetch, order['razorpay_payment_id'])
        else:
            entries = await run_in_threadpool(client.order.payments, order['razorpay_order_id'])
            payments = entries.get('items', [])
            payment = next((p for p in payments if p.get('status') in ['captured', 'refunded']), payments[-1] if payments else None)
    except (razorpay.errors.BadRequestError, razorpay.errors.GatewayError, razorpay.errors.ServerError, RequestException):
        raise HTTPException(502, detail="Unable to verify with Razorpay. Payment remains unconfirmed; please retry.")
    if gateway_order.get('amount') != order['total_paise'] or gateway_order.get('currency') != 'INR':
        raise HTTPException(409, detail="Gateway order does not match this order")
    if not payment:
        return order
    if payment.get('order_id') != order['razorpay_order_id'] or payment.get('amount') != order['total_paise'] or payment.get('currency') != 'INR':
        raise HTTPException(409, detail="Payment does not match this shop order")
    status = payment.get('status')
    refunded = payment.get('amount_refunded', 0)
    new_status = 'refunded' if refunded >= order['total_paise'] and refunded > 0 else 'paid' if status == 'captured' else 'failed' if status == 'failed' else 'pending'
    if order.get('payment_status') in ['paid', 'refunded'] and new_status in ['failed', 'pending']:
        return order
    if new_status == 'paid' and (not payment.get('captured') or gateway_order.get('amount_paid', 0) < order['total_paise']):
        raise HTTPException(409, detail="Payment is not captured yet")
    now = datetime.now(timezone.utc).isoformat()
    fields = {"payment_status": new_status, "razorpay_payment_id": payment['id'], "refunded_amount_paise": refunded, "payment_verified_at": now, "updated_at": now}
    event = {"action": "provider_payment_verified", "status": new_status, "payment_id": payment['id'], "timestamp": now}
    update = {"$set": fields}
    if order.get('payment_status') != new_status or order.get('razorpay_payment_id') != payment['id']:
        update['$push'] = {"payment_history": event}
    result = await db.product_orders.find_one_and_update({"id": order['id'], "shop_id": order['shop_id']}, update, projection={"_id": 0}, return_document=True)
    return result

async def verify_callback(order, data):
    if data.razorpay_order_id != order.get('razorpay_order_id'):
        raise HTTPException(400, detail="Payment order mismatch")
    client = client_for(order['shop_id'])
    try:
        client.utility.verify_payment_signature({"razorpay_order_id": order['razorpay_order_id'], "razorpay_payment_id": data.razorpay_payment_id, "razorpay_signature": data.razorpay_signature})
    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(400, detail="Payment signature is invalid")
    return await reconcile_payment(order, data.razorpay_payment_id)