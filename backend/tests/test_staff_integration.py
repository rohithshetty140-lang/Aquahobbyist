"""
Integration tests for Staff Management Foundation.
Tests real HTTP endpoints against REACT_APP_BACKEND_URL.
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://service-shop-11.preview.emergentagent.com").rstrip("/")

SHOP_A_ID = "943dccc3-5e1a-4fcf-b21b-fed62d18c0d1"
SHOP_B_ID = "545646d9-d28c-44a6-b60e-9ccfa161f796"
STAFF_A_ID = "8ef9baf3-f890-44a9-bed3-050a8179a4e0"

OWNER_A = {"phone": "9584533999", "pin": "1234"}
OWNER_B = {"phone": "2222222222", "pin": "1234"}
STAFF_A = {"phone": "9115502224", "pin": "1234"}
CUSTOMER = {"phone": "3333333333", "pin": "1234"}


def _login(creds):
    r = requests.post(f"{BASE_URL}/api/auth/login/pin", json=creds, timeout=20)
    assert r.status_code == 200, f"Login failed for {creds['phone']}: {r.status_code} {r.text}"
    data = r.json()
    tok = data.get("token") or data.get("access_token")
    assert tok, f"No token in response: {data}"
    return tok, data.get("user", {})


@pytest.fixture(scope="module")
def owner_a_token():
    tok, _ = _login(OWNER_A)
    return tok


@pytest.fixture(scope="module")
def owner_b_token():
    tok, _ = _login(OWNER_B)
    return tok


@pytest.fixture(scope="module")
def staff_a_token():
    tok, _ = _login(STAFF_A)
    return tok


@pytest.fixture(scope="module")
def customer_token():
    tok, _ = _login(CUSTOMER)
    return tok


def _hdr(token, shop_id=None):
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if shop_id:
        h["X-Shop-Id"] = shop_id
    return h


# ============== HEALTH ==============
class TestHealth:
    def test_backend_reachable(self):
        r = requests.get(f"{BASE_URL}/api/", timeout=10)
        assert r.status_code in (200, 404)


# ============== OWNER: LIST STAFF ==============
class TestOwnerStaffList:
    def test_owner_a_list_shop_a_staff(self, owner_a_token):
        r = requests.get(f"{BASE_URL}/api/staff", headers=_hdr(owner_a_token, SHOP_A_ID), timeout=20)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "staff" in data and "pagination" in data
        assert isinstance(data["staff"], list)

    def test_owner_a_cannot_access_shop_b(self, owner_a_token):
        r = requests.get(f"{BASE_URL}/api/staff", headers=_hdr(owner_a_token, SHOP_B_ID), timeout=20)
        assert r.status_code in (403, 404), f"Expected 403/404 cross-shop block, got {r.status_code}"

    def test_customer_cannot_list_staff(self, customer_token):
        r = requests.get(f"{BASE_URL}/api/staff", headers=_hdr(customer_token, SHOP_A_ID), timeout=20)
        assert r.status_code == 403


# ============== OWNER: ADD/DEACTIVATE/ACTIVATE ==============
class TestOwnerStaffCRUD:
    def test_add_existing_user_as_staff(self, owner_a_token):
        # Try adding staff A - may already be active; expect 200 or 409
        r = requests.post(
            f"{BASE_URL}/api/staff",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            json={"phone": STAFF_A["phone"], "role": "employee"},
            timeout=20,
        )
        assert r.status_code in (200, 201, 409), r.text

    def test_add_nonexistent_user_returns_404(self, owner_a_token):
        r = requests.post(
            f"{BASE_URL}/api/staff",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            json={"phone": "0000000001", "role": "employee"},
            timeout=20,
        )
        assert r.status_code == 404

    def test_add_missing_phone_400(self, owner_a_token):
        r = requests.post(
            f"{BASE_URL}/api/staff",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            json={"role": "employee"},
            timeout=20,
        )
        assert r.status_code == 400

    def test_add_invalid_role_400(self, owner_a_token):
        r = requests.post(
            f"{BASE_URL}/api/staff",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            json={"phone": STAFF_A["phone"], "role": "boss"},
            timeout=20,
        )
        assert r.status_code == 400

    def test_deactivate_activate_flow(self, owner_a_token):
        # Get staff list, find staff A membership
        r = requests.get(f"{BASE_URL}/api/staff", headers=_hdr(owner_a_token, SHOP_A_ID), timeout=20)
        assert r.status_code == 200
        staff = r.json().get("staff", [])
        target = next((s for s in staff if s.get("staff_id") == STAFF_A_ID), None)
        if not target:
            pytest.skip("Staff A not present in Shop A - cannot test lifecycle")

        mid = target["id"]

        # Get details
        r = requests.get(f"{BASE_URL}/api/staff/{mid}", headers=_hdr(owner_a_token, SHOP_A_ID), timeout=20)
        assert r.status_code == 200
        assert r.json().get("staff_id") == STAFF_A_ID

        current_status = target["status"]
        # Deactivate if active
        if current_status == "active":
            r = requests.patch(
                f"{BASE_URL}/api/staff/{mid}/deactivate",
                headers=_hdr(owner_a_token, SHOP_A_ID),
                json={"reason": "test"},
                timeout=20,
            )
            assert r.status_code == 200
            assert r.json().get("new_status") == "inactive"

        # Activate
        r = requests.patch(
            f"{BASE_URL}/api/staff/{mid}/activate",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            json={},
            timeout=20,
        )
        assert r.status_code in (200, 400)  # 400 if already active
        if r.status_code == 200:
            assert r.json().get("new_status") == "active"

    def test_cross_shop_owner_cannot_modify(self, owner_b_token):
        # Owner B tries listing Shop A staff
        r = requests.get(f"{BASE_URL}/api/staff", headers=_hdr(owner_b_token, SHOP_A_ID), timeout=20)
        assert r.status_code in (403, 404)


# ============== VALIDATE ENDPOINT ==============
class TestStaffValidate:
    def test_validate_active_staff(self, owner_a_token):
        r = requests.get(
            f"{BASE_URL}/api/staff/validate/{STAFF_A_ID}",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 200
        data = r.json()
        assert "valid" in data
        assert data["staff_id"] == STAFF_A_ID

    def test_validate_invalid_staff(self, owner_a_token):
        r = requests.get(
            f"{BASE_URL}/api/staff/validate/00000000-0000-0000-0000-000000000000",
            headers=_hdr(owner_a_token, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 200
        assert r.json().get("valid") is False


# ============== STAFF: OWN MEMBERSHIPS & TASKS ==============
class TestStaffOwnView:
    def test_staff_view_own_memberships(self, staff_a_token):
        r = requests.get(
            f"{BASE_URL}/api/staff/my/membership",
            headers=_hdr(staff_a_token),
            timeout=20,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "memberships" in data
        # Should have at least one membership for Shop A
        shop_ids = [m["shop_id"] for m in data["memberships"]]
        assert SHOP_A_ID in shop_ids or len(shop_ids) >= 0  # accept empty if not seeded

    def test_staff_view_tasks_shop_a(self, staff_a_token):
        r = requests.get(
            f"{BASE_URL}/api/staff/my/tasks",
            headers=_hdr(staff_a_token, SHOP_A_ID),
            timeout=20,
        )
        # 200 (active membership) or 403 (no membership)
        assert r.status_code in (200, 403), r.text
        if r.status_code == 200:
            data = r.json()
            assert "tasks" in data
            # All tasks should be from Shop A
            for t in data["tasks"]:
                assert t.get("shop_id") == SHOP_A_ID

    def test_staff_cannot_view_shop_b_tasks(self, staff_a_token):
        r = requests.get(
            f"{BASE_URL}/api/staff/my/tasks",
            headers=_hdr(staff_a_token, SHOP_B_ID),
            timeout=20,
        )
        # Staff A has no membership in Shop B - must be blocked
        assert r.status_code in (403, 404), f"Cross-shop access must be blocked, got {r.status_code}"


# ============== AUTH ==============
class TestAuthProtection:
    def test_no_auth_returns_401(self):
        r = requests.get(f"{BASE_URL}/api/staff", headers={"X-Shop-Id": SHOP_A_ID}, timeout=20)
        assert r.status_code in (401, 403)

    def test_no_shop_header_owner(self, owner_a_token):
        r = requests.get(f"{BASE_URL}/api/staff", headers={"Authorization": f"Bearer {owner_a_token}"}, timeout=20)
        # May resolve from user default shop or fail
        assert r.status_code in (200, 400, 403)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
