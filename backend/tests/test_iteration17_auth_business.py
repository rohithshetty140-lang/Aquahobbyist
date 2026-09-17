"""Iteration 17 regression: PIN auth hardening + business hub + categories/products."""
import os
import uuid

import pytest
import requests


BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")

SHOP_A_ID = "943dccc3-5e1a-4fcf-b21b-fed62d18c0d1"
SHOP_B_ID = "545646d9-d28c-44a6-b60e-9ccfa161f796"

OWNER_A = {"phone": "9584533999", "pin": "1234"}
OWNER_B = {"phone": "2222222222", "pin": "1234"}
STAFF_A = {"phone": "9115502224", "pin": "1234"}
CUSTOMER = {"phone": "3333333333", "pin": "1234"}
SUPER_ADMIN = {"phone": "9221802706", "pin": "1595"}

QA_PHONE = "7000091703"
QA_NAME = "QA Freshwater Hobbyist"
QA_PIN = "2468"
QA_NEW_PIN = "7531"
QA_COLOUR = "  Sky Blue  "
QA_MOTHER = "  Meera  "

QA_RESET_PHONE = "7000091704"
QA_RESET_NAME = "QA Reset Freshwater"
QA_RESET_PIN = "8642"
QA_RESET_NEW_PIN = "9753"
QA_RESET_COLOUR = "Aqua"
QA_RESET_MOTHER = "Latha"


def _assert_base_url():
    if not BASE_URL:
        pytest.skip("REACT_APP_BACKEND_URL is not set")


def _headers(token: str, shop_id: str | None = None):
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if shop_id:
        h["X-Shop-Id"] = shop_id
    return h


def _login(creds: dict):
    _assert_base_url()
    r = requests.post(f"{BASE_URL}/api/auth/login/pin", json=creds, timeout=25)
    assert r.status_code == 200, f"Login failed for {creds['phone']}: {r.status_code} {r.text}"
    payload = r.json()
    token = payload.get("token") or payload.get("access_token")
    assert token
    return payload, token


# --- Core auth fixtures ---
@pytest.fixture(scope="module")
def owner_a_token():
    return _login(OWNER_A)[1]


@pytest.fixture(scope="module")
def owner_b_token():
    return _login(OWNER_B)[1]


@pytest.fixture(scope="module")
def staff_a_token():
    return _login(STAFF_A)[1]


@pytest.fixture(scope="module")
def customer_token():
    return _login(CUSTOMER)[1]


@pytest.fixture(scope="module")
def super_admin_token():
    payload, token = _login(SUPER_ADMIN)
    assert payload.get("user", {}).get("phone") == SUPER_ADMIN["phone"]
    return token


# --- PIN auth validation + lockout behavior ---
class TestPinAuthValidationAndLockouts:
    def test_old_login_endpoint_returns_410(self):
        _assert_base_url()
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"phone": "9999999999", "name": "x"}, timeout=20)
        assert r.status_code == 410

    def test_reset_pin_without_both_answers_rejected_422(self):
        _assert_base_url()
        r = requests.post(f"{BASE_URL}/api/auth/reset-pin", json={"phone": QA_PHONE, "new_pin": "5555"}, timeout=20)
        assert r.status_code == 422

    def test_check_phone_no_sensitive_leak(self):
        _assert_base_url()
        for phone in (SUPER_ADMIN["phone"], QA_PHONE):
            r = requests.get(f"{BASE_URL}/api/auth/check-phone/{phone}", timeout=20)
            assert r.status_code == 200, r.text
            body = r.json()
            assert set(body.keys()) == {"registered", "has_pin"}
            assert "name" not in body and "pin_hash" not in body and "recovery_hashes" not in body

    def test_register_success_no_role_escalation(self):
        _assert_base_url()
        payload = {
            "phone": QA_PHONE,
            "name": QA_NAME,
            "pin": QA_PIN,
            "favourite_colour": QA_COLOUR,
            "mother_name": QA_MOTHER,
        }
        r = requests.post(f"{BASE_URL}/api/auth/register", json=payload, timeout=30)
        if r.status_code == 409:
            existing = requests.post(f"{BASE_URL}/api/auth/login/pin", json={"phone": QA_PHONE, "pin": QA_PIN}, timeout=20)
            if existing.status_code == 423:
                pytest.skip("QA register user already exists but is currently lockout-protected")
            assert existing.status_code == 200, existing.text
            body = existing.json()
        else:
            assert r.status_code == 200, r.text
            body = r.json()
        assert body["user"]["name"] == QA_NAME
        assert body["user"]["phone"] == QA_PHONE
        assert "Rohit" not in body["user"]["name"]
        assert "super_admin" not in body["user"].get("roles", [])
        assert "shop_admin" not in body["user"].get("roles", [])

    def test_duplicate_registration_rejected_409(self):
        _assert_base_url()
        payload = {
            "phone": QA_PHONE,
            "name": QA_NAME,
            "pin": QA_PIN,
            "favourite_colour": QA_COLOUR,
            "mother_name": QA_MOTHER,
        }
        r = requests.post(f"{BASE_URL}/api/auth/register", json=payload, timeout=20)
        assert r.status_code == 409

    def test_register_whitespace_name_rejected(self):
        _assert_base_url()
        phone = f"70{uuid.uuid4().int % 10**8:08d}"
        payload = {
            "phone": phone,
            "name": "   ",
            "pin": "3333",
            "favourite_colour": "Blue",
            "mother_name": "Meera",
        }
        r = requests.post(f"{BASE_URL}/api/auth/register", json=payload, timeout=20)
        assert r.status_code == 422

    def test_wrong_pin_then_lockout_after_fourth_attempt(self):
        _assert_base_url()
        pre = requests.post(f"{BASE_URL}/api/auth/login/pin", json={"phone": QA_PHONE, "pin": "9999"}, timeout=20)
        if pre.status_code == 423:
            pytest.skip("QA lockout user already locked from prior run")
        assert pre.status_code == 401
        for attempt in range(1, 4):
            r = requests.post(f"{BASE_URL}/api/auth/login/pin", json={"phone": QA_PHONE, "pin": "0000"}, timeout=20)
            if attempt < 3:
                assert r.status_code == 401, f"Attempt {attempt}: {r.status_code} {r.text}"
            else:
                assert r.status_code == 423, f"Attempt {attempt}: {r.status_code} {r.text}"

        blocked = requests.post(f"{BASE_URL}/api/auth/login/pin", json={"phone": QA_PHONE, "pin": QA_PIN}, timeout=20)
        assert blocked.status_code == 423

    def test_wrong_recovery_answers_lock_after_fourth_attempt(self):
        _assert_base_url()
        pre = requests.post(
            f"{BASE_URL}/api/auth/reset-pin",
            json={"phone": QA_PHONE, "new_pin": QA_NEW_PIN, "favourite_colour": "bad", "mother_name": "bad"},
            timeout=20,
        )
        if pre.status_code == 423:
            pytest.skip("QA recovery user already locked from prior run")
        assert pre.status_code == 400
        for attempt in range(1, 4):
            r = requests.post(
                f"{BASE_URL}/api/auth/reset-pin",
                json={"phone": QA_PHONE, "new_pin": QA_NEW_PIN, "favourite_colour": "wrong", "mother_name": "wrong"},
                timeout=20,
            )
            if attempt < 3:
                assert r.status_code == 400, f"Attempt {attempt}: {r.status_code} {r.text}"
            else:
                assert r.status_code == 423, f"Attempt {attempt}: {r.status_code} {r.text}"


# --- Session invalidation and reset lifecycle ---
class TestPinResetSessionVersioning:
    def test_can_reset_with_normalized_answers_after_lock_window(self):
        _assert_base_url()
        check = requests.get(f"{BASE_URL}/api/auth/check-phone/{QA_RESET_PHONE}", timeout=20)
        assert check.status_code == 200
        if not check.json().get("registered"):
            reg = requests.post(
                f"{BASE_URL}/api/auth/register",
                json={
                    "phone": QA_RESET_PHONE,
                    "name": QA_RESET_NAME,
                    "pin": QA_RESET_PIN,
                    "favourite_colour": QA_RESET_COLOUR,
                    "mother_name": QA_RESET_MOTHER,
                },
                timeout=25,
            )
            assert reg.status_code == 200, reg.text

        probe = requests.post(f"{BASE_URL}/api/auth/login/pin", json={"phone": QA_RESET_PHONE, "pin": QA_RESET_PIN}, timeout=20)
        current_pin = QA_RESET_PIN
        next_pin = QA_RESET_NEW_PIN
        if probe.status_code == 401:
            probe = requests.post(f"{BASE_URL}/api/auth/login/pin", json={"phone": QA_RESET_PHONE, "pin": QA_RESET_NEW_PIN}, timeout=20)
            current_pin = QA_RESET_NEW_PIN
            next_pin = QA_RESET_PIN
        if probe.status_code == 423:
            pytest.skip("QA reset user currently lockout-protected for 15m; rerun after lock window")
        assert probe.status_code == 200, probe.text
        old_token = probe.json().get("token") or probe.json().get("access_token")
        assert old_token

        reset = requests.post(
            f"{BASE_URL}/api/auth/reset-pin",
            json={"phone": QA_RESET_PHONE, "new_pin": next_pin, "favourite_colour": "  AQUA  ", "mother_name": "latha"},
            timeout=25,
        )
        assert reset.status_code == 200, reset.text

        old_pin = requests.post(f"{BASE_URL}/api/auth/login/pin", json={"phone": QA_RESET_PHONE, "pin": current_pin}, timeout=20)
        assert old_pin.status_code == 401

        new_pin = requests.post(f"{BASE_URL}/api/auth/login/pin", json={"phone": QA_RESET_PHONE, "pin": next_pin}, timeout=20)
        assert new_pin.status_code == 200, new_pin.text

        me_old = requests.get(f"{BASE_URL}/api/auth/me", headers=_headers(old_token), timeout=20)
        assert me_old.status_code == 401

        me_new = requests.get(f"{BASE_URL}/api/auth/me", headers=_headers(new_pin.json().get("token")), timeout=20)
        assert me_new.status_code == 200
        assert me_new.json().get("name") == QA_RESET_NAME


# --- Super-admin + secrecy checks ---
class TestSuperAdminAndSensitiveFields:
    def test_super_admin_platform_endpoints_work(self, super_admin_token):
        platform = requests.get(f"{BASE_URL}/api/super-admin/platform-stats", headers=_headers(super_admin_token), timeout=25)
        assert platform.status_code == 200, platform.text
        assert platform.json().get("is_platform_view") is True

        shops = requests.get(f"{BASE_URL}/api/super-admin/shops", headers=_headers(super_admin_token), timeout=25)
        assert shops.status_code == 200, shops.text
        assert "shops" in shops.json()

    def test_admin_users_and_staff_responses_hide_pin_hashes(self, super_admin_token):
        users = requests.get(f"{BASE_URL}/api/admin/users", headers=_headers(super_admin_token), timeout=20)
        assert users.status_code == 200, users.text
        sample = users.json()[0] if users.json() else {}
        assert "pin_hash" not in sample and "recovery_hashes" not in sample

        staff = requests.get(f"{BASE_URL}/api/admin/staff", headers=_headers(super_admin_token, SHOP_A_ID), timeout=20)
        assert staff.status_code == 200, staff.text
        s = staff.json()[0] if staff.json() else {}
        assert "pin_hash" not in s and "recovery_hashes" not in s


