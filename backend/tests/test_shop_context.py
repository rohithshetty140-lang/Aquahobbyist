"""
Unit Tests for Shop Context / Tenant Security Module
=====================================================

Tests the central tenant authorization mechanism to ensure:
1. Owner authorization works correctly
2. Staff authorization works correctly  
3. Customer authorization works correctly
4. Super admin authorization works correctly
5. Cross-shop access is blocked
6. Legacy/System shop is protected
7. Shop ID manipulation is detected
8. Non-leaky error responses (404 vs 403)

Run with: pytest tests/test_shop_context.py -v
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

# Import the module under test
import sys
sys.path.insert(0, '/app/backend')

from shop_context import (
    LEGACY_SHOP_ID,
    ACTIVE_SHOP_STATUSES,
    authorize_shop_access,
    _get_requested_shop_id,
    _validate_shop_exists_and_accessible,
    _check_user_shop_authorization,
    validate_and_get_shop_resource,
    validate_customer_tank,
    add_shop_filter,
    verify_shop_id_not_in_body,
    exclude_legacy_shop_filter,
    get_shop_scoped_list,
)
from auth import ROLE_SUPER_ADMIN, ROLE_SHOP_ADMIN, ROLE_EMPLOYEE, ROLE_CUSTOMER


# ============== TEST FIXTURES ==============

# Test shop IDs
SHOP_A_ID = "shop-a-uuid-1111"
SHOP_B_ID = "shop-b-uuid-2222"

# Test user IDs
OWNER_A_ID = "owner-a-uuid"
OWNER_B_ID = "owner-b-uuid"
STAFF_A_ID = "staff-a-uuid"
CUSTOMER_ID = "customer-uuid"
SUPER_ADMIN_ID = "super-admin-uuid"
UNAUTHORIZED_ID = "unauthorized-uuid"

# Test shop documents
SHOP_A = {
    "id": SHOP_A_ID,
    "name": "Shop A",
    "status": "active",
    "owner_id": OWNER_A_ID,
    "is_system": False
}

SHOP_B = {
    "id": SHOP_B_ID,
    "name": "Shop B",
    "status": "active",
    "owner_id": OWNER_B_ID,
    "is_system": False
}

LEGACY_SHOP = {
    "id": LEGACY_SHOP_ID,
    "name": "Legacy System Shop",
    "status": "system",
    "owner_id": None,
    "is_system": True
}

INACTIVE_SHOP = {
    "id": "inactive-shop-uuid",
    "name": "Inactive Shop",
    "status": "pending",
    "owner_id": "someone",
    "is_system": False
}


# ============== MOCK DATABASE ==============

class MockDB:
    """Mock database for testing."""
    
    def __init__(self):
        self.shops = MockCollection()
        self.users = MockCollection()
        self.shop_staff = MockCollection()
        self.products = MockCollection()
        self.user_tanks = MockCollection()
        self.security_audit_logs = MockCollection()
    
    def __getitem__(self, name):
        return getattr(self, name, MockCollection())


class MockCollection:
    """Mock MongoDB collection."""
    
    def __init__(self):
        self.data = {}
        self._find_one_result = None
        self._find_results = []
    
    def set_find_one_result(self, result):
        self._find_one_result = result
    
    def set_find_results(self, results):
        self._find_results = results
    
    async def find_one(self, query, projection=None):
        return self._find_one_result
    
    def find(self, query, projection=None):
        mock_cursor = MockCursor(self._find_results)
        return mock_cursor
    
    async def insert_one(self, doc):
        return MagicMock(inserted_id="test-id")
    
    async def update_one(self, query, update, upsert=False):
        return MagicMock(modified_count=1)
    
    async def find_one_and_update(self, query, update, return_document=True):
        return self._find_one_result
    
    async def delete_one(self, query):
        return MagicMock(deleted_count=1)
    
    async def count_documents(self, query):
        return len(self._find_results)


class MockCursor:
    """Mock MongoDB cursor."""
    
    def __init__(self, results):
        self.results = results
    
    def sort(self, *args):
        return self
    
    def skip(self, n):
        return self
    
    def limit(self, n):
        return self
    
    async def to_list(self, length):
        return self.results


# ============== AUTHORIZATION TESTS ==============

class TestAuthorizeShopAccess:
    """Tests for the core authorize_shop_access function."""
    
    @pytest.mark.asyncio
    async def test_no_shop_context_returns_unauthorized(self):
        """Test that missing shop context fails authorization."""
        with patch('shop_context.db') as mock_db:
            mock_db.users = MockCollection()
            mock_db.users.set_find_one_result({"id": CUSTOMER_ID, "current_shop_id": None})
            
            result = await authorize_shop_access(
                user_id=CUSTOMER_ID,
                roles=[ROLE_CUSTOMER],
                x_shop_id=None
            )
            
            assert not result.authorized
            assert "Shop context required" in result.error_message
    
    @pytest.mark.asyncio
    async def test_shop_not_found_returns_unauthorized(self):
        """Test that non-existent shop fails authorization."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(None)  # Shop not found
            
            result = await authorize_shop_access(
                user_id=CUSTOMER_ID,
                roles=[ROLE_CUSTOMER],
                x_shop_id="nonexistent-shop"
            )
            
            assert not result.authorized
            assert "not found" in result.error_message.lower()
    
    @pytest.mark.asyncio
    async def test_owner_is_authorized(self):
        """Test that shop owner is authorized."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_A)
            
            result = await authorize_shop_access(
                user_id=OWNER_A_ID,
                roles=[ROLE_SHOP_ADMIN],
                x_shop_id=SHOP_A_ID
            )
            
            assert result.authorized
            assert result.is_owner
            assert result.user_role_in_shop == "shop_admin"
            assert result.shop_id == SHOP_A_ID
    
    @pytest.mark.asyncio
    async def test_owner_cannot_access_other_shop(self):
        """Test that shop owner cannot access another shop."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_B)  # Shop B, owned by OWNER_B
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result(None)  # Not staff
            mock_db.users = MockCollection()
            mock_db.users.set_find_one_result({"id": OWNER_A_ID, "connected_shops": [], "shop_id": None})
            
            result = await authorize_shop_access(
                user_id=OWNER_A_ID,  # Owner of Shop A
                roles=[ROLE_SHOP_ADMIN],
                x_shop_id=SHOP_B_ID,  # Trying to access Shop B
                required_role_level="admin"
            )
            
            assert not result.authorized
    
    @pytest.mark.asyncio
    async def test_super_admin_can_access_any_shop(self):
        """Test that super admin can access any shop."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_A)
            
            result = await authorize_shop_access(
                user_id=SUPER_ADMIN_ID,
                roles=[ROLE_SUPER_ADMIN],
                x_shop_id=SHOP_A_ID
            )
            
            assert result.authorized
            assert result.is_super_admin
            assert result.user_role_in_shop == "super_admin"
    
    @pytest.mark.asyncio
    async def test_super_admin_can_access_legacy_shop(self):
        """Test that super admin can access Legacy/System shop."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(LEGACY_SHOP)
            
            result = await authorize_shop_access(
                user_id=SUPER_ADMIN_ID,
                roles=[ROLE_SUPER_ADMIN],
                x_shop_id=LEGACY_SHOP_ID
            )
            
            assert result.authorized
            assert result.is_super_admin
    
    @pytest.mark.asyncio
    async def test_regular_user_cannot_access_legacy_shop(self):
        """Test that regular user cannot access Legacy/System shop."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(LEGACY_SHOP)
            
            result = await authorize_shop_access(
                user_id=CUSTOMER_ID,
                roles=[ROLE_CUSTOMER],
                x_shop_id=LEGACY_SHOP_ID
            )
            
            assert not result.authorized
            assert "system shop" in result.error_message.lower()
    
    @pytest.mark.asyncio
    async def test_staff_is_authorized_via_shop_staff_collection(self):
        """Test that staff authorized via shop_staff collection."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_A)
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result({
                "staff_id": STAFF_A_ID,
                "shop_id": SHOP_A_ID,
                "status": "active",
                "role": "employee"
            })
            
            result = await authorize_shop_access(
                user_id=STAFF_A_ID,
                roles=[ROLE_EMPLOYEE],
                x_shop_id=SHOP_A_ID,
                required_role_level="staff"
            )
            
            assert result.authorized
            assert result.user_role_in_shop == "employee"
    
    @pytest.mark.asyncio
    async def test_staff_cannot_access_other_shop(self):
        """Test that staff cannot access a shop they're not assigned to."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_B)
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result(None)  # Not in shop_staff for Shop B
            mock_db.users = MockCollection()
            mock_db.users.set_find_one_result({"id": STAFF_A_ID, "shop_id": SHOP_A_ID})  # Legacy: assigned to Shop A
            
            result = await authorize_shop_access(
                user_id=STAFF_A_ID,
                roles=[ROLE_EMPLOYEE],
                x_shop_id=SHOP_B_ID,  # Trying to access Shop B
                required_role_level="staff"
            )
            
            assert not result.authorized
    
    @pytest.mark.asyncio
    async def test_customer_authorized_via_connected_shops(self):
        """Test that customer authorized via connected_shops."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_A)
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result(None)
            mock_db.users = MockCollection()
            mock_db.users.set_find_one_result({
                "id": CUSTOMER_ID,
                "connected_shops": [SHOP_A_ID]
            })
            
            result = await authorize_shop_access(
                user_id=CUSTOMER_ID,
                roles=[ROLE_CUSTOMER],
                x_shop_id=SHOP_A_ID,
                required_role_level="any"
            )
            
            assert result.authorized
            assert result.user_role_in_shop == "customer"
    
    @pytest.mark.asyncio
    async def test_customer_cannot_access_unconnected_shop(self):
        """Test that customer cannot access a shop they're not connected to."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_B)
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result(None)
            mock_db.users = MockCollection()
            mock_db.users.set_find_one_result({
                "id": CUSTOMER_ID,
                "connected_shops": [SHOP_A_ID]  # Connected to Shop A only
            })
            
            result = await authorize_shop_access(
                user_id=CUSTOMER_ID,
                roles=[ROLE_CUSTOMER],
                x_shop_id=SHOP_B_ID,  # Trying to access Shop B
                required_role_level="any"
            )
            
            assert not result.authorized
    
    @pytest.mark.asyncio
    async def test_inactive_shop_blocked_for_non_admin(self):
        """Test that inactive shop is blocked for regular users."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(INACTIVE_SHOP)
            
            result = await authorize_shop_access(
                user_id=CUSTOMER_ID,
                roles=[ROLE_CUSTOMER],
                x_shop_id="inactive-shop-uuid"
            )
            
            assert not result.authorized
            assert "not active" in result.error_message.lower()


