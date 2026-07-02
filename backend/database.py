"""Database connection, indexes, and startup initialization."""
from motor.motor_asyncio import AsyncIOMotorClient
from pathlib import Path
from dotenv import load_dotenv
import os
import uuid
import logging
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
load_dotenv(ROOT_DIR / '.env')

logger = logging.getLogger(__name__)

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]


async def create_indexes():
    """Create MongoDB indexes for performance."""
    try:
        await db.users.create_index("phone", unique=True)
        await db.users.create_index("roles")
        await db.bookings.create_index("user_id")
        await db.bookings.create_index("user_phone")
        await db.bookings.create_index("date")
        await db.bookings.create_index("status")
        await db.bookings.create_index("amc_id")
        await db.bookings.create_index([("date", 1), ("time_slot", 1)])
        await db.slot_locks.create_index([("date", 1), ("time_slot", 1)], unique=True)
        await db.product_orders.create_index("user_id")
        await db.product_orders.create_index("user_phone")
        await db.product_orders.create_index("status")
        await db.products.create_index("category")
        await db.products.create_index("stock")
        await db.amc_plans.create_index("customer_phone")
        await db.amc_plans.create_index("customer_id")
        await db.amc_plans.create_index("status")
        await db.reviews.create_index("user_id")
        await db.reviews.create_index("status")
        await db.gallery.create_index([("created_at", -1)])
        await db.ai_usage.create_index([("user_id", 1), ("date", 1)])
        await db.notifications.create_index("user_id")
        await db.notifications.create_index([("created_at", -1)])
        await db.audit_logs.create_index([("created_at", -1)])
        await db.audit_logs.create_index("entity_type")
        # Work Assignment Engine indexes
        await db.work_items.create_index("customer_id")
        await db.work_items.create_index("status")
        await db.work_items.create_index("schedule_date")
        await db.work_items.create_index("staff_assignments.staff_id")
        await db.work_items.create_index([("customer_id", 1), ("status", 1)])
        await db.work_items.create_index([("schedule_date", 1), ("status", 1)])
        await db.staff_availability.create_index("staff_id", unique=True)
        await db.merge_suggestions.create_index("source_work_item_id")
        await db.merge_suggestions.create_index("target_work_item_id")
        logger.info("MongoDB indexes created successfully")
    except Exception as e:
        logger.warning(f"Index creation note: {e}")


async def migrate_user_roles():
    """Add roles[] field to existing users who don't have it."""
    admin_phone = os.environ.get('ADMIN_PHONE', '9221802706')
    
    # Users without roles field
    users_without_roles = await db.users.find(
        {"roles": {"$exists": False}}, {"_id": 0, "id": 1, "phone": 1, "is_admin": 1}
    ).to_list(10000)
    
    for user in users_without_roles:
        if user.get("phone") == admin_phone or user.get("is_admin"):
            roles = ["customer", "shop_admin", "super_admin"]
        else:
            roles = ["customer"]
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {"roles": roles}}
        )
    
    if users_without_roles:
        logger.info(f"Migrated roles for {len(users_without_roles)} users")


async def init_default_services():
    """Initialize default services if none exist."""
    count = await db.services.count_documents({})
    if count == 0:
        now = datetime.now(timezone.utc).isoformat()
        default_services = [
            {
                "id": str(uuid.uuid4()),
                "name": "Aquarium Setup",
                "service_key": "setup",
                "description": "New tank setup, cycling, and initial fish introduction",
                "pricing": {
                    "small_min": 2000, "small_max": 3500,
                    "medium_min": 4000, "medium_max": 6500,
                    "large_min": 7000, "large_max": 12000
                },
                "is_active": True,
                "created_at": now,
                "updated_at": now
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Aquarium Maintenance",
                "service_key": "maintenance",
                "description": "Regular cleaning, water changes, and health checks",
                "pricing": {
                    "small_min": 500, "small_max": 800,
                    "medium_min": 1000, "medium_max": 1500,
                    "large_min": 2000, "large_max": 3000
                },
                "is_active": True,
                "created_at": now,
                "updated_at": now
            }
        ]
        await db.services.insert_many(default_services)
        logger.info("Default services initialized")


async def run_startup():
    """Run all startup tasks."""
    await create_indexes()
    await migrate_user_roles()
    await init_default_services()
