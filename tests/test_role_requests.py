"""
Backend tests for Role Request & Approval workflow.
Covers: shops, role_requests, notifications endpoints.
"""
import os
import time
import random
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://service-shop-11.preview.emergentagent.com').rstrip('/')
API = f"{BASE_URL}/api"
ADMIN_PHONE = "9221802706"


def _login(name: str, phone: str) -> dict:
    r = requests.post(f"{API}/auth/login", json={"name": name, "phone": phone, "city": "Thane"}, timeout=30)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    return r.json()


def _hdrs(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def admin_session():
    data = _login("Admin Test", ADMIN_PHONE)
    return {"token": data["token"], "user": data["user"]}


@pytest.fixture(scope="module")
def customer_session():
    # use a fresh random phone to avoid pre-existing roles
    phone = "9" + str(random.randint(100000000, 999999999))
    while phone == ADMIN_PHONE:
        phone = "9" + str(random.randint(100000000, 999999999))
    data = _login("TEST Customer RR", phone)
    return {"token": data["token"], "user": data["user"], "phone": phone}


@pytest.fixture(scope="module")
def customer_session_2():
    phone = "9" + str(random.randint(100000000, 999999999))
    data = _login("TEST Customer Staff", phone)
    return {"token": data["token"], "user": data["user"], "phone": phone}


# ============== SHOPS ==============
class TestShops:
    def test_get_active_shops(self, admin_session):
        r = requests.get(f"{API}/shops", timeout=20)
        assert r.status_code == 200
        body = r.json()
        assert isinstance(body, list)
        for shop in body:
            assert shop.get("status") == "active"
            assert "_id" not in shop

    def test_search_shops_too_short(self):
        r = requests.get(f"{API}/shops/search", params={"q": "a"}, timeout=20)
        assert r.status_code == 200
        assert r.json() == []

    def test_search_shops_normal(self):
        r = requests.get(f"{API}/shops/search", params={"q": "test"}, timeout=20)
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# ============== ROLE REQUESTS ==============
class TestRoleRequests:
    shop_request_id = None
    staff_request_id = None
    created_shop_id = None

    def test_create_shop_admin_request(self, customer_session):
        payload = {
            "requested_role": "shop_admin",
            "request_message": "Please approve my shop",
            "shop_details": {
                "name": f"TEST Shop {random.randint(1000, 9999)}",
                "address": "123 Test Lane",
                "city": "Thane",
                "pincode": "400601",
                "gst_number": "GST1234",
                "business_phone": "9999999999",
                "description": "Test description"
            }
        }
        r = requests.post(f"{API}/role-requests", json=payload, headers=_hdrs(customer_session["token"]), timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["requested_role"] == "shop_admin"
        assert data["status"] == "pending"
        assert data["user_id"] == customer_session["user"]["id"]
        assert "target_shop_id" in data
        TestRoleRequests.shop_request_id = data["id"]
        TestRoleRequests.created_shop_id = data["target_shop_id"]

    def test_duplicate_pending_request_rejected(self, customer_session):
        payload = {
            "requested_role": "shop_admin",
            "shop_details": {
                "name": "TEST Shop dup",
                "address": "addr",
                "business_phone": "9999999999"
            }
        }
        r = requests.post(f"{API}/role-requests", json=payload, headers=_hdrs(customer_session["token"]), timeout=30)
        assert r.status_code == 400
        assert "pending" in r.text.lower()

    def test_invalid_role_rejected(self, customer_session):
        r = requests.post(
            f"{API}/role-requests",
            json={"requested_role": "super_admin"},
            headers=_hdrs(customer_session["token"]),
            timeout=30
        )
        assert r.status_code == 400

    def test_already_has_role_rejected(self, admin_session):
        # admin already has shop_admin
        payload = {
            "requested_role": "shop_admin",
            "shop_details": {"name": "TEST", "address": "x", "business_phone": "1234567890"}
        }
        r = requests.post(f"{API}/role-requests", json=payload, headers=_hdrs(admin_session["token"]), timeout=30)
        assert r.status_code == 400
        assert "already" in r.text.lower()

    def test_get_my_requests(self, customer_session):
        r = requests.get(f"{API}/role-requests/my", headers=_hdrs(customer_session["token"]), timeout=20)
        assert r.status_code == 200
        body = r.json()
        assert isinstance(body, list)
        assert len(body) >= 1
        assert any(req["id"] == TestRoleRequests.shop_request_id for req in body)

    def test_super_admin_lists_shop_requests(self, admin_session):
        r = requests.get(f"{API}/admin/role-requests/shop", headers=_hdrs(admin_session["token"]), timeout=20)
        assert r.status_code == 200
        body = r.json()
        assert isinstance(body, list)
        assert any(req["id"] == TestRoleRequests.shop_request_id for req in body)

    def test_non_admin_cannot_list_shop_requests(self, customer_session):
        r = requests.get(f"{API}/admin/role-requests/shop", headers=_hdrs(customer_session["token"]), timeout=20)
        assert r.status_code == 403

    def test_employee_request_invalid_shop(self, customer_session_2):
        r = requests.post(
            f"{API}/role-requests",
            json={"requested_role": "employee", "target_shop_id": "non-existent-shop-id"},
            headers=_hdrs(customer_session_2["token"]),
            timeout=30
        )
        assert r.status_code == 404

    def test_employee_request_missing_shop_id(self, customer_session_2):
        r = requests.post(
            f"{API}/role-requests",
            json={"requested_role": "employee"},
            headers=_hdrs(customer_session_2["token"]),
            timeout=30
        )
        assert r.status_code == 400

    def test_super_admin_approves_shop_request(self, admin_session, customer_session):
        assert TestRoleRequests.shop_request_id, "shop request must exist"
        r = requests.patch(
            f"{API}/admin/role-requests/{TestRoleRequests.shop_request_id}",
            json={"status": "approved", "remarks": "Looks good"},
            headers=_hdrs(admin_session["token"]),
            timeout=30
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["status"] == "approved"
        assert data["reviewed_at"]

        # Verify shop is now active with owner_id
        shop_r = requests.get(f"{API}/shops/{TestRoleRequests.created_shop_id}", timeout=20)
        assert shop_r.status_code == 200
        shop = shop_r.json()
        assert shop["status"] == "active"
        assert shop["owner_id"] == customer_session["user"]["id"]

        # Verify user now has shop_admin role (via auth/me after re-login)
        relog = _login("TEST Customer RR", customer_session["phone"])
        assert "shop_admin" in relog["user"]["roles"]

    def test_cannot_review_twice(self, admin_session):
        r = requests.patch(
            f"{API}/admin/role-requests/{TestRoleRequests.shop_request_id}",
            json={"status": "rejected"},
            headers=_hdrs(admin_session["token"]),
            timeout=30
        )
        assert r.status_code == 400

    def test_create_employee_request_to_new_shop(self, customer_session_2):
        assert TestRoleRequests.created_shop_id, "shop must be created and active"
        # ensure shop is active
        time.sleep(0.5)
        r = requests.post(
            f"{API}/role-requests",
            json={
                "requested_role": "employee",
                "target_shop_id": TestRoleRequests.created_shop_id,
                "request_message": "Hire me"
            },
            headers=_hdrs(customer_session_2["token"]),
            timeout=30
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["requested_role"] == "employee"
        assert data["target_shop_id"] == TestRoleRequests.created_shop_id
        TestRoleRequests.staff_request_id = data["id"]

    def test_shop_owner_lists_staff_requests(self, customer_session):
        # re-login to get token with shop_admin role
        relog = _login("TEST Customer RR", customer_session["phone"])
        token = relog["token"]
        r = requests.get(f"{API}/shop-owner/staff-requests", headers=_hdrs(token), timeout=20)
        assert r.status_code == 200, r.text
        body = r.json()
        assert isinstance(body, list)
        assert any(req["id"] == TestRoleRequests.staff_request_id for req in body)

    def test_shop_owner_approves_staff_request(self, customer_session, customer_session_2):
        relog = _login("TEST Customer RR", customer_session["phone"])
        token = relog["token"]
        r = requests.patch(
            f"{API}/shop-owner/staff-requests/{TestRoleRequests.staff_request_id}",
            json={"status": "approved", "remarks": "Welcome"},
            headers=_hdrs(token),
            timeout=30
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "approved"

        # Verify customer_session_2 now has employee role
        relog2 = _login("TEST Customer Staff", customer_session_2["phone"])
        assert "employee" in relog2["user"]["roles"]


# ============== NOTIFICATIONS ==============
class TestNotifications:
    def test_get_notifications(self, customer_session):
        r = requests.get(f"{API}/notifications", headers=_hdrs(customer_session["token"]), timeout=20)
        assert r.status_code == 200
        body = r.json()
        assert isinstance(body, list)
        # The approval notification should be present
        types = [n.get("type") for n in body]
        assert "role_approved" in types

    def test_unread_count(self, customer_session):
        r = requests.get(f"{API}/notifications/unread-count", headers=_hdrs(customer_session["token"]), timeout=20)
        assert r.status_code == 200
        body = r.json()
        assert "count" in body
        assert isinstance(body["count"], int)
        assert body["count"] >= 1

    def test_mark_one_as_read(self, customer_session):
        r = requests.get(f"{API}/notifications", headers=_hdrs(customer_session["token"]), timeout=20)
        notifs = r.json()
        unread = [n for n in notifs if not n.get("read")]
        if not unread:
            pytest.skip("no unread to test")
        nid = unread[0]["id"]
        p = requests.patch(f"{API}/notifications/{nid}/read", headers=_hdrs(customer_session["token"]), timeout=20)
        assert p.status_code == 200
        assert p.json()["read"] is True

    def test_mark_all_read(self, customer_session):
        r = requests.post(f"{API}/notifications/mark-all-read", headers=_hdrs(customer_session["token"]), timeout=20)
        assert r.status_code == 200
        # verify count is 0
        c = requests.get(f"{API}/notifications/unread-count", headers=_hdrs(customer_session["token"]), timeout=20)
        assert c.json()["count"] == 0

    def test_notifications_require_auth(self):
        r = requests.get(f"{API}/notifications", timeout=20)
        assert r.status_code in (401, 403)