class TestRoleLevelRequirements:
    """Tests for different role level requirements."""
    
    @pytest.mark.asyncio
    async def test_admin_level_rejects_staff(self):
        """Test that admin-level requirement rejects staff."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_A)
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result({
                "staff_id": STAFF_A_ID,
                "shop_id": SHOP_A_ID,
                "status": "active"
            })
            
            result = await authorize_shop_access(
                user_id=STAFF_A_ID,
                roles=[ROLE_EMPLOYEE],
                x_shop_id=SHOP_A_ID,
                required_role_level="admin"  # Requires owner or super admin
            )
            
            assert not result.authorized
    
    @pytest.mark.asyncio
    async def test_admin_level_accepts_owner(self):
        """Test that admin-level requirement accepts owner."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_A)
            
            result = await authorize_shop_access(
                user_id=OWNER_A_ID,
                roles=[ROLE_SHOP_ADMIN],
                x_shop_id=SHOP_A_ID,
                required_role_level="admin"
            )
            
            assert result.authorized
            assert result.is_owner
    
    @pytest.mark.asyncio
    async def test_staff_level_rejects_customer(self):
        """Test that staff-level requirement rejects customer."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(SHOP_A)
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result(None)
            mock_db.users = MockCollection()
            mock_db.users.set_find_one_result({
                "id": CUSTOMER_ID,
                "connected_shops": [SHOP_A_ID]
            })
            
            result = await authorize_shop_access(
                user_id=CUSTOMER_ID,
                roles=[ROLE_CUSTOMER],
                x_shop_id=SHOP_A_ID,
                required_role_level="staff"  # Requires staff or higher
            )
            
            assert not result.authorized


class TestResourceValidation:
    """Tests for resource validation helpers."""
    
    @pytest.mark.asyncio
    async def test_validate_resource_in_correct_shop(self):
        """Test that resource in correct shop is returned."""
        with patch('shop_context.db') as mock_db:
            mock_collection = MockCollection()
            mock_collection.set_find_one_result({
                "id": "product-123",
                "shop_id": SHOP_A_ID,
                "name": "Test Product"
            })
            mock_db.__getitem__ = lambda self, name: mock_collection
            
            result = await validate_and_get_shop_resource(
                "products",
                "product-123",
                SHOP_A_ID
            )
            
            assert result["id"] == "product-123"
            assert result["shop_id"] == SHOP_A_ID
    
    @pytest.mark.asyncio
    async def test_validate_resource_in_wrong_shop_returns_404(self):
        """Test that resource in wrong shop returns 404 (not 403)."""
        with patch('shop_context.db') as mock_db:
            mock_collection = MockCollection()
            mock_collection.set_find_one_result(None)  # Not found with shop_id filter
            mock_db.__getitem__ = lambda self, name: mock_collection
            
            from fastapi import HTTPException
            
            with pytest.raises(HTTPException) as exc_info:
                await validate_and_get_shop_resource(
                    "products",
                    "product-123",
                    SHOP_A_ID  # But product belongs to Shop B
                )
            
            # Should be 404, not 403 (non-leaky)
            assert exc_info.value.status_code == 404
            assert "not found" in exc_info.value.detail.lower()


class TestTankValidation:
    """Tests for customer tank validation."""
    
    @pytest.mark.asyncio
    async def test_validate_tank_owned_by_customer(self):
        """Test that customer's own tank is validated."""
        with patch('shop_context.db') as mock_db:
            mock_db.user_tanks = MockCollection()
            mock_db.user_tanks.set_find_one_result({
                "id": "tank-123",
                "user_id": CUSTOMER_ID,
                "name": "My Tank"
            })
            
            result = await validate_customer_tank("tank-123", CUSTOMER_ID)
            
            assert result["id"] == "tank-123"
            assert result["user_id"] == CUSTOMER_ID
    
    @pytest.mark.asyncio
    async def test_validate_tank_owned_by_other_customer_fails(self):
        """Test that another customer's tank returns 403."""
        with patch('shop_context.db') as mock_db:
            mock_db.user_tanks = MockCollection()
            mock_db.user_tanks.set_find_one_result({
                "id": "tank-123",
                "user_id": "other-customer-id",  # Different owner
                "name": "Other's Tank"
            })
            
            from fastapi import HTTPException
            
            with pytest.raises(HTTPException) as exc_info:
                await validate_customer_tank("tank-123", CUSTOMER_ID)
            
            assert exc_info.value.status_code == 403
            assert "does not belong to you" in exc_info.value.detail.lower()
    
    @pytest.mark.asyncio
    async def test_validate_nonexistent_tank_returns_404(self):
        """Test that nonexistent tank returns 404."""
        with patch('shop_context.db') as mock_db:
            mock_db.user_tanks = MockCollection()
            mock_db.user_tanks.set_find_one_result(None)
            
            from fastapi import HTTPException
            
            with pytest.raises(HTTPException) as exc_info:
                await validate_customer_tank("nonexistent", CUSTOMER_ID)
            
            assert exc_info.value.status_code == 404


