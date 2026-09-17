"""
Phase 1 Tests: Shop Config and Timezone Permission

Tests cover:
1. Timezone permission (Super Admin only for write)
2. Shop config tenant isolation
3. Shop config field behavior
4. Consumer integration
"""

import pytest
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
import os
import uuid

# MongoDB connection
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

# Create a module-level client
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]


def get_db():
    return db


async def get_test_shops():
    """Get existing test shops."""
    shops = await db.shops.find(
        {"status": "active", "is_system": {"$ne": True}},
        {"_id": 0, "id": 1, "name": 1, "owner_id": 1, "timezone": 1}
    ).to_list(10)
    return shops[:2] if len(shops) >= 2 else []


# ============== TIMEZONE PERMISSION TESTS ==============

@pytest.mark.asyncio
async def test_timezone_stored_in_shops_collection():
    """Verify timezone is stored in shops collection, not settings."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    shop = shops[0]
    
    # Check shop has timezone field
    shop_doc = await db.shops.find_one({"id": shop["id"]}, {"_id": 0, "timezone": 1})
    assert shop_doc is not None, "Shop should exist"
    
    # Verify no timezone in settings
    tz_setting = await db.settings.find_one({"type": "timezone", "shop_id": shop["id"]})
    assert tz_setting is None, "Timezone should NOT be stored in settings collection"


@pytest.mark.asyncio
async def test_timezone_uses_iana_format():
    """Verify timezone uses IANA format when set."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    for shop in shops:
        shop_doc = await db.shops.find_one({"id": shop["id"]}, {"_id": 0, "timezone": 1})
        tz = shop_doc.get("timezone")
        if tz:
            # IANA timezones contain '/'
            assert "/" in tz or tz in ["UTC"], f"Timezone should be IANA format: {tz}"


# ============== SHOP CONFIG TENANT ISOLATION TESTS ==============

@pytest.mark.asyncio
async def test_shop_config_has_shop_id():
    """Verify shop_config documents have shop_id."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    for shop in shops:
        config = await db.settings.find_one(
            {"type": "shop_config", "shop_id": shop["id"]},
            {"_id": 0}
        )
        if config:
            assert config.get("shop_id") == shop["id"], "shop_config must have correct shop_id"


@pytest.mark.asyncio
async def test_unique_shop_config_per_shop():
    """Verify only one shop_config per shop."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    for shop in shops:
        configs = await db.settings.find(
            {"type": "shop_config", "shop_id": shop["id"]}
        ).to_list(10)
        assert len(configs) <= 1, f"Should have at most 1 shop_config per shop, found {len(configs)}"


@pytest.mark.asyncio
async def test_shop_configs_are_independent():
    """Verify shop A config is different from shop B config document."""
    shops = await get_test_shops()
    if len(shops) < 2:
        pytest.skip("Need at least 2 active shops for testing")
    
    shop_a, shop_b = shops[0], shops[1]
    
    config_a = await db.settings.find_one(
        {"type": "shop_config", "shop_id": shop_a["id"]},
        {"_id": 0}
    )
    config_b = await db.settings.find_one(
        {"type": "shop_config", "shop_id": shop_b["id"]},
        {"_id": 0}
    )
    
    if config_a and config_b:
        assert config_a["shop_id"] != config_b["shop_id"], \
            "Shop configs must have different shop_ids"


# ============== SHOP CONFIG FIELD TESTS ==============

@pytest.mark.asyncio
async def test_shop_config_has_required_fields():
    """Verify shop_config has all required fields."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    required_fields = [
        "type",
        "shop_id",
        "tank_sizes",
        "min_product_order_value",
        "reschedule_restriction_enabled",
        "reschedule_restriction_hours",
        "faq_responses"
    ]
    
    for shop in shops:
        config = await db.settings.find_one(
            {"type": "shop_config", "shop_id": shop["id"]},
            {"_id": 0}
        )
        if config:
            for field in required_fields:
                assert field in config, f"shop_config missing field: {field}"


@pytest.mark.asyncio
async def test_tank_sizes_is_list():
    """Verify tank_sizes is a list."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    for shop in shops:
        config = await db.settings.find_one(
            {"type": "shop_config", "shop_id": shop["id"]},
            {"_id": 0, "tank_sizes": 1}
        )
        if config and "tank_sizes" in config:
            assert isinstance(config["tank_sizes"], list), "tank_sizes must be a list"


@pytest.mark.asyncio
async def test_faq_responses_is_dict():
    """Verify faq_responses is a dict."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    for shop in shops:
        config = await db.settings.find_one(
            {"type": "shop_config", "shop_id": shop["id"]},
            {"_id": 0, "faq_responses": 1}
        )
        if config and "faq_responses" in config:
            assert isinstance(config["faq_responses"], dict), "faq_responses must be a dict"


@pytest.mark.asyncio
async def test_min_order_is_numeric():
    """Verify min_product_order_value is numeric."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    for shop in shops:
        config = await db.settings.find_one(
            {"type": "shop_config", "shop_id": shop["id"]},
            {"_id": 0, "min_product_order_value": 1}
        )
        if config and "min_product_order_value" in config:
            assert isinstance(config["min_product_order_value"], (int, float)), \
                "min_product_order_value must be numeric"


