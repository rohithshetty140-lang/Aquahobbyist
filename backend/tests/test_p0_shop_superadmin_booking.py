"""
P0/P1 regression checks for shop/super-admin scope, pricing, settings, and booking-task linkage.
"""
import os
import uuid
from pathlib import Path
from datetime import datetime, timedelta

import pytest
import requests


BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")

SHOP_A_ID = "943dccc3-5e1a-4fcf-b21b-fed62d18c0d1"
SHOP_B_ID = "545646d9-d28c-44a6-b60e-9ccfa161f796"
CUSTOMER_TANK_ID = "17b64476-dcc2-4b23-b07a-d13d50a57a65"

OWNER_A = {"phone": "9584533999", "pin": "1234"}
OWNER_B = {"phone": "2222222222", "pin": "1234"}
STAFF_A = {"phone": "9115502224", "pin": "1234"}
CUSTOMER = {"phone": "3333333333", "pin": "1234"}
SUPER_ADMIN = {"phone": "9221802706", "pin": "1595"}


def _assert_base_url():
    if not BASE_URL:
        pytest.skip("REACT_APP_BACKEND_URL is not set")


def _login(creds):
    _assert_base_url()
    response = requests.post(f"{BASE_URL}/api/auth/login/pin", json=creds, timeout=25)
    assert response.status_code == 200, f"Login failed for {creds['phone']}: {response.status_code} {response.text}"
    payload = response.json()
    token = payload.get("token") or payload.get("access_token")
    assert token, f"No token returned: {payload}"
    return token


def _headers(token, shop_id=None):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if shop_id:
        headers["X-Shop-Id"] = shop_id
    return headers


@pytest.fixture(scope="module")
def owner_a_token():
    return _login(OWNER_A)


@pytest.fixture(scope="module")
def owner_b_token():
    return _login(OWNER_B)


@pytest.fixture(scope="module")
def staff_a_token():
    return _login(STAFF_A)


@pytest.fixture(scope="module")
def customer_token():
    return _login(CUSTOMER)


@pytest.fixture(scope="module")
def super_admin_token():
    try:
        return _login(SUPER_ADMIN)
    except AssertionError as exc:
        pytest.skip(f"Super admin credentials unavailable: {exc}")


@pytest.fixture(scope="module")
def pricing_cleanup(owner_a_token):
    tracker = {"services": [], "extras": [], "gallery": []}
    yield tracker
    for service_id in tracker["services"]:
        requests.delete(
            f"{BASE_URL}/api/admin/services/{service_id}",
            headers=_headers(owner_a_token, SHOP_A_ID),
            timeout=20,
        )
    for extra_id in tracker["extras"]:
        requests.delete(
            f"{BASE_URL}/api/admin/extra-charges/{extra_id}",
            headers=_headers(owner_a_token, SHOP_A_ID),
            timeout=20,
        )
    for gallery_id in tracker["gallery"]:
        requests.delete(
            f"{BASE_URL}/api/admin/gallery/{gallery_id}",
            headers=_headers(owner_a_token, SHOP_A_ID),
            timeout=20,
        )


@pytest.fixture(scope="module")
def restore_shop_a_settings(owner_a_token):
    current = requests.get(
        f"{BASE_URL}/api/shop-config", headers=_headers(owner_a_token, SHOP_A_ID), timeout=20
    )
    assert current.status_code == 200, current.text
    original = current.json()
    yield original
    requests.put(
        f"{BASE_URL}/api/shop-config",
        headers=_headers(owner_a_token, SHOP_A_ID),
        json={
            "min_product_order_value": original.get("min_product_order_value", 0),
            "reschedule_restriction_enabled": original.get("reschedule_restriction_enabled", False),
            "reschedule_restriction_hours": original.get("reschedule_restriction_hours", 24),
        },
        timeout=20,
    )


class TestPricingAndValidation:
    """Pricing scope + input validation checks."""

    def test_super_admin_admin_services_without_shop_context_rejected(self, super_admin_token):
        response = requests.get(f"{BASE_URL}/api/admin/services", headers=_headers(super_admin_token), timeout=20)
        assert response.status_code == 400, response.text

    def test_create_service_decimal_and_read_after_reload(self, owner_a_token, pricing_cleanup):
        key = f"test_maint_{uuid.uuid4().hex[:8]}"
        create = requests.post(
            f"{BASE_URL}/api/admin/services",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={
                "name": "TEST Verify Decimal Service",
                "service_key": key,
                "description": "TEST service",
                "category": "maintenance",
                "tank_size": "100-200",
                "unit": "litre",
                "price": 750.5,
                "pricing": {
                    "small_min": 0,
                    "small_max": 0,
                    "medium_min": 0,
                    "medium_max": 0,
                    "large_min": 0,
                    "large_max": 0,
                },
                "is_active": True,
            },
            timeout=25,
        )
        assert create.status_code == 200, create.text
        created = create.json()
        pricing_cleanup["services"].append(created["id"])
        assert created["price"] == 750.5
        assert created["tank_size"] == "100-200"

        listed = requests.get(
            f"{BASE_URL}/api/admin/services", headers=_headers(owner_a_token, SHOP_A_ID), timeout=20
        )
        assert listed.status_code == 200
        item = next((row for row in listed.json() if row.get("id") == created["id"]), None)
        assert item is not None
        assert item["price"] == 750.5
        assert item["service_key"] == key

    def test_service_blank_name_rejected(self, owner_a_token):
        response = requests.post(
            f"{BASE_URL}/api/admin/services",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={
                "name": "",
                "service_key": f"test_blank_{uuid.uuid4().hex[:6]}",
                "description": "",
                "category": "maintenance",
                "tank_size": "50-100",
                "unit": "litre",
                "price": 1,
                "pricing": {"small_min": 0, "small_max": 0, "medium_min": 0, "medium_max": 0, "large_min": 0, "large_max": 0},
                "is_active": True,
            },
            timeout=20,
        )
        assert response.status_code == 422

    def test_service_negative_price_rejected(self, owner_a_token):
        response = requests.post(
            f"{BASE_URL}/api/admin/services",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={
                "name": "TEST Negative",
                "service_key": f"test_neg_{uuid.uuid4().hex[:6]}",
                "description": "",
                "category": "maintenance",
                "tank_size": "50-100",
                "unit": "litre",
                "price": -1,
                "pricing": {"small_min": 0, "small_max": 0, "medium_min": 0, "medium_max": 0, "large_min": 0, "large_max": 0},
                "is_active": True,
            },
            timeout=20,
        )
        assert response.status_code == 422

    def test_service_reversed_range_rejected(self, owner_a_token):
        response = requests.post(
            f"{BASE_URL}/api/admin/services",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={
                "name": "TEST Reversed",
                "service_key": f"test_rev_{uuid.uuid4().hex[:6]}",
                "description": "",
                "category": "maintenance",
                "tank_size": "50-100",
                "unit": "litre",
                "price": None,
                "pricing": {"small_min": 100, "small_max": 50, "medium_min": 0, "medium_max": 0, "large_min": 0, "large_max": 0},
                "is_active": True,
            },
            timeout=20,
        )
        assert response.status_code == 422

    def test_duplicate_service_key_rejected(self, owner_a_token, pricing_cleanup):
        key = f"test_dup_{uuid.uuid4().hex[:6]}"
        payload = {
            "name": "TEST Dup 1",
            "service_key": key,
            "description": "",
            "category": "maintenance",
            "tank_size": "80-120",
            "unit": "litre",
            "price": 99.99,
            "pricing": {"small_min": 0, "small_max": 0, "medium_min": 0, "medium_max": 0, "large_min": 0, "large_max": 0},
            "is_active": True,
        }
        first = requests.post(f"{BASE_URL}/api/admin/services", headers=_headers(owner_a_token, SHOP_A_ID), json=payload, timeout=20)
        assert first.status_code == 200, first.text
        pricing_cleanup["services"].append(first.json()["id"])

        second = requests.post(f"{BASE_URL}/api/admin/services", headers=_headers(owner_a_token, SHOP_A_ID), json={**payload, "name": "TEST Dup 2"}, timeout=20)
        assert second.status_code == 409, second.text

    def test_extra_charge_create_update(self, owner_a_token, pricing_cleanup):
        create = requests.post(
            f"{BASE_URL}/api/admin/extra-charges",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": "TEST Extra Decimal", "description": "x", "price": 123.45, "is_active": True},
            timeout=20,
        )
        assert create.status_code == 200, create.text
        item = create.json()
        pricing_cleanup["extras"].append(item["id"])
        assert item["price"] == 123.45

        update = requests.put(
            f"{BASE_URL}/api/admin/extra-charges/{item['id']}",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"name": "TEST Extra Decimal Updated", "description": "y", "price": 456.78, "is_active": False},
            timeout=20,
        )
        assert update.status_code == 200, update.text
        changed = update.json()
        assert changed["price"] == 456.78
        assert changed["is_active"] is False