class TestShopIdManipulation:
    """Tests for shop ID manipulation prevention."""
    
    def test_verify_shop_id_not_in_body_allows_empty(self):
        """Test that empty body passes."""
        verify_shop_id_not_in_body({}, SHOP_A_ID)  # Should not raise
    
    def test_verify_shop_id_not_in_body_allows_match(self):
        """Test that matching shop_id passes when allow_match=True."""
        verify_shop_id_not_in_body(
            {"shop_id": SHOP_A_ID, "name": "Test"},
            SHOP_A_ID,
            allow_match=True
        )  # Should not raise
    
    def test_verify_shop_id_not_in_body_blocks_mismatch(self):
        """Test that mismatched shop_id is blocked."""
        from fastapi import HTTPException
        
        with pytest.raises(HTTPException) as exc_info:
            verify_shop_id_not_in_body(
                {"shop_id": SHOP_B_ID, "name": "Test"},  # Different shop
                SHOP_A_ID,
                allow_match=True
            )
        
        assert exc_info.value.status_code == 400
    
    def test_verify_shop_id_not_in_body_blocks_when_disallowed(self):
        """Test that any shop_id is blocked when allow_match=False."""
        from fastapi import HTTPException
        
        with pytest.raises(HTTPException) as exc_info:
            verify_shop_id_not_in_body(
                {"shop_id": SHOP_A_ID},  # Even matching
                SHOP_A_ID,
                allow_match=False
            )
        
        assert exc_info.value.status_code == 400


