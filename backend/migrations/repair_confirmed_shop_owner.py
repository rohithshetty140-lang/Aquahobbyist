"""Manual user-approved owner correction; no PIN changes or inferred phone ownership."""
import argparse
import hashlib
import json
import os
import uuid
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient, ReturnDocument

parser = argparse.ArgumentParser()
parser.add_argument('--shop-id', required=True)
parser.add_argument('--expected-owner-id', required=True)
parser.add_argument('--new-owner-phone', required=True)
parser.add_argument('--confirmation', required=True)
args = parser.parse_args()
load_dotenv(Path(__file__).resolve().parents[1] / '.env')
db = MongoClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
target = db.users.find_one({'phone': args.new_owner_phone}, {'_id': 0, 'id': 1, 'roles': 1})
shop = db.shops.find_one({'id': args.shop_id}, {'_id': 0})
if not target or 'shop_admin' not in target.get('roles', []) or not shop:
    raise RuntimeError('Existing shop-admin account or shop was not found')
approval = db.role_requests.find_one({'user_id': target['id'], 'requested_role': 'shop_admin', 'status': 'approved'}, {'_id': 0, 'id': 1})
if not approval:
    raise RuntimeError('No existing approved shop-admin request')
expected_confirmation = f"CONFIRM {shop['name']} OWNER {args.new_owner_phone}"
if args.confirmation != expected_confirmation:
    raise RuntimeError('Explicit confirmation does not match this shop/account')
if shop.get('owner_id') == target['id']:
    print('Already repaired; no records changed.')
    raise SystemExit(0)
if shop.get('owner_id') != args.expected_owner_id:
    raise RuntimeError('Owner changed; refusing to overwrite a different owner')
collections = ['bookings', 'product_orders', 'work_items', 'amc_plans', 'attendance', 'shop_staff', 'tank_shop_notes', 'gallery', 'settings']
def fingerprints():
    output = {}
    for name in collections:
        records = list(db[name].find({'shop_id': args.shop_id}, {'_id': 0}).sort('id', 1))
        output[name] = {'count': len(records), 'sha256': hashlib.sha256(json.dumps(records, sort_keys=True, default=str).encode()).hexdigest()}
    return output
before = fingerprints()
operation = str(uuid.uuid5(uuid.NAMESPACE_URL, f"confirmed-owner:{args.shop_id}:{target['id']}"))
directory = Path(__file__).resolve().parents[2] / 'mongodb_backup'
directory.mkdir(exist_ok=True)
backup = directory / f'owner-repair-{operation}.json'
backup.write_text(json.dumps({'shop_before': shop, 'scoped_record_fingerprints': before}, indent=2, default=str))
event = {'id': operation, 'action': 'confirmed_shop_owner_repair', 'shop_id': args.shop_id,
    'old_owner_id': args.expected_owner_id, 'new_owner_id': target['id'], 'approved_request_id': approval['id'],
    'actor_type': 'user_confirmed_maintenance', 'confirmation': args.confirmation,
    'reason': 'User explicitly confirmed rightful owner; correcting legacy test-owner linkage', 'timestamp': datetime.now(timezone.utc).isoformat()}
# Single-document update makes the owner change and its primary audit record atomic on standalone MongoDB.
updated = db.shops.find_one_and_update({'id': args.shop_id, 'owner_id': args.expected_owner_id}, {'$set': {'owner_id': target['id']}, '$push': {'ownership_history': event.copy()}}, projection={'_id': 0}, return_document=ReturnDocument.AFTER)
if not updated:
    raise RuntimeError('Owner CAS failed; no replacement was applied')
db.audit_logs.update_one({'id': operation}, {'$setOnInsert': event.copy()}, upsert=True)
after = fingerprints()
assert before == after, 'Concurrent scoped-record changes detected; inspect preserved backup'
assert all(updated.get(key) == value for key, value in shop.items() if key not in ['owner_id', 'ownership_history']), 'Unexpected shop-field changes'
print(json.dumps({'repaired': True, 'shop_id': args.shop_id, 'new_owner_id': target['id'], 'history_and_scoped_records_unchanged': True, 'audit_id': operation, 'backup': str(backup)}))