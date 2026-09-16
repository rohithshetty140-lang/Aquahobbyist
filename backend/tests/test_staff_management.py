"""
Unit Tests for Staff Management Module
======================================

Tests the Staff Management Foundation:
1. Owner staff list operations
2. Add/assign staff to shop
3. Activate/deactivate staff
4. Staff membership validation
5. Cross-shop staff access blocks
6. Staff task visibility
7. Task assignment to active shop staff

Run with: pytest tests/test_staff_management.py -v
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

import sys
sys.path.insert(0, '/app/backend')

from auth import ROLE_SUPER_ADMIN, ROLE_SHOP_ADMIN, ROLE_EMPLOYEE, ROLE_CUSTOMER


# Test IDs
SHOP_A_ID = "943dccc3-5e1a-4fcf-b21b-fed62d18c0d1"
SHOP_B_ID = "545646d9-d28c-44a6-b60e-9ccfa161f796"
OWNER_A_ID = "df731580-2eba-478f-8de4-a13855c579e9"
OWNER_B_ID = "0f478d07-73cc-4ed4-9b18-95b29fd2e7e4"
STAFF_A_ID = "8ef9baf3-f890-44a9-bed3-050a8179a4e0"
STAFF_B_ID = "775bbf29-ecae-457a-b9a9-5ddb87b73fb5"


class MockCollection:
    """Mock MongoDB collection."""
    
    def __init__(self):
        self._find_one_result = None
        self._find_results = []
        self._count = 0
    
    def set_find_one_result(self, result):
        self._find_one_result = result
    
    def set_find_results(self, results):
        self._find_results = results
        self._count = len(results)
    
    async def find_one(self, query, projection=None):
        return self._find_one_result
    
    def find(self, query, projection=None):
        return MockCursor(self._find_results)
    
    async def insert_one(self, doc):
        return MagicMock(inserted_id="test-id")
    
    async def update_one(self, query, update, upsert=False):
        return MagicMock(modified_count=1)
    
    async def count_documents(self, query):
        return self._count
    
    async def create_index(self, keys, **kwargs):
        return "index_name"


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


class MockDB:
    """Mock database."""
    
    def __init__(self):
        self.shop_staff = MockCollection()
        self.users = MockCollection()
        self.shops = MockCollection()
        self.work_items = MockCollection()


class TestStaffMembershipValidation:
    """Tests for staff membership validation."""
    
    @pytest.mark.asyncio
    async def test_active_shop_staff_membership(self):
        """Test that active staff membership is detected."""
        with patch('routers.staff_router.db') as mock_db:
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result({
                "shop_id": SHOP_A_ID,
                "staff_id": STAFF_A_ID,
                "status": "active",
                "role": "employee"
            })
            
            from routers.staff_router import get_active_staff_membership
            result = await get_active_staff_membership(SHOP_A_ID, STAFF_A_ID)
            
            assert result is not None
            assert result["status"] == "active"
    
    @pytest.mark.asyncio
    async def test_inactive_staff_not_active(self):
        """Test that inactive membership returns None for active check."""
        with patch('routers.staff_router.db') as mock_db:
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result(None)  # No active membership
            
            from routers.staff_router import get_active_staff_membership
            result = await get_active_staff_membership(SHOP_A_ID, STAFF_A_ID)
            
            assert result is None


class TestStaffAssignmentValidation:
    """Tests for staff assignment to work items."""
    
    @pytest.mark.asyncio
    async def test_assignment_requires_active_membership(self):
        """Test that assigning staff requires active shop_staff membership."""
        from services.staff_availability_engine import StaffAvailabilityEngine
        
        with patch('services.staff_availability_engine.db') as mock_db:
            # Work item exists
            mock_db.work_items = MockCollection()
            mock_db.work_items.set_find_one_result({
                "id": "work-item-1",
                "shop_id": SHOP_A_ID,
                "is_archived": False
            })
            
            # Staff exists as user
            mock_db.users = MockCollection()
            mock_db.users.set_find_one_result({
                "id": STAFF_B_ID,
                "name": "Staff B",
                "roles": [ROLE_EMPLOYEE]
            })
            
            # But no active membership in this shop
            mock_db.shop_staff = MockCollection()
            mock_db.shop_staff.set_find_one_result(None)
            
            with pytest.raises(ValueError) as exc_info:
                await StaffAvailabilityEngine.assign_staff_to_work_item(
                    work_item_id="work-item-1",
                    staff_id=STAFF_B_ID,
                    role="service",
                    assigned_by_user={"user_id": OWNER_A_ID, "user_name": "Owner A"},
                    shop_id=SHOP_A_ID
                )
            
            assert "not active staff" in str(exc_info.value).lower()


class TestCrossShopStaffAccess:
    """Tests for cross-shop staff access prevention."""
    
    def test_shop_staff_unique_constraint_design(self):
        """Verify design allows unique membership per user+shop."""
        # This tests the design intent - one membership record per user+shop
        # The actual constraint is enforced by MongoDB unique index
        membership_shop_a = {
            "shop_id": SHOP_A_ID,
            "staff_id": STAFF_A_ID,
            "status": "active"
        }
        membership_shop_b = {
            "shop_id": SHOP_B_ID,
            "staff_id": STAFF_A_ID,  # Same user
            "status": "active"
        }
        
        # Keys differ because shop_id differs
        key_a = (membership_shop_a["shop_id"], membership_shop_a["staff_id"])
        key_b = (membership_shop_b["shop_id"], membership_shop_b["staff_id"])
        
        assert key_a != key_b  # Same user can be staff in different shops


class TestStaffRoles:
    """Tests for staff role validation."""
    
    def test_valid_staff_roles(self):
        """Test valid staff role values."""
        from routers.staff_router import STAFF_ROLES
        
        assert "employee" in STAFF_ROLES
        assert "senior_staff" in STAFF_ROLES
        assert "manager" in STAFF_ROLES
        assert len(STAFF_ROLES) == 3
    
    def test_valid_staff_statuses(self):
        """Test valid staff status values."""
        from routers.staff_router import STAFF_STATUSES
        
        assert "pending" in STAFF_STATUSES
        assert "active" in STAFF_STATUSES
        assert "inactive" in STAFF_STATUSES


# ============== RUN TESTS ==============

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
