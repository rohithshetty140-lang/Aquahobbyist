"""Reuse existing UPI documents; archive a backup before removing redundant checkout config fields."""
import os
import json
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient

root = Path(__file__).resolve().parents[1]
load_dotenv(root / '.env')
db = MongoClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
originals = list(db.settings.find({'type': {'$in': ['upi_settings', 'shop_config']}}, {'_id': 0}))
backup = root.parent / 'mongodb_backup' / f"payment-consolidation-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}.json"
backup.parent.mkdir(exist_ok=True)
backup.write_text(json.dumps(originals, indent=2, default=str))
for shop in db.shops.find({'is_system': {'$ne': True}}, {'_id': 0, 'id': 1}):
    sid = shop['id']; query = {'type': 'upi_settings', 'shop_id': sid}
    payments = db.settings.find_one(query, {'_id': 0}) or {}
    old = db.settings.find_one({'type': 'shop_config', 'shop_id': sid}, {'_id': 0}) or {}
    defaults = {'upi_enabled': False, 'upi_id': '', 'cod_enabled': True,
        'online_enabled': sid == os.environ['RAZORPAY_SHOP_ID'],
        'min_product_order_value': old.get('min_product_order_value', 0), 'delivery_charge': 0}
    updates = {key: value for key, value in defaults.items() if key not in payments}
    db.settings.update_one(query, {'$set': {**updates, 'type': 'upi_settings', 'shop_id': sid}}, upsert=True)
    db.settings.update_one({'type': 'shop_config', 'shop_id': sid}, {'$unset': {'min_product_order_value': ''}})
print('Canonical payment configuration consolidated; historical backup:', str(backup))