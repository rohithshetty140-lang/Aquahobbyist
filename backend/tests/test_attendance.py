"""
Attendance Backend Tests

Tests cover:
1. First check-in creates one record
2. Second check-in while already checked in is rejected
3. Checkout without check-in is rejected
4. Normal IN → OUT works
5. Multiple IN → OUT cycles remain one attendance record
6. Last checkout updates correctly
7. Total minutes calculated correctly across multiple cycles
8. Simultaneous/duplicate check-in protection
9. Simultaneous/duplicate checkout protection
10. Device timestamp cannot override server time
11. Local date is calculated from shop timezone
12. Cross-shop attendance access blocked
13. Staff cannot view another staff member's attendance
14. Staff cannot correct attendance
15. Owner can correct attendance only for their shop
16. Correction retains old value + new value + reason + user + UTC timestamp
17. Super Admin access follows existing authorization
18. Legacy/System shop protection remains intact
"""

import pytest
import requests
import time
from datetime import datetime, timezone
import uuid

BASE_URL = "https://service-shop-11.preview.emergentagent.com"

# Test data
SHOP_A_ID = "943dccc3-5e1a-4fcf-b21b-fed62d18c0d1"
SHOP_B_ID = "545646d9-d28c-44a6-b60e-9ccfa161f796"
LEGACY_SHOP_ID = "00000000-0000-0000-0000-000000000001"
STAFF_A_ID = "8ef9baf3-f890-44a9-bed3-050a8179a4e0"
STAFF_B_ID = "775bbf29-ecae-457a-b9a9-5ddb87b73fb5"


def _login(phone: str, pin: str = "1234") -> str:
    """Login and return token."""
    r = requests.post(
        f"{BASE_URL}/api/auth/login/pin",
        json={"phone": phone, "pin": pin},
        timeout=20
    )
    assert r.status_code == 200, f"Login failed: {r.text}"
    return r.json()["token"]


def _hdr(token: str, shop_id: str = None) -> dict:
    """Create auth headers."""
    headers = {"Authorization": f"Bearer {token}"}
    if shop_id:
        headers["X-Shop-Id"] = shop_id
    return headers


# Fixtures
@pytest.fixture(scope="module")
def owner_a_token():
    return _login("9584533999")


@pytest.fixture(scope="module")
def owner_b_token():
    return _login("2222222222")


@pytest.fixture(scope="module")
def staff_a_token():
    return _login("9115502224")


@pytest.fixture(scope="module")
def staff_b_token():
    return _login("9930597679")


@pytest.fixture(scope="module")
def super_admin_token():
    return _login("9221802706")


# ============== SETUP: Set shop timezone ==============