class TestSettingsAndRoleGuards:
    """Shop settings persistence/isolation and role blocks."""

    def test_shop_settings_save_and_isolation(self, owner_a_token, owner_b_token, restore_shop_a_settings):
        before_b = requests.get(f"{BASE_URL}/api/shop-config", headers=_headers(owner_b_token, SHOP_B_ID), timeout=20)
        assert before_b.status_code == 200, before_b.text
        original_b = before_b.json()

        update_a = requests.put(
            f"{BASE_URL}/api/shop-config",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={
                "min_product_order_value": 432,
                "reschedule_restriction_enabled": True,
                "reschedule_restriction_hours": 48,
            },
            timeout=20,
        )
        assert update_a.status_code == 200, update_a.text

        read_a = requests.get(f"{BASE_URL}/api/shop-config", headers=_headers(owner_a_token, SHOP_A_ID), timeout=20)
        assert read_a.status_code == 200
        assert read_a.json().get("min_product_order_value") == 432
        assert read_a.json().get("reschedule_restriction_hours") == 48

        read_b = requests.get(f"{BASE_URL}/api/shop-config", headers=_headers(owner_b_token, SHOP_B_ID), timeout=20)
        assert read_b.status_code == 200
        assert read_b.json().get("min_product_order_value") == original_b.get("min_product_order_value")
        assert read_b.json().get("reschedule_restriction_hours") == original_b.get("reschedule_restriction_hours")

    def test_staff_cannot_put_shop_config(self, staff_a_token):
        response = requests.put(
            f"{BASE_URL}/api/shop-config",
            headers=_headers(staff_a_token, SHOP_A_ID),
            json={"min_product_order_value": 111},
            timeout=20,
        )
        assert response.status_code == 403, response.text

    def test_customer_cannot_put_shop_config(self, customer_token):
        response = requests.put(
            f"{BASE_URL}/api/shop-config",
            headers=_headers(customer_token, SHOP_A_ID),
            json={"min_product_order_value": 222},
            timeout=20,
        )
        assert response.status_code == 403, response.text

    def test_owner_a_cannot_read_shop_b_pricing(self, owner_a_token):
        response = requests.get(
            f"{BASE_URL}/api/admin/services",
            headers=_headers(owner_a_token, SHOP_B_ID),
            timeout=20,
        )
        assert response.status_code in (403, 404), response.text


class TestBookingWithTankAndTask:
    """Booking validation and linked unassigned work task checks."""

    def test_booking_without_tank_id_rejected(self, customer_token):
        future_date = (datetime.utcnow() + timedelta(days=7)).strftime("%Y-%m-%d")
        response = requests.post(
            f"{BASE_URL}/api/bookings",
            headers=_headers(customer_token, SHOP_A_ID),
            json={
                "service_type": "maintenance",
                "tank_size": "medium",
                "date": future_date,
                "time_slot": "10:00 AM",
                "notes": "missing tank",
            },
            timeout=20,
        )
        assert response.status_code == 422, response.text

    def test_booking_foreign_or_invalid_tank_rejected(self, customer_token):
        future_date = (datetime.utcnow() + timedelta(days=8)).strftime("%Y-%m-%d")
        response = requests.post(
            f"{BASE_URL}/api/bookings",
            headers=_headers(customer_token, SHOP_A_ID),
            json={
                "service_type": "maintenance",
                "tank_id": "00000000-0000-0000-0000-000000000000",
                "tank_size": "medium",
                "date": future_date,
                "time_slot": "10:00 AM",
                "notes": "bad tank",
            },
            timeout=20,
        )
        assert response.status_code in (403, 404), response.text

    def test_booking_creates_unassigned_work_item(self, customer_token, owner_a_token):
        # Ensure we use a configured future slot from availability.
        selected_date = None
        selected_slot = None
        for offset in range(1, 20):
            date_value = (datetime.utcnow() + timedelta(days=offset)).strftime("%Y-%m-%d")
            availability = requests.get(
                f"{BASE_URL}/api/availability",
                params={"date": date_value},
                headers=_headers(customer_token, SHOP_A_ID),
                timeout=20,
            )
            if availability.status_code != 200:
                continue
            slots = availability.json().get("available_slots", [])
            if slots:
                selected_date = date_value
                selected_slot = slots[0]
                break

        if not selected_date or not selected_slot:
            pytest.skip("No available slots found in next 20 days")

        # Ensure a known active service exists in shop A.
        services = requests.get(
            f"{BASE_URL}/api/services", headers=_headers(customer_token, SHOP_A_ID), timeout=20
        )
        assert services.status_code == 200, services.text
        available_services = services.json()
        if not available_services:
            pytest.skip("No active services found in Shop A")
        service_key = available_services[0]["service_key"]

        create = requests.post(
            f"{BASE_URL}/api/bookings",
            headers=_headers(customer_token, SHOP_A_ID),
            json={
                "service_type": service_key,
                "tank_id": CUSTOMER_TANK_ID,
                "tank_size": "medium",
                "date": selected_date,
                "time_slot": selected_slot,
                "notes": "TEST booking linkage",
            },
            timeout=25,
        )
        assert create.status_code in (200, 201), create.text
        booking = create.json()
        assert booking.get("tank_id") == CUSTOMER_TANK_ID
        assert booking.get("shop_id") == SHOP_A_ID

        expected_task_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"matsya:booking:{booking['id']}"))
        task = requests.get(
            f"{BASE_URL}/api/work-items/{expected_task_id}",
            headers=_headers(owner_a_token, SHOP_A_ID),
            timeout=20,
        )
        assert task.status_code == 200, task.text
        matched = task.json()
        assert booking.get("id") in matched.get("booking_ids", [])
        assert matched.get("status") == "pending_assignment"
        assert not matched.get("staff_assignments")


class TestGalleryUploadAndIsolation:
    """Gallery upload, canonical URL bytes, and shop/public isolation checks."""

    def test_gallery_upload_and_isolation(self, owner_a_token, customer_token, pricing_cleanup):
        with open(Path(__file__).parent / "fixtures" / "gallery-test.png", "rb") as image_file:
            uploaded = requests.post(
                f"{BASE_URL}/api/admin/gallery",
                headers={"Authorization": f"Bearer {owner_a_token}", "X-Shop-Id": SHOP_A_ID},
                files={"file": ("tiny_valid.png", image_file, "image/png")},
                data={"notes": "TEST gallery caption backend"},
                timeout=30,
            )
        assert uploaded.status_code == 200, uploaded.text
        item = uploaded.json()
        pricing_cleanup["gallery"].append(item["id"])
        assert item.get("image_url", "").startswith("/api/uploads/")

        upload_url = f"{BASE_URL}{item['image_url']}"
        fetch = requests.get(upload_url, timeout=20)
        assert fetch.status_code == 200
        assert len(fetch.content) > 0

        public_a = requests.get(
            f"{BASE_URL}/api/gallery", headers={"X-Shop-Id": SHOP_A_ID}, timeout=20
        )
        assert public_a.status_code == 200
        assert any(photo.get("id") == item["id"] for photo in public_a.json())

        public_b = requests.get(
            f"{BASE_URL}/api/gallery", headers={"X-Shop-Id": SHOP_B_ID}, timeout=20
        )
        assert public_b.status_code == 200
        assert all(photo.get("id") != item["id"] for photo in public_b.json())

    def test_gallery_hidden_item_not_public(self, owner_a_token, pricing_cleanup):
        if not pricing_cleanup["gallery"]:
            pytest.skip("No uploaded gallery item available")
        gid = pricing_cleanup["gallery"][-1]

        hidden = requests.put(
            f"{BASE_URL}/api/admin/gallery/{gid}",
            headers=_headers(owner_a_token, SHOP_A_ID),
            json={"is_active": False},
            timeout=20,
        )
        assert hidden.status_code == 200, hidden.text
        assert hidden.json().get("is_active") is False

        public_a = requests.get(
            f"{BASE_URL}/api/gallery", headers={"X-Shop-Id": SHOP_A_ID}, timeout=20
        )
        assert public_a.status_code == 200
        assert all(photo.get("id") != gid for photo in public_a.json())
