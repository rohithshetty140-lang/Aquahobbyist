"""
Phase 1 Migration: Create shop_config documents for existing shops

This script:
1. Creates unique index for shop_config (shop_id, type)
2. Migrates tank_sizes, faq_responses from business_config
3. Migrates min_product_order_value, reschedule_restriction_* from app_config
4. Creates shop_config for each active shop

IMPORTANT:
- Does NOT delete original settings (preserved for fallback)
- Does NOT migrate social_links, upi_settings, slots (future phases)
- Creates documented migration mapping
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
import json
import os

SETTINGS_TYPE = "shop_config"


async def run_migration():
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db_name = os.environ.get('DB_NAME', 'test_database')
    db = client[db_name]
    
    print(f"=== Phase 1 Migration: shop_config ===")
    print(f"Database: {db_name}")
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print()
    
    # Step 1: Create unique index
    print("Step 1: Creating unique index for shop_config...")
    try:
        await db.settings.create_index(
            [("type", 1), ("shop_id", 1)],
            unique=True,
            partialFilterExpression={"type": SETTINGS_TYPE},
            name="shop_config_unique_idx"
        )
        print("  ✓ Index created: shop_config_unique_idx")
    except Exception as e:
        if "already exists" in str(e):
            print("  ✓ Index already exists")
        else:
            print(f"  ✗ Index creation failed: {e}")
            return
    
    # Step 2: Get source data
    print("\nStep 2: Reading source configurations...")
    
    app_config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    business_config = await db.settings.find_one({"type": "business_config"}, {"_id": 0})
    
    source_values = {
        "min_product_order_value": app_config.get("min_product_order_value", 0) if app_config else 0,
        "reschedule_restriction_enabled": app_config.get("reschedule_restriction_enabled", False) if app_config else False,
        "reschedule_restriction_hours": app_config.get("reschedule_restriction_hours", 24) if app_config else 24,
        "tank_sizes": business_config.get("tank_sizes", []) if business_config else [],
        "faq_responses": business_config.get("faq_responses", {}) if business_config else {}
    }
    
    print(f"  Source values from app_config:")
    print(f"    - min_product_order_value: {source_values['min_product_order_value']}")
    print(f"    - reschedule_restriction_enabled: {source_values['reschedule_restriction_enabled']}")
    print(f"    - reschedule_restriction_hours: {source_values['reschedule_restriction_hours']}")
    print(f"  Source values from business_config:")
    print(f"    - tank_sizes: {len(source_values['tank_sizes'])} items")
    print(f"    - faq_responses: {len(source_values['faq_responses'])} items")
    
    # Step 3: Get active shops (excluding system/legacy)
    print("\nStep 3: Finding active shops...")
    
    shops = await db.shops.find(
        {"status": {"$in": ["active", "pending"]}},
        {"_id": 0, "id": 1, "name": 1, "is_system": 1}
    ).to_list(100)
    
    # Separate system shop
    active_shops = [s for s in shops if not s.get("is_system")]
    system_shops = [s for s in shops if s.get("is_system")]
    
    print(f"  Found {len(active_shops)} active shops")
    print(f"  Found {len(system_shops)} system shops")
    
    # Step 4: Create shop_config for each shop
    print("\nStep 4: Creating shop_config documents...")
    
    migration_log = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": {
            "app_config": source_values["min_product_order_value"] is not None,
            "business_config": len(source_values["tank_sizes"]) > 0
        },
        "shops_migrated": [],
        "shops_skipped": [],
        "shops_system": []
    }
    
    for shop in active_shops:
        shop_id = shop["id"]
        shop_name = shop.get("name", "Unknown")
        
        # Check if shop_config already exists
        existing = await db.settings.find_one(
            {"type": SETTINGS_TYPE, "shop_id": shop_id},
            {"_id": 0}
        )
        
        if existing:
            print(f"  ⊘ Skipping {shop_name}: shop_config already exists")
            migration_log["shops_skipped"].append({
                "shop_id": shop_id,
                "shop_name": shop_name,
                "reason": "already_exists"
            })
            continue
        
        # Create shop_config with migrated values
        shop_config = {
            "type": SETTINGS_TYPE,
            "shop_id": shop_id,
            "tank_sizes": source_values["tank_sizes"],
            "min_product_order_value": source_values["min_product_order_value"],
            "reschedule_restriction_enabled": source_values["reschedule_restriction_enabled"],
            "reschedule_restriction_hours": source_values["reschedule_restriction_hours"],
            "faq_responses": source_values["faq_responses"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "migrated_from": {
                "app_config": ["min_product_order_value", "reschedule_restriction_enabled", "reschedule_restriction_hours"],
                "business_config": ["tank_sizes", "faq_responses"]
            },
            "migration_note": "Phase 1 migration - values copied from global config as initial defaults"
        }
        
        await db.settings.insert_one(shop_config)
        print(f"  ✓ Created shop_config for {shop_name}")
        
        migration_log["shops_migrated"].append({
            "shop_id": shop_id,
            "shop_name": shop_name,
            "values": {
                "min_product_order_value": source_values["min_product_order_value"],
                "reschedule_restriction_enabled": source_values["reschedule_restriction_enabled"],
                "tank_sizes_count": len(source_values["tank_sizes"]),
                "faq_count": len(source_values["faq_responses"])
            }
        })
    
    # Log system shops (not migrated)
    for shop in system_shops:
        migration_log["shops_system"].append({
            "shop_id": shop["id"],
            "shop_name": shop.get("name", "Unknown"),
            "reason": "system_shop"
        })
        print(f"  ⊘ Skipping {shop.get('name')}: system shop")
    
    # Step 5: Save migration log
    print("\nStep 5: Saving migration log...")
    
    log_path = "/app/mongodb_backup/phase1_migration_log.json"
    with open(log_path, 'w') as f:
        json.dump(migration_log, f, indent=2)
    print(f"  ✓ Migration log saved: {log_path}")
    
    # Step 6: Verify
    print("\nStep 6: Verification...")
    
    shop_configs = await db.settings.find({"type": SETTINGS_TYPE}).to_list(100)
    print(f"  Total shop_config documents: {len(shop_configs)}")
    
    for config in shop_configs:
        shop = await db.shops.find_one({"id": config["shop_id"]}, {"_id": 0, "name": 1})
        shop_name = shop.get("name") if shop else "Unknown"
        print(f"    - {shop_name}: min_order={config.get('min_product_order_value')}, tank_sizes={len(config.get('tank_sizes', []))}")
    
    print("\n=== Migration Complete ===")
    print(f"  Migrated: {len(migration_log['shops_migrated'])} shops")
    print(f"  Skipped: {len(migration_log['shops_skipped'])} shops")
    print(f"  System: {len(migration_log['shops_system'])} shops")
    print()
    print("NOTE: Original app_config and business_config are preserved as fallbacks.")
    print("      Future updates should be made to shop_config.")
    
    return migration_log


if __name__ == "__main__":
    asyncio.run(run_migration())