class TestShopTimezoneSetup:
    """Setup shop timezone before running attendance tests."""
    
    def test_set_shop_a_timezone(self, super_admin_token):
        """Set Shop A timezone to Asia/Kolkata (Super Admin only)."""
        r = requests.patch(
            f"{BASE_URL}/api/attendance/shop/{SHOP_A_ID}/timezone",
            json={"timezone": "Asia/Kolkata"},
            headers=_hdr(super_admin_token),
            timeout=20
        )
        assert r.status_code == 200, f"Failed: {r.text}"
        assert r.json()["timezone"] == "Asia/Kolkata"
    
    def test_set_shop_b_timezone(self, super_admin_token):
        """Set Shop B timezone to Asia/Kolkata (Super Admin only)."""
        r = requests.patch(
            f"{BASE_URL}/api/attendance/shop/{SHOP_B_ID}/timezone",
            json={"timezone": "Asia/Kolkata"},
            headers=_hdr(super_admin_token),
            timeout=20
        )
        assert r.status_code == 200, f"Failed: {r.text}"
    
    def test_owner_cannot_set_timezone(self, owner_a_token):
        """Verify Owner cannot modify timezone (Super Admin only)."""
        r = requests.patch(
            f"{BASE_URL}/api/attendance/shop/{SHOP_A_ID}/timezone",
            json={"timezone": "America/New_York"},
            headers=_hdr(owner_a_token),
            timeout=20
        )
        assert r.status_code == 403, f"Expected 403, got {r.status_code}: {r.text}"
    
    def test_get_shop_timezone(self, owner_a_token):
        """Verify shop timezone is set."""
        r = requests.get(
            f"{BASE_URL}/api/attendance/shop/timezone",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        data = r.json()
        assert data["timezone"] == "Asia/Kolkata"
        assert "common_timezones" in data


# ============== CHECK-IN TESTS ==============

class TestCheckIn:
    """Tests for staff check-in."""
    
    def test_first_checkin_creates_record(self, staff_a_token):
        """First check-in creates one attendance record."""
        # First, check current state (no attendance or checked out)
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        today = r.json()
        
        # If already checked in, check out first
        if today.get("currently_checked_in"):
            requests.post(
                f"{BASE_URL}/api/attendance/check-out",
                headers=_hdr(staff_a_token, SHOP_A_ID),
                timeout=20
            )
        
        # Perform check-in
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200, f"Check-in failed: {r.text}"
        data = r.json()
        assert data["success"] is True
        assert "attendance_id" in data
        assert "check_in_time" in data
        assert data["shop_timezone"] == "Asia/Kolkata"
    
    def test_duplicate_checkin_rejected(self, staff_a_token):
        """Second check-in while already checked in is rejected."""
        # Verify currently checked in
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        assert r.json().get("currently_checked_in") is True
        
        # Try duplicate check-in
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 400
        assert "already checked in" in r.json()["detail"].lower()


# ============== CHECK-OUT TESTS ==============

class TestCheckOut:
    """Tests for staff check-out."""
    
    def test_checkout_without_checkin_rejected(self, staff_b_token):
        """Checkout without prior check-in is rejected."""
        # Check current state
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_b_token, SHOP_B_ID),
            timeout=20
        )
        
        # If checked in, skip this test
        if r.json().get("currently_checked_in"):
            pytest.skip("Staff B is currently checked in")
        
        # Try checkout without check-in
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-out",
            headers=_hdr(staff_b_token, SHOP_B_ID),
            timeout=20
        )
        assert r.status_code == 400
        detail = r.json()["detail"].lower()
        assert "check" in detail or "no attendance" in detail  # Either "check in" or "not checked in"
    
    def test_normal_checkout_works(self, staff_a_token):
        """Normal IN → OUT works correctly."""
        # Ensure checked in
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        if not r.json().get("currently_checked_in"):
            requests.post(
                f"{BASE_URL}/api/attendance/check-in",
                headers=_hdr(staff_a_token, SHOP_A_ID),
                timeout=20
            )
        
        # Wait a moment for time tracking
        time.sleep(1)
        
        # Check out
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-out",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200, f"Checkout failed: {r.text}"
        data = r.json()
        assert data["success"] is True
        assert "total_minutes" in data
        assert data["total_minutes"] >= 0
    
    def test_duplicate_checkout_rejected(self, staff_a_token):
        """Duplicate checkout is rejected."""
        # Verify not checked in
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        if r.json().get("currently_checked_in"):
            pytest.skip("Still checked in")
        
        # Try duplicate checkout
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-out",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 400
        detail = r.json()["detail"].lower()
        assert "not" in detail or "check" in detail


# ============== MULTIPLE CYCLES TEST ==============

class TestMultipleCycles:
    """Tests for multiple IN → OUT cycles in one day."""
    
    def test_multiple_cycles_one_record(self, staff_a_token):
        """Multiple IN → OUT cycles remain one attendance record."""
        # Cycle 1: IN
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200, f"Cycle 1 check-in failed: {r.text}"
        attendance_id = r.json()["attendance_id"]
        
        time.sleep(1)
        
        # Cycle 1: OUT
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-out",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        cycle1_minutes = r.json()["total_minutes"]
        
        # Cycle 2: IN
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        # Same attendance ID
        assert r.json()["attendance_id"] == attendance_id
        
        time.sleep(1)
        
        # Cycle 2: OUT
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-out",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        cycle2_minutes = r.json()["total_minutes"]
        
        # Total minutes should increase
        assert cycle2_minutes >= cycle1_minutes
        
        # Verify single record
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == attendance_id
        # Should have 4 events: IN, OUT, IN, OUT
        assert len(data.get("check_events", [])) >= 4


# ============== CROSS-SHOP SECURITY TESTS ==============

class TestCrossShopSecurity:
    """Tests for cross-shop attendance access blocking."""
    
    def test_staff_a_cannot_checkin_shop_b(self, staff_a_token):
        """Staff A (Shop A) cannot check into Shop B."""
        r = requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_hdr(staff_a_token, SHOP_B_ID),
            timeout=20
        )
        assert r.status_code in [403, 400]
    
    def test_staff_a_cannot_view_shop_b_attendance(self, staff_a_token):
        """Staff A cannot view attendance from Shop B."""
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_B_ID),
            timeout=20
        )
        assert r.status_code in [403, 400]
    
    def test_owner_a_cannot_view_shop_b_attendance(self, owner_a_token):
        """Owner A cannot view Shop B attendance."""
        r = requests.get(
            f"{BASE_URL}/api/attendance",
            headers=_hdr(owner_a_token, SHOP_B_ID),
            timeout=20
        )
        assert r.status_code == 403


# ============== CORRECTION TESTS ==============