class TestHelperFunctions:
    """Tests for helper functions."""
    
    def test_add_shop_filter(self):
        """Test that add_shop_filter adds shop_id to query."""
        query = {"status": "active"}
        result = add_shop_filter(query, SHOP_A_ID)
        
        assert result["shop_id"] == SHOP_A_ID
        assert result["status"] == "active"
    
    def test_exclude_legacy_shop_filter(self):
        """Test that exclude_legacy_shop_filter returns correct filter."""
        filter_query = exclude_legacy_shop_filter()
        
        assert "$and" in filter_query
        conditions = filter_query["$and"]
        
        # Check that it excludes Legacy shop ID
        id_condition = next((c for c in conditions if "id" in c), None)
        assert id_condition is not None
        assert id_condition["id"]["$ne"] == LEGACY_SHOP_ID
        
        # Check that it excludes system shops
        system_condition = next((c for c in conditions if "is_system" in c), None)
        assert system_condition is not None


class TestLegacyShopProtection:
    """Tests specifically for Legacy/System shop protection."""
    
    def test_legacy_shop_id_constant(self):
        """Test that LEGACY_SHOP_ID is correctly defined."""
        assert LEGACY_SHOP_ID == "00000000-0000-0000-0000-000000000001"
    
    @pytest.mark.asyncio
    async def test_legacy_shop_blocked_for_customer(self):
        """Test that Legacy shop is blocked for customer."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(LEGACY_SHOP)
            
            result = await authorize_shop_access(
                user_id=CUSTOMER_ID,
                roles=[ROLE_CUSTOMER],
                x_shop_id=LEGACY_SHOP_ID
            )
            
            assert not result.authorized
    
    @pytest.mark.asyncio
    async def test_legacy_shop_blocked_for_shop_admin(self):
        """Test that Legacy shop is blocked for regular shop admin."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(LEGACY_SHOP)
            
            result = await authorize_shop_access(
                user_id=OWNER_A_ID,
                roles=[ROLE_SHOP_ADMIN],
                x_shop_id=LEGACY_SHOP_ID
            )
            
            assert not result.authorized
    
    @pytest.mark.asyncio
    async def test_legacy_shop_allowed_for_super_admin(self):
        """Test that Legacy shop is allowed for super admin."""
        with patch('shop_context.db') as mock_db:
            mock_db.shops = MockCollection()
            mock_db.shops.set_find_one_result(LEGACY_SHOP)
            
            result = await authorize_shop_access(
                user_id=SUPER_ADMIN_ID,
                roles=[ROLE_SUPER_ADMIN],
                x_shop_id=LEGACY_SHOP_ID
            )
            
            assert result.authorized


# ============== RUN TESTS ==============

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
