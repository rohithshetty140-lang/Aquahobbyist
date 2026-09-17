from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta
import uuid
from pymongo.errors import DuplicateKeyError
from fastapi import HTTPException
from database import db

@asynccontextmanager
async def commerce_lock(key):
    now = datetime.now(timezone.utc); lease = str(uuid.uuid4())
    try:
        await db.commerce_locks.find_one_and_update({"_id": key, "expires_at": {"$lte": now}}, {"$set": {"lease": lease, "expires_at": now + timedelta(minutes=2)}}, upsert=True)
    except DuplicateKeyError:
        raise HTTPException(409, detail="This order is being updated. Please retry shortly.")
    try:
        yield
    finally:
        await db.commerce_locks.delete_one({"_id": key, "lease": lease})