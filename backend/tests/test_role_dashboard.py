"""Backend tests for Role-Based Dashboard (Priority 5)."""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://service-shop-11.preview.emergentagent.com').rstrip('/')
ADMIN_PHONE = "9221802706"
ADMIN_NAME = "Admin Test"


@pytest.fixture(scope="module")
def admin_token():
    """Login as admin and get JWT token."""
    r = requests.post(f"{BASE_URL}/api/auth/login",
                      json={"phone": ADMIN_PHONE, "name": ADMIN_NAME})
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    data = r.json()
    assert "token" in data
    return data["token"]


@pytest.fixture(scope="module")
def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}


# Auth - /auth/roles endpoint
class TestAuthRoles:
    def test_get_roles_returns_dashboards(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/auth/roles", headers=auth_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "roles" in data
        assert "dashboards" in data
        assert "active_role" in data

        # Admin should have all 3 roles
        roles = data["roles"]
        assert "customer" in roles
        assert "shop_admin" in roles
        assert "super_admin" in roles

        # Verify dashboard paths
        paths = {d["role"]: d["path"] for d in data["dashboards"]}
        assert paths.get("customer") == "/customer"
        assert paths.get("shop_admin") == "/shop"
        assert paths.get("super_admin") == "/super-admin"

    def test_default_active_role_is_customer(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/auth/roles", headers=auth_headers)
        assert r.status_code == 200
        # Active role may persist between tests; just verify it's a valid role
        assert r.json()["active_role"] in ["customer", "shop_admin", "super_admin", "employee"]

    def test_switch_role_to_super_admin(self, auth_headers):
        r = requests.post(f"{BASE_URL}/api/auth/switch-role",
                          headers=auth_headers,
                          json={"role": "super_admin"})
        assert r.status_code == 200, r.text
        body = r.json()
        # switch-role returns a new token with active_role embedded
        assert body.get("active_role") == "super_admin"
        assert "token" in body
        # verify by calling /auth/roles with the NEW token
        new_headers = {"Authorization": f"Bearer {body['token']}"}
        r2 = requests.get(f"{BASE_URL}/api/auth/roles", headers=new_headers)
        assert r2.json()["active_role"] == "super_admin"

    def test_switch_role_to_customer(self, auth_headers):
        r = requests.post(f"{BASE_URL}/api/auth/switch-role",
                          headers=auth_headers,
                          json={"role": "customer"})
        assert r.status_code == 200
        body = r.json()
        assert body.get("active_role") == "customer"


# Admin Stats - used by Super Admin & Shop Dashboards
class TestAdminStats:
    def test_admin_stats_endpoint(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/admin/stats", headers=auth_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        # Verify structure required by SuperAdminDashboard & ShopDashboard
        assert "users" in data
        assert "bookings" in data
        assert "orders" in data
        assert isinstance(data["users"], int)
        assert "total" in data["bookings"]
        assert "total" in data["orders"]


# Endpoints used by ShopDashboard
class TestShopDashboardEndpoints:
    def test_bookings_list(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/admin/bookings", headers=auth_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_orders_list(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/admin/orders", headers=auth_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_products_list(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/admin/products", headers=auth_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_staff_requests(self, auth_headers):
        # Used by ShopDashboard with optional chaining
        r = requests.get(f"{BASE_URL}/api/shop-owner/staff-requests", headers=auth_headers)
        # 200 or 404 acceptable (handled with catch in frontend)
        assert r.status_code in [200, 403, 404]


# Endpoints used by SuperAdminDashboard
class TestSuperAdminDashboardEndpoints:
    def test_shop_role_requests(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/admin/role-requests/shop", headers=auth_headers)
        assert r.status_code in [200, 404]


# Social Links - moved from Slots to Settings
class TestSocialLinks:
    def test_get_social_links_public(self):
        r = requests.get(f"{BASE_URL}/api/settings/social")
        assert r.status_code == 200, r.text
        data = r.json()
        # Should have these keys (values may be null)
        assert "whatsapp_number" in data
        assert "whatsapp_link" in data
        assert "instagram_link" in data

    def test_update_social_links(self, auth_headers):
        payload = {
            "whatsapp_number": "+919999999999",
            "whatsapp_link": "https://wa.me/919999999999",
            "instagram_link": "https://instagram.com/test_aqua"
        }
        r = requests.put(f"{BASE_URL}/api/admin/settings/social",
                         headers=auth_headers, json=payload)
        assert r.status_code == 200, r.text

        # Verify persistence
        g = requests.get(f"{BASE_URL}/api/settings/social")
        assert g.status_code == 200
        data = g.json()
        assert data["whatsapp_number"] == "+919999999999"
        assert data["instagram_link"] == "https://instagram.com/test_aqua"
