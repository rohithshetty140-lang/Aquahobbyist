"""V2.0 Role-based architecture tests.
Tests roles[] array, role switcher, /auth/roles, /auth/switch-role, /admin/users, /admin/users/{id}/roles
"""
import os
import pytest
import requests
import uuid

BASE = os.environ.get("REACT_APP_BACKEND_URL", "https://service-shop-11.preview.emergentagent.com").rstrip("/")
API = f"{BASE}/api"

ADMIN_PHONE = "9221802706"
CUSTOMER_PHONE = "9876543210"


def login(phone, name="Test"):
    r = requests.post(f"{API}/auth/login", json={"name": name, "phone": phone, "city": "Thane"}, timeout=15)
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    return r.json()


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


# ----------------- LOGIN & ROLES -----------------
class TestLoginRoles:
    def test_admin_login_has_roles_array(self):
        data = login(ADMIN_PHONE, "Admin")
        user = data["user"]
        assert "roles" in user and isinstance(user["roles"], list)
        roles = user["roles"]
        assert "customer" in roles
        assert "shop_admin" in roles
        assert "super_admin" in roles
        assert user["is_admin"] is True

    def test_customer_login_only_customer_role(self):
        # use random phone to ensure not admin
        phone = "98700" + str(uuid.uuid4().int)[:5]
        data = login(phone, "Cust")
        user = data["user"]
        assert "roles" in user
        assert user["roles"] == ["customer"]
        assert user["is_admin"] is False


# ----------------- /auth/roles endpoint -----------------
class TestAuthRolesEndpoint:
    def test_admin_dashboards(self):
        token = login(ADMIN_PHONE, "Admin")["token"]
        r = requests.get(f"{API}/auth/roles", headers=auth_headers(token), timeout=15)
        assert r.status_code == 200
        body = r.json()
        assert "roles" in body and "active_role" in body and "dashboards" in body
        roles_set = set(body["dashboards"][i]["role"] for i in range(len(body["dashboards"])))
        assert "customer" in roles_set
        assert "shop_admin" in roles_set
        assert "super_admin" in roles_set
        # active_role default is super_admin for admin
        assert body["active_role"] == "super_admin"

    def test_customer_dashboards(self):
        phone = "98701" + str(uuid.uuid4().int)[:5]
        token = login(phone, "Cust")["token"]
        r = requests.get(f"{API}/auth/roles", headers=auth_headers(token), timeout=15)
        assert r.status_code == 200
        body = r.json()
        assert body["roles"] == ["customer"]
        assert body["active_role"] == "customer"
        assert len(body["dashboards"]) == 1
        assert body["dashboards"][0]["role"] == "customer"


# ----------------- /auth/switch-role -----------------
class TestSwitchRole:
    def test_admin_can_switch_to_customer(self):
        token = login(ADMIN_PHONE, "Admin")["token"]
        r = requests.post(f"{API}/auth/switch-role", json={"role": "customer"},
                          headers=auth_headers(token), timeout=15)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["active_role"] == "customer"
        assert "token" in body and body["token"] != token

    def test_admin_can_switch_to_shop_admin(self):
        token = login(ADMIN_PHONE, "Admin")["token"]
        r = requests.post(f"{API}/auth/switch-role", json={"role": "shop_admin"},
                          headers=auth_headers(token), timeout=15)
        assert r.status_code == 200
        assert r.json()["active_role"] == "shop_admin"

    def test_customer_cannot_switch_to_admin(self):
        phone = "98702" + str(uuid.uuid4().int)[:5]
        token = login(phone, "Cust")["token"]
        r = requests.post(f"{API}/auth/switch-role", json={"role": "super_admin"},
                          headers=auth_headers(token), timeout=15)
        assert r.status_code == 403, r.text

    def test_customer_cannot_switch_to_shop_admin(self):
        phone = "98703" + str(uuid.uuid4().int)[:5]
        token = login(phone, "Cust")["token"]
        r = requests.post(f"{API}/auth/switch-role", json={"role": "shop_admin"},
                          headers=auth_headers(token), timeout=15)
        assert r.status_code == 403