# --- Business hub + export + categories/products ---
class TestBusinessAndCatalogFlows:
    def test_shop_info_persist_restore_and_reject_forbidden_fields(self, owner_a_token):
        current = requests.get(f"{BASE_URL}/api/shop-info", headers=_headers(owner_a_token, SHOP_A_ID), timeout=20)
        assert current.status_code == 200, current.text
        original = current.json()

        forbidden = requests.put(
            f"{BASE_URL}/api/shop-info",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": "TEST forbidden", "timezone": "UTC"},
            timeout=20,
        )
        assert forbidden.status_code == 422

        patch = {
            "name": f"{original['name']} QA17",
            "description": original.get("description", ""),
            "logo_url": original.get("logo_url", ""),
            "address": original.get("address", ""),
            "city": original.get("city", ""),
            "pincode": original.get("pincode", ""),
            "business_phone": original.get("business_phone", ""),
            "gst_number": original.get("gst_number", ""),
            "business_hours": original.get("business_hours", ""),
        }
        saved = requests.put(f"{BASE_URL}/api/shop-info", headers=_headers(owner_a_token, SHOP_A_ID), json=patch, timeout=25)
        assert saved.status_code == 200, saved.text

        reloaded = requests.get(f"{BASE_URL}/api/shop-info", headers=_headers(owner_a_token, SHOP_A_ID), timeout=20)
        assert reloaded.status_code == 200
        assert reloaded.json().get("name") == patch["name"]

        restore_payload = {
            "name": original["name"],
            "description": original.get("description", ""),
            "logo_url": original.get("logo_url", ""),
            "address": original.get("address", ""),
            "city": original.get("city", ""),
            "pincode": original.get("pincode", ""),
            "business_phone": original.get("business_phone", ""),
            "gst_number": original.get("gst_number", ""),
            "business_hours": original.get("business_hours", ""),
        }
        restored = requests.put(f"{BASE_URL}/api/shop-info", headers=_headers(owner_a_token, SHOP_A_ID), json=restore_payload, timeout=25)
        assert restored.status_code == 200, restored.text

    def test_shop_info_staff_customer_forbidden_and_cross_shop_blocked(self, staff_a_token, customer_token, owner_a_token):
        body = {
            "name": "Nope",
            "description": "",
            "logo_url": "",
            "address": "",
            "city": "",
            "pincode": "",
            "business_phone": "",
            "gst_number": "",
            "business_hours": "",
        }
        staff_r = requests.put(f"{BASE_URL}/api/shop-info", headers=_headers(staff_a_token, SHOP_A_ID), json=body, timeout=20)
        assert staff_r.status_code in (403, 404)

        customer_r = requests.put(f"{BASE_URL}/api/shop-info", headers=_headers(customer_token, SHOP_A_ID), json=body, timeout=20)
        assert customer_r.status_code in (403, 404)

        forged = requests.get(f"{BASE_URL}/api/shop-info", headers=_headers(owner_a_token, SHOP_B_ID), timeout=20)
        assert forged.status_code in (403, 404)

    def test_customer_export_preview_and_csv_without_sensitive_fields(self, owner_a_token):
        preview = requests.get(
            f"{BASE_URL}/api/shop-customers",
            headers=_headers(owner_a_token, SHOP_A_ID),
            params={"search": "", "page": 1, "page_size": 5},
            timeout=25,
        )
        assert preview.status_code == 200, preview.text
        payload = preview.json()
        assert "items" in payload and "total" in payload
        if payload["items"]:
            row = payload["items"][0]
            assert "pin_hash" not in row and "recovery_hashes" not in row
            assert "recorded_billing" in row

        csv_r = requests.get(
            f"{BASE_URL}/api/shop-customers/export",
            headers=_headers(owner_a_token, SHOP_A_ID),
            params={"search": "=2+2"},
            timeout=30,
        )
        assert csv_r.status_code == 200, csv_r.text
        assert "text/csv" in csv_r.headers.get("content-type", "")
        assert "name,phone,joined_date,orders,services,amc,last_activity,recorded_billing" in csv_r.text

    def test_categories_and_products_validation_and_sync(self, owner_a_token, owner_b_token):
        key = uuid.uuid4().hex[:6]
        cat_a = requests.post(
            f"{BASE_URL}/api/admin/categories",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": f"QA CAT {key}", "sort_order": 1, "is_active": True},
            timeout=20,
        )
        assert cat_a.status_code == 200, cat_a.text
        cat_a_id = cat_a.json()["id"]

        dup = requests.post(
            f"{BASE_URL}/api/admin/categories",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": f"qa cat {key}", "sort_order": 2, "is_active": True},
            timeout=20,
        )
        assert dup.status_code == 409

        cat_b = requests.post(
            f"{BASE_URL}/api/admin/categories",
            headers=_headers(owner_b_token, SHOP_B_ID),
            json={"name": f"QB CAT {key}", "sort_order": 1, "is_active": True},
            timeout=20,
        )
        assert cat_b.status_code == 200, cat_b.text

        inactive = requests.post(
            f"{BASE_URL}/api/admin/categories",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": f"QA INACTIVE {key}", "sort_order": 0, "is_active": False},
            timeout=20,
        )
        assert inactive.status_code == 200

        product = requests.post(
            f"{BASE_URL}/api/admin/products",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": f"QA Product {key}", "price": 100, "stock": 5, "category_id": cat_a_id, "is_active": True},
            timeout=25,
        )
        assert product.status_code == 200, product.text
        product_id = product.json()["id"]

        foreign = requests.post(
            f"{BASE_URL}/api/admin/products",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": f"QA Bad Foreign {key}", "price": 100, "stock": 1, "category_id": cat_b.json()["id"], "is_active": True},
            timeout=20,
        )
        assert foreign.status_code == 422

        renamed = requests.put(
            f"{BASE_URL}/api/admin/categories/{cat_a_id}",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": f"QA CAT RENAMED {key}", "sort_order": 3, "is_active": False},
            timeout=25,
        )
        assert renamed.status_code == 200, renamed.text

        admin_products = requests.get(f"{BASE_URL}/api/admin/products", headers=_headers(owner_a_token, SHOP_A_ID), timeout=20)
        assert admin_products.status_code == 200
        p = next((x for x in admin_products.json() if x.get("id") == product_id), None)
        assert p is not None
        assert p.get("category") == f"QA CAT RENAMED {key}"

        public_products = requests.get(f"{BASE_URL}/api/products", headers={"X-Shop-Id": SHOP_A_ID}, timeout=20)
        assert public_products.status_code == 200
        assert all(x.get("id") != product_id for x in public_products.json())