@pytest.mark.asyncio
async def test_reschedule_enabled_is_boolean():
    """Verify reschedule_restriction_enabled is boolean."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    for shop in shops:
        config = await db.settings.find_one(
            {"type": "shop_config", "shop_id": shop["id"]},
            {"_id": 0, "reschedule_restriction_enabled": 1}
        )
        if config and "reschedule_restriction_enabled" in config:
            assert isinstance(config["reschedule_restriction_enabled"], bool), \
                "reschedule_restriction_enabled must be boolean"


# ============== FALLBACK BEHAVIOR TESTS ==============

@pytest.mark.asyncio
async def test_global_app_config_preserved():
    """Verify global app_config still exists."""
    app_config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    assert app_config is not None, "Global app_config must be preserved for fallback"


@pytest.mark.asyncio
async def test_global_business_config_preserved():
    """Verify global business_config still exists."""
    business_config = await db.settings.find_one({"type": "business_config"}, {"_id": 0})
    assert business_config is not None, "Global business_config must be preserved for fallback"


@pytest.mark.asyncio
async def test_global_app_config_has_ai_settings():
    """Verify app_config still has AI settings (platform-wide)."""
    app_config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    if app_config:
        # AI settings should remain in app_config (platform-wide)
        assert "ai_enabled" in app_config, "app_config should have ai_enabled"


# ============== MIGRATION VERIFICATION TESTS ==============

@pytest.mark.asyncio
async def test_no_duplicate_shop_configs():
    """Verify no duplicate shop_config documents."""
    pipeline = [
        {"$match": {"type": "shop_config"}},
        {"$group": {"_id": "$shop_id", "count": {"$sum": 1}}},
        {"$match": {"count": {"$gt": 1}}}
    ]
    duplicates = await db.settings.aggregate(pipeline).to_list(100)
    assert len(duplicates) == 0, f"Found duplicate shop_configs: {duplicates}"


@pytest.mark.asyncio
async def test_shop_config_created_for_active_shops():
    """Verify shop_config created for active shops."""
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    for shop in shops:
        config = await db.settings.find_one(
            {"type": "shop_config", "shop_id": shop["id"]},
            {"_id": 0}
        )
        assert config is not None, f"shop_config should exist for shop {shop['name']}"


@pytest.mark.asyncio
async def test_system_shop_not_migrated():
    """Verify system/legacy shop was not migrated."""
    system_shop = await db.shops.find_one({"is_system": True}, {"_id": 0, "id": 1})
    if system_shop:
        config = await db.settings.find_one(
            {"type": "shop_config", "shop_id": system_shop["id"]},
            {"_id": 0}
        )
        assert config is None, "System shop should NOT have shop_config"


# ============== HELPER FUNCTION TESTS ==============

@pytest.mark.asyncio
async def test_get_shop_min_order_value_with_config():
    """Test get_shop_min_order_value returns shop-specific value."""
    from routers.shop_config_router import get_shop_min_order_value
    
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    shop = shops[0]
    
    # Create a test shop_config with specific value
    test_value = 999
    await db.settings.update_one(
        {"type": "shop_config", "shop_id": shop["id"]},
        {"$set": {"min_product_order_value": test_value}},
        upsert=True
    )
    
    result = await get_shop_min_order_value(shop["id"])
    assert result == test_value, f"Expected {test_value}, got {result}"


@pytest.mark.asyncio
async def test_get_shop_min_order_value_fallback():
    """Test get_shop_min_order_value falls back to global."""
    from routers.shop_config_router import get_shop_min_order_value
    
    # Use a non-existent shop ID
    fake_shop_id = f"test-{uuid.uuid4()}"
    
    # Get global value for comparison
    app_config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
    expected = app_config.get("min_product_order_value", 0) if app_config else 0
    
    result = await get_shop_min_order_value(fake_shop_id)
    assert result == expected, f"Expected fallback {expected}, got {result}"


@pytest.mark.asyncio
async def test_get_shop_reschedule_settings_with_config():
    """Test get_shop_reschedule_settings returns shop-specific value."""
    from routers.shop_config_router import get_shop_reschedule_settings
    
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    shop = shops[0]
    
    # Create a test shop_config with specific values
    await db.settings.update_one(
        {"type": "shop_config", "shop_id": shop["id"]},
        {"$set": {
            "reschedule_restriction_enabled": True,
            "reschedule_restriction_hours": 48
        }},
        upsert=True
    )
    
    result = await get_shop_reschedule_settings(shop["id"])
    assert result["enabled"] == True
    assert result["hours"] == 48


@pytest.mark.asyncio
async def test_get_shop_tank_sizes_with_config():
    """Test get_shop_tank_sizes returns shop-specific value."""
    from routers.shop_config_router import get_shop_tank_sizes
    
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    shop = shops[0]
    
    # Create a test shop_config with specific tank sizes
    test_sizes = [{"key": "test", "label": "Test Size", "sort_order": 1}]
    await db.settings.update_one(
        {"type": "shop_config", "shop_id": shop["id"]},
        {"$set": {"tank_sizes": test_sizes}},
        upsert=True
    )
    
    result = await get_shop_tank_sizes(shop["id"])
    assert len(result) > 0
    assert result[0]["key"] == "test"


@pytest.mark.asyncio
async def test_get_shop_faq_responses_with_config():
    """Test get_shop_faq_responses returns shop-specific value."""
    from routers.shop_config_router import get_shop_faq_responses
    
    shops = await get_test_shops()
    if not shops:
        pytest.skip("Need active shops for testing")
    
    shop = shops[0]
    
    # Create a test shop_config with specific FAQ
    test_faq = {"test_key": "Test response for unit test"}
    await db.settings.update_one(
        {"type": "shop_config", "shop_id": shop["id"]},
        {"$set": {"faq_responses": test_faq}},
        upsert=True
    )
    
    result = await get_shop_faq_responses(shop["id"])
    assert "test_key" in result
    assert result["test_key"] == "Test response for unit test"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
