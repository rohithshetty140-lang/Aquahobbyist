"""Run manually once after account owner confirms the preview admin PIN. Never runs at startup."""
import os
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient
import bcrypt

load_dotenv(Path(__file__).resolve().parents[1] / '.env')
database = MongoClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
phone = os.environ['ADMIN_PHONE']
pin = os.environ['MATSYA_CONFIRMED_ADMIN_PIN']
user = database.users.find_one({'phone': phone, 'roles': 'super_admin'}, {'id': 1})
if not user or len(pin) != 4 or not pin.isdigit():
    raise RuntimeError('Confirmed admin account or PIN is invalid')
database.users.update_one({'id': user['id']}, {'$set': {'pin_hash': bcrypt.hashpw(pin.encode(), bcrypt.gensalt()).decode(), 'pin_attempts': 0, 'pin_locked_until': None}, '$inc': {'token_version': 1}})
database.audit_logs.insert_one({'action': 'preview_admin_pin_aligned_with_user_confirmation', 'user_id': user['id'], 'timestamp': datetime.now(timezone.utc).isoformat()})
print('Confirmed preview admin credential aligned; all other accounts unchanged.')