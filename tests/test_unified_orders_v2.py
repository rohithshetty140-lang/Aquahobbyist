"""V2.0 Unified Order Engine tests.
Tests POST/GET/PATCH /api/v2/orders, /api/v2/admin/orders, /api/v2/staff/orders.
Also tests backward compatibility for legacy /api/bookings and /api/orders endpoints.
"""
import os
import uuid
import pytest
import requests

BASE = os.environ.get("REACT_APP_BACKEND_URL", "https://service-shop-11.preview.emergentagent.com").rstrip("/")
API = f"{BASE}/api"

ADMIN_PHONE = "9221802706"
TIMEOUT = 20


# --------------- helpers ---------------
def _login(phone, name="Tester"):
    r = requests.post(f"{API}/auth/login", json={"name": name, "phone": phone, "city": "Thane"}, timeout=TIMEOUT)
    assert r.status_code == 200, f"login failed {r.status_code} {r.text}"
    return r.json()


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _set_address(token):
    r = requests.put(
        f"{API}/auth/address",
        json={
            "address_line1": "Flat 101, Test Towers",
            "address_line2": "Sector 5",
            "landmark": "Near Park",
            "city": "Thane",
            "pincode": "400601",
        },
        headers=_headers(token),
        timeout=TIMEOUT,
    )
    assert r.status_code == 200, f"set address failed {r.text}"


def _get_in_stock_product(token):
    """Return a product with stock > 5 and price < 5000 if possible."""
    r = requests.get(f"{API}/products", headers=_headers(token), timeout=TIMEOUT)
    assert r.status_code == 200
    items = r.json()
    candidates = [p for p in items if p.get("stock", 0) >= 5 and p.get("is_active", True)]
    assert candidates, "No in-stock products available for testing"
    # prefer cheapest to keep totals predictable
    candidates.sort(key=lambda p: p.get("price", 1e9))
    return candidates[0]


def _get_min_order_value(token):
    r = requests.get(f"{API}/config/public", timeout=TIMEOUT)
    assert r.status_code == 200
    return r.json().get("min_product_order_value", 500)


# --------------- fixtures ---------------
@pytest.fixture(scope="module")
def admin_ctx():
    data = _login(ADMIN_PHONE, "Admin Test")
    token = data["token"]
    user = data["user"]
    _set_address(token)
    return {"token": token, "user_id": user["id"], "name": user["name"]}


@pytest.fixture(scope="module")
def customer_ctx():
    phone = "98701" + str(uuid.uuid4().int)[:5]
    data = _login(phone, "Cust Test")
    token = data["token"]
    user = data["user"]
    _set_address(token)
    return {"token": token, "user_id": user["id"], "name": user["name"]}


# --------------- POST /v2/orders : product-only ---------------
class TestProductOnlyOrder:
    def test_product_only_order_creates_with_inventory_not_reserved(self, customer_ctx, admin_ctx):
        product = _get_in_stock_product(customer_ctx["token"])
        min_order = _get_min_order_value(customer_ctx["token"])
        qty = max(1, int(min_order // max(product["price"], 1)) + 1)

        payload = {
            "products": [{
                "product_id": product["id"],
                "name": product["name"],
                "price": product["price"],
                "image_url": product.get("image_url", ""),
                "category": product.get("category", "general"),
                "quantity": qty,
                "subtotal": product["price"] * qty,
            }],
            "payment_method": "cod",
            "notes": "TEST_product_only",
        }
        r = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        order = r.json()
        assert order["order_type"] == "product"
        assert order["status"] == "requested"
        assert order["inventory_reserved"] is False
        assert order["products_total"] == product["price"] * qty
        # Product snapshot validation
        snap = order["products"][0]
        for k in ["product_id", "name", "price", "image_url", "category", "quantity", "subtotal"]:
            assert k in snap, f"snapshot missing {k}"
        assert snap["product_id"] == product["id"]
        assert snap["quantity"] == qty
        assert snap["subtotal"] == product["price"] * qty
        # Save for later
        TestProductOnlyOrder.created_order_id = order["id"]
        TestProductOnlyOrder.created_product = product
        TestProductOnlyOrder.created_qty = qty

    def test_product_only_order_below_min_value_rejected(self, customer_ctx):
        # find a product cheap enough that 1 unit is below min order
        r = requests.get(f"{API}/products", headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        products = r.json()
        min_order = _get_min_order_value(customer_ctx["token"])
        cheap = next((p for p in products if p.get("stock", 0) >= 1 and p["price"] < min_order), None)
        if not cheap:
            pytest.skip("No cheap product available to test min order rejection")
        payload = {
            "products": [{
                "product_id": cheap["id"],
                "name": cheap["name"],
                "price": cheap["price"],
                "image_url": cheap.get("image_url", ""),
                "category": cheap.get("category", "general"),
                "quantity": 1,
                "subtotal": cheap["price"],
            }],
            "payment_method": "cod",
        }
        r = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 400
        assert "Minimum order value" in r.text or "minimum" in r.text.lower()

    def test_product_out_of_stock_rejected(self, customer_ctx):
        product = _get_in_stock_product(customer_ctx["token"])
        huge_qty = product.get("stock", 0) + 1000
        payload = {
            "products": [{
                "product_id": product["id"],
                "name": product["name"],
                "price": product["price"],
                "image_url": product.get("image_url", ""),
                "category": product.get("category", "general"),
                "quantity": huge_qty,
                "subtotal": product["price"] * huge_qty,
            }],
            "payment_method": "cod",
        }
        r = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 400
        body = r.text.lower()
        assert "stock" in body or "out of stock" in body or "insufficient" in body


# --------------- POST /v2/orders : service-only ---------------
class TestServiceOnlyOrder:
    def test_service_only_order_creates(self, customer_ctx):
        # Date a few days in future
        from datetime import date, timedelta
        d = (date.today() + timedelta(days=5)).isoformat()
        slot = "10:00 AM - 12:00 PM"
        payload = {
            "service": {
                "service_type": "setup",
                "tank_size": "small",
                "date": d,
                "time_slot": slot,
                "price_range": "TBD",
                "extra_charges": [],
            },
            "notes": "TEST_service_only",
            "payment_method": "cod",
        }
        r = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        order = r.json()
        assert order["order_type"] == "service"
        assert order["status"] == "requested"
        assert "service" in order and order["service"]["date"] == d
        assert order["service"]["time_slot"] == slot
        # slot should be locked - second attempt with same slot must fail
        r2 = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r2.status_code == 409, f"expected 409 for slot conflict, got {r2.status_code} {r2.text}"
        TestServiceOnlyOrder.service_order_id = order["id"]


# --------------- POST /v2/orders : combined ---------------
class TestCombinedOrder:
    def test_combined_order_creates(self, customer_ctx):
        from datetime import date, timedelta
        d = (date.today() + timedelta(days=8)).isoformat()
        slot = "2:00 PM - 4:00 PM"
        product = _get_in_stock_product(customer_ctx["token"])
        qty = 1
        payload = {
            "service": {
                "service_type": "maintenance",
                "tank_size": "medium",
                "date": d,
                "time_slot": slot,
                "price_range": "TBD",
                "extra_charges": [],
            },
            "products": [{
                "product_id": product["id"],
                "name": product["name"],
                "price": product["price"],
                "image_url": product.get("image_url", ""),
                "category": product.get("category", "general"),
                "quantity": qty,
                "subtotal": product["price"] * qty,
            }],
            "payment_method": "cod",
        }
        r = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        order = r.json()
        assert order["order_type"] == "combined"
        assert order["status"] == "requested"
        assert "service" in order and "products" in order
        assert order["products_total"] == product["price"] * qty
        TestCombinedOrder.combined_order_id = order["id"]


# --------------- PATCH /v2/admin/orders : confirm / cancel / assign ---------------
class TestAdminOrderUpdates:
    def test_confirm_reserves_inventory(self, admin_ctx, customer_ctx):
        # Create fresh product order
        product = _get_in_stock_product(customer_ctx["token"])
        min_order = _get_min_order_value(customer_ctx["token"])
        qty = max(1, int(min_order // max(product["price"], 1)) + 1)

        payload = {"products": [{
            "product_id": product["id"], "name": product["name"], "price": product["price"],
            "image_url": product.get("image_url", ""), "category": product.get("category", "general"),
            "quantity": qty, "subtotal": product["price"] * qty,
        }], "payment_method": "cod"}
        r = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200, r.text
        order_id = r.json()["id"]

        # Snapshot stock before
        r0 = requests.get(f"{API}/products/{product['id']}", timeout=TIMEOUT)
        assert r0.status_code == 200
        stock_before = r0.json()["stock"]

        # Confirm
        r = requests.patch(f"{API}/v2/admin/orders/{order_id}", json={"status": "confirmed"},
                           headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200, r.text
        upd = r.json()
        assert upd["status"] == "confirmed"
        assert upd["inventory_reserved"] is True

        # Verify stock decreased
        r2 = requests.get(f"{API}/products/{product['id']}", timeout=TIMEOUT)
        stock_after = r2.json()["stock"]
        assert stock_after == stock_before - qty, f"stock {stock_before} -> {stock_after}, expected -{qty}"

        TestAdminOrderUpdates.confirmed_order_id = order_id
        TestAdminOrderUpdates.confirmed_product_id = product["id"]
        TestAdminOrderUpdates.confirmed_qty = qty
        TestAdminOrderUpdates.stock_after_confirm = stock_after

    def test_cancel_without_reason_fails(self, admin_ctx):
        order_id = TestAdminOrderUpdates.confirmed_order_id
        r = requests.patch(f"{API}/v2/admin/orders/{order_id}", json={"status": "cancelled"},
                           headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 400
        assert "reason" in r.text.lower()

    def test_cancel_with_reason_restores_inventory(self, admin_ctx):
        order_id = TestAdminOrderUpdates.confirmed_order_id
        product_id = TestAdminOrderUpdates.confirmed_product_id
        qty = TestAdminOrderUpdates.confirmed_qty
        before = TestAdminOrderUpdates.stock_after_confirm

        r = requests.patch(
            f"{API}/v2/admin/orders/{order_id}",
            json={"status": "cancelled", "cancellation_reason": "TEST cancellation"},
            headers=_headers(admin_ctx["token"]),
            timeout=TIMEOUT,
        )
        assert r.status_code == 200, r.text
        upd = r.json()
        assert upd["status"] == "cancelled"
        assert upd["cancellation_reason"] == "TEST cancellation"
        assert upd["inventory_reserved"] is False

        # Stock restored
        r2 = requests.get(f"{API}/products/{product_id}", timeout=TIMEOUT)
        assert r2.json()["stock"] == before + qty

    def test_staff_assignment(self, admin_ctx, customer_ctx):
        # Create a fresh combined-ish service order
        from datetime import date, timedelta
        d = (date.today() + timedelta(days=12)).isoformat()
        slot = "4:00 PM - 6:00 PM"
        payload = {"service": {
            "service_type": "setup", "tank_size": "large",
            "date": d, "time_slot": slot, "price_range": "TBD", "extra_charges": [],
        }, "payment_method": "cod"}
        r = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200, r.text
        order_id = r.json()["id"]

        # Assign admin (super_admin) as both service and delivery staff
        admin_id = admin_ctx["user_id"]
        r = requests.patch(
            f"{API}/v2/admin/orders/{order_id}",
            json={
                "status": "confirmed",
                "service_staff_id": admin_id,
                "delivery_staff_id": admin_id,
            },
            headers=_headers(admin_ctx["token"]),
            timeout=TIMEOUT,
        )
        assert r.status_code == 200, r.text
        upd = r.json()
        sa = upd.get("staff_assignment", {})
        assert sa.get("service_staff_id") == admin_id
        assert sa.get("delivery_staff_id") == admin_id
        assert sa.get("service_staff_name") == admin_ctx["name"]
        assert sa.get("assigned_at") is not None
        TestAdminOrderUpdates.assigned_order_id = order_id

    def test_invalid_status_rejected(self, admin_ctx):
        order_id = TestAdminOrderUpdates.assigned_order_id
        r = requests.patch(f"{API}/v2/admin/orders/{order_id}",
                           json={"status": "bogus"},
                           headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 400


# --------------- GET/PATCH /v2/staff/orders ---------------
class TestStaffOrderFlow:
    def test_staff_sees_assigned_active_orders(self, admin_ctx):
        r = requests.get(f"{API}/v2/staff/orders", headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200, r.text
        orders = r.json()
        assert isinstance(orders, list)
        ids = {o["id"] for o in orders}
        assert TestAdminOrderUpdates.assigned_order_id in ids
        # All orders returned must be in active statuses
        for o in orders:
            assert o["status"] in ("confirmed", "in_progress"), f"unexpected status {o['status']}"

    def test_staff_can_progress_confirmed_to_in_progress(self, admin_ctx):
        order_id = TestAdminOrderUpdates.assigned_order_id
        # new_status is a query param in this endpoint
        r = requests.patch(
            f"{API}/v2/staff/orders/{order_id}/progress",
            params={"new_status": "in_progress"},
            headers=_headers(admin_ctx["token"]),
            timeout=TIMEOUT,
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "in_progress"

    def test_staff_can_progress_in_progress_to_completed(self, admin_ctx):
        order_id = TestAdminOrderUpdates.assigned_order_id
        r = requests.patch(
            f"{API}/v2/staff/orders/{order_id}/progress",
            params={"new_status": "completed"},
            headers=_headers(admin_ctx["token"]),
            timeout=TIMEOUT,
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "completed"

    def test_completed_order_not_in_active_staff_list(self, admin_ctx):
        r = requests.get(f"{API}/v2/staff/orders", headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200
        ids = {o["id"] for o in r.json()}
        assert TestAdminOrderUpdates.assigned_order_id not in ids, "completed order must not appear in active staff list"

    def test_staff_cannot_skip_states(self, admin_ctx, customer_ctx):
        # Create new service order, confirm it, then try to jump confirmed -> completed
        from datetime import date, timedelta
        d = (date.today() + timedelta(days=15)).isoformat()
        slot = "6:00 PM - 8:00 PM"
        payload = {"service": {
            "service_type": "maintenance", "tank_size": "small",
            "date": d, "time_slot": slot, "price_range": "TBD", "extra_charges": [],
        }, "payment_method": "cod"}
        r = requests.post(f"{API}/v2/orders", json=payload, headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        order_id = r.json()["id"]
        # confirm + assign admin as staff
        requests.patch(f"{API}/v2/admin/orders/{order_id}",
                       json={"status": "confirmed", "service_staff_id": admin_ctx["user_id"]},
                       headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        r = requests.patch(f"{API}/v2/staff/orders/{order_id}/progress",
                           params={"new_status": "completed"},
                           headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 400, f"expected 400 invalid transition, got {r.status_code} {r.text}"


# --------------- Legacy backward compatibility ---------------
class TestLegacyEndpoints:
    def test_legacy_get_bookings(self, customer_ctx):
        r = requests.get(f"{API}/bookings", headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_legacy_get_orders(self, customer_ctx):
        r = requests.get(f"{API}/orders", headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_legacy_admin_bookings(self, admin_ctx):
        r = requests.get(f"{API}/admin/bookings", headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_legacy_admin_orders(self, admin_ctx):
        r = requests.get(f"{API}/admin/orders", headers=_headers(admin_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_legacy_post_booking_still_works(self, customer_ctx):
        from datetime import date, timedelta
        d = (date.today() + timedelta(days=20)).isoformat()
        slot = "8:00 AM - 10:00 AM"
        r = requests.post(f"{API}/bookings",
                          json={"service_type": "setup", "tank_size": "small", "date": d, "time_slot": slot, "notes": "TEST_legacy"},
                          headers=_headers(customer_ctx["token"]), timeout=TIMEOUT)
        assert r.status_code == 200, f"legacy bookings POST failed: {r.status_code} {r.text}"
        body = r.json()
        assert "id" in body