# ----------------- /admin/users -----------------
class TestAdminUsers:
    def test_admin_can_list_users(self):
        token = login(ADMIN_PHONE, "Admin")["token"]
        r = requests.get(f"{API}/admin/users", headers=auth_headers(token), timeout=15)
        assert r.status_code == 200
        users = r.json()
        assert isinstance(users, list)
        assert len(users) > 0
        # ensure all users have roles
        for u in users:
            assert "roles" in u
            assert isinstance(u["roles"], list)

    def test_customer_cannot_list_users(self):
        phone = "98704" + str(uuid.uuid4().int)[:5]
        token = login(phone, "Cust")["token"]
        r = requests.get(f"{API}/admin/users", headers=auth_headers(token), timeout=15)
        assert r.status_code == 403


# ----------------- PATCH roles -----------------
class TestRoleAssignment:
    def test_super_admin_can_assign_employee_role(self):
        # Create a customer
        phone = "98705" + str(uuid.uuid4().int)[:5]
        cust = login(phone, "Target")
        target_user_id = cust["user"]["id"]

        # Admin assigns employee role
        admin_token = login(ADMIN_PHONE, "Admin")["token"]
        r = requests.patch(
            f"{API}/admin/users/{target_user_id}/roles",
            json={"roles": ["customer", "employee"]},
            headers=auth_headers(admin_token), timeout=15
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert "employee" in body["roles"]
        assert "customer" in body["roles"]

        # Verify via GET admin/users
        r2 = requests.get(f"{API}/admin/users", headers=auth_headers(admin_token), timeout=15)
        target = next((u for u in r2.json() if u["id"] == target_user_id), None)
        assert target is not None
        assert "employee" in target["roles"]

    def test_customer_role_always_added(self):
        phone = "98706" + str(uuid.uuid4().int)[:5]
        cust = login(phone, "T2")
        target_user_id = cust["user"]["id"]
        admin_token = login(ADMIN_PHONE, "Admin")["token"]
        # Try sending only employee
        r = requests.patch(
            f"{API}/admin/users/{target_user_id}/roles",
            json={"roles": ["employee"]},
            headers=auth_headers(admin_token), timeout=15
        )
        assert r.status_code == 200
        body = r.json()
        assert "customer" in body["roles"]

    def test_invalid_role_rejected(self):
        phone = "98707" + str(uuid.uuid4().int)[:5]
        cust = login(phone, "T3")
        target_user_id = cust["user"]["id"]
        admin_token = login(ADMIN_PHONE, "Admin")["token"]
        r = requests.patch(
            f"{API}/admin/users/{target_user_id}/roles",
            json={"roles": ["customer", "hacker"]},
            headers=auth_headers(admin_token), timeout=15
        )
        assert r.status_code == 400

    def test_non_super_admin_cannot_assign_roles(self):
        # Customer should not be able to assign roles
        phone = "98708" + str(uuid.uuid4().int)[:5]
        cust = login(phone, "T4")
        cust_token = cust["token"]
        target_id = cust["user"]["id"]
        r = requests.patch(
            f"{API}/admin/users/{target_id}/roles",
            json={"roles": ["customer", "employee"]},
            headers=auth_headers(cust_token), timeout=15
        )
        assert r.status_code == 403


# ----------------- /auth/me reflects active_role -----------------
class TestAuthMe:
    def test_me_returns_roles_and_active_role(self):
        token = login(ADMIN_PHONE, "Admin")["token"]
        r = requests.get(f"{API}/auth/me", headers=auth_headers(token), timeout=15)
        assert r.status_code == 200
        u = r.json()
        assert "roles" in u
        assert "active_role" in u
        assert u["active_role"] == "super_admin"

    def test_me_after_switch_role(self):
        token = login(ADMIN_PHONE, "Admin")["token"]
        sw = requests.post(f"{API}/auth/switch-role", json={"role": "customer"},
                           headers=auth_headers(token), timeout=15).json()
        new_token = sw["token"]
        r = requests.get(f"{API}/auth/me", headers=auth_headers(new_token), timeout=15)
        assert r.status_code == 200
        assert r.json()["active_role"] == "customer"