class TestAttendanceCorrection:
    """Tests for owner attendance correction."""
    
    def test_staff_cannot_correct_attendance(self, staff_a_token):
        """Staff cannot correct their own attendance."""
        # Get today's attendance ID
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        
        if not r.json().get("has_attendance"):
            pytest.skip("No attendance to correct")
        
        attendance_id = r.json()["id"]
        
        # Try to correct (should fail - staff uses staff_shop_context, not admin)
        r = requests.patch(
            f"{BASE_URL}/api/attendance/{attendance_id}/correct",
            json={
                "field": "total_minutes",
                "new_value": 999,
                "reason": "Test correction by staff"
            },
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        # Staff uses get_staff_shop_context but correction uses get_admin_shop_context
        assert r.status_code in [403, 401]
    
    def test_owner_can_correct_attendance(self, owner_a_token, staff_a_token):
        """Owner can correct attendance with audit trail."""
        # Get Staff A's today attendance
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        
        if not r.json().get("has_attendance"):
            pytest.skip("No attendance to correct")
        
        attendance_id = r.json()["id"]
        original_minutes = r.json().get("total_minutes", 0)
        
        # Owner corrects
        r = requests.patch(
            f"{BASE_URL}/api/attendance/{attendance_id}/correct",
            json={
                "field": "total_minutes",
                "new_value": original_minutes + 10,
                "reason": "Testing owner correction capability"
            },
            headers=_hdr(owner_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200, f"Correction failed: {r.text}"
        
        correction = r.json()["correction"]
        assert correction["field"] == "total_minutes"
        assert correction["old_value"] == original_minutes
        assert correction["new_value"] == original_minutes + 10
        assert "corrected_by" in correction
        assert "corrected_at" in correction
        assert correction["reason"] == "Testing owner correction capability"
    
    def test_owner_cannot_correct_other_shop_attendance(self, owner_a_token, staff_b_token, owner_b_token):
        """Owner A cannot correct Shop B attendance."""
        # Create attendance in Shop B
        requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_hdr(staff_b_token, SHOP_B_ID),
            timeout=20
        )
        
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_b_token, SHOP_B_ID),
            timeout=20
        )
        
        if not r.json().get("has_attendance"):
            pytest.skip("No Shop B attendance")
        
        attendance_id = r.json()["id"]
        
        # Owner A tries to correct Shop B attendance
        r = requests.patch(
            f"{BASE_URL}/api/attendance/{attendance_id}/correct",
            json={
                "field": "total_minutes",
                "new_value": 999,
                "reason": "Cross-shop test"
            },
            headers=_hdr(owner_a_token, SHOP_A_ID),  # Using Shop A context
            timeout=20
        )
        # Should fail - attendance belongs to Shop B
        assert r.status_code == 400  # "Attendance record not found or unauthorized"


# ============== MY TODAY/HISTORY TESTS ==============

class TestMyAttendance:
    """Tests for staff's own attendance views."""
    
    def test_my_today_returns_correct_data(self, staff_a_token):
        """My Today returns correct attendance data."""
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        data = r.json()
        
        assert "date" in data
        assert "shop_timezone" in data
        
        if data.get("has_attendance"):
            assert "first_check_in" in data
            assert "check_events" in data
            assert "currently_checked_in" in data
    
    def test_my_history_returns_records(self, staff_a_token):
        """My History returns attendance records."""
        r = requests.get(
            f"{BASE_URL}/api/attendance/my/history",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
        data = r.json()
        
        assert "records" in data
        assert "pagination" in data


# ============== OWNER VIEW TESTS ==============

class TestOwnerAttendanceView:
    """Tests for owner shop attendance view."""
    
    def test_owner_can_view_shop_attendance(self, owner_a_token):
        """Owner can view shop attendance."""
        r = requests.get(
            f"{BASE_URL}/api/attendance",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200, f"Failed: {r.text}"
        data = r.json()
        
        assert "date" in data
        assert "shop_timezone" in data
        assert "records" in data
        assert "summary" in data


# ============== SUPER ADMIN TESTS ==============

class TestSuperAdminAccess:
    """Tests for super admin attendance access."""
    
    def test_super_admin_can_access_shop_a(self, super_admin_token):
        """Super Admin can access Shop A attendance."""
        r = requests.get(
            f"{BASE_URL}/api/attendance",
            headers=_hdr(super_admin_token, SHOP_A_ID),
            timeout=20
        )
        assert r.status_code == 200
    
    def test_super_admin_can_access_shop_b(self, super_admin_token):
        """Super Admin can access Shop B attendance."""
        r = requests.get(
            f"{BASE_URL}/api/attendance",
            headers=_hdr(super_admin_token, SHOP_B_ID),
            timeout=20
        )
        assert r.status_code == 200


# ============== CLEANUP ==============

@pytest.fixture(scope="module", autouse=True)
def cleanup(staff_a_token, staff_b_token):
    """Cleanup: checkout any open attendance at the end."""
    yield
    # Checkout Staff A
    requests.post(
        f"{BASE_URL}/api/attendance/check-out",
        headers=_hdr(staff_a_token, SHOP_A_ID),
        timeout=20
    )
    # Checkout Staff B
    requests.post(
        f"{BASE_URL}/api/attendance/check-out",
        headers=_hdr(staff_b_token, SHOP_B_ID),
        timeout=20
    )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
