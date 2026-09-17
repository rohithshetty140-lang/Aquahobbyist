"""Go-live reset: clears demo/test data and seeds the live Super Admin and shop.

Run once: python scripts/golive_reset.py
"""
import asyncio
import os
import subprocess
import uuid
from datetime import datetime, timezone

import bcrypt
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv('/app/backend/.env')

SUPER_ADMIN_PHONE = "9221802706"
SUPER_ADMIN_NAME = "Owner"
SUPER_ADMIN_PIN = "1234"
SHOP_NAME = "Aquaworld Nature Gallery"
SHOP_CITY = "Thane"
KEEP_PRODUCTS = ["Food", "Filter", "TOPICA FOOD MEDIUM", "fish food goldfish"]


async def main():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d%H%M')
    target = f"/app/mongodb_backup/pre_golive_{stamp}"
    subprocess.run(["mongodump", "--uri", os.environ['MONGO_URL'], "--db", os.environ['DB_NAME'], "--out", target], check=True)
    print("backup ->", target)

    client = AsyncIOMotorClient(os.environ['MONGO_URL'])
    db = client[os.environ['DB_NAME']]
    keep = await db.products.find({"name": {"$in": KEEP_PRODUCTS}}, {"_id": 0}).to_list(50)

    for name in await db.list_collection_names():
        await db[name].delete_many({})
    print("cleared all collections")

    now = datetime.now(timezone.utc).isoformat()
    admin_id = str(uuid.uuid4())
    shop_id = str(uuid.uuid4())
    await db.users.insert_one({
        "id": admin_id, "phone": SUPER_ADMIN_PHONE, "name": SUPER_ADMIN_NAME, "city": SHOP_CITY,
        "roles": ["customer", "shop_admin", "super_admin"], "is_admin": True, "last_active_role": "super_admin",
        "pin_hash": bcrypt.hashpw(SUPER_ADMIN_PIN.encode(), bcrypt.gensalt()).decode(),
        "pin_attempts": 0, "recovery_attempts": 0, "pin_locked_until": None, "recovery_locked_until": None,
        "token_version": 0, "created_at": now})
    await db.shops.insert_one({
        "id": shop_id, "name": SHOP_NAME, "city": SHOP_CITY, "address": "", "pincode": "", "gst_number": "",
        "business_phone": SUPER_ADMIN_PHONE, "description": "Aquarium setup, maintenance and AMC",
        "owner_id": admin_id, "owner_name": SUPER_ADMIN_NAME, "owner_phone": SUPER_ADMIN_PHONE,
        "status": "active", "timezone": "Asia/Kolkata", "created_at": now, "approved_at": now})
    await db.users.update_one({"id": admin_id}, {"$set": {"associated_shop_id": shop_id, "current_shop_id": shop_id}})
    await db.settings.insert_one({
        "id": str(uuid.uuid4()), "type": "upi_settings", "shop_id": shop_id, "upi_enabled": False, "upi_id": "",
        "upi_number": "", "upi_qr_url": "", "cod_enabled": True, "online_enabled": False,
        "min_product_order_value": 0, "delivery_charge": 0, "updated_at": now, "updated_by": admin_id})

    categories = {}
    for product in keep:
        label = product.get("category") or "General"
        if label not in categories:
            category_id = str(uuid.uuid4())
            categories[label] = category_id
            await db.categories.insert_one({"id": category_id, "shop_id": shop_id, "name": label, "is_active": True, "created_at": now})
        await db.products.insert_one({**product, "id": str(uuid.uuid4()), "shop_id": shop_id, "category": label,
            "category_id": categories[label], "is_active": True, "order_reservations": {}, "created_at": now, "updated_at": now})
    print(f"seeded super admin {SUPER_ADMIN_PHONE}, shop '{SHOP_NAME}' ({shop_id}), {len(keep)} products, {len(categories)} categories")

asyncio.run(main())
