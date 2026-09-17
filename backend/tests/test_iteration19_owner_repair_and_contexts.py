"""Iteration 19: owner-repair authorization, shop-context persistence, and customer scope checks."""

import json
import os
import asyncio

import pytest
import requests
from pymongo import MongoClient

from shop_context import authorize_shop_access


# Owner-repair and navigation/context regression checks
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    pytest.skip("REACT_APP_BACKEND_URL is not set", allow_module_level=True)
BASE_URL = BASE_URL.rstrip("/")

SHOP_A_ID = "943dccc3-5e1a-4fcf-b21b-fed62d18c0d1"
SHOP_B_ID = "545646d9-d28c-44a6-b60e-9ccfa161f796"
OWNER_REPAIR_AUDIT_ID = "c979fc26-045a-596c-99bf-06a00d83667b"

NEW_OWNER_ID = "ed1eac5a-29dc-4d4e-a726-90a55d6ebf44"
PREVIOUS_OWNER_ID = "0f478d07-73cc-4ed4-9b18-95b29fd2e7e4"

OWNER_A = {"phone": "9584533999", "pin": "1234"}
PREVIOUS_OWNER = {"phone": "2222222222", "pin": "1234"}
CUSTOMER_TWO_SHOPS = {"phone": "3333333333", "pin": "1234"}

MONGO_URL = os.environ.get("MONGO_URL")
DB_NAME = os.environ.get("DB_NAME")


def _sync_db():
    if not MONGO_URL or not DB_NAME:
        pytest.skip("MONGO_URL/DB_NAME not set for server-logic verification")
    return MongoClient(MONGO_URL)[DB_NAME]


def _login(creds: dict):
    response = requests.post(f"{BASE_URL}/api/auth/login/pin", json=creds, timeout=25)
    if response.status_code == 423:
        pytest.skip(f"Account locked for {creds['phone']}")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body.get("token") and body.get("user"), body
    return body["token"], body["user"], response


def _headers(token: str, shop_id: str | None = None):
    headers = {"Authorization": f"Bearer {token}"}
    if shop_id:
        headers["X-Shop-Id"] = shop_id
    return headers


def test_owner_repair_document_state_and_audit_marker():
    """Server-logic verification: repaired shop points to confirmed owner and has audit marker."""
    shop = _sync_db().shops.find_one({"id": SHOP_B_ID}, {"_id": 0, "owner_id": 1, "ownership_history": 1})
    assert shop, "Target shop not found"
    assert shop.get("owner_id") == NEW_OWNER_ID
    history_blob = json.dumps(shop.get("ownership_history", []))
    assert OWNER_REPAIR_AUDIT_ID in history_blob


def test_authorize_shop_access_new_owner_admin_allowed_server_logic():
    """Server-logic verification without PIN guessing: new repaired owner is admin-authorized."""
    user = _sync_db().users.find_one({"id": NEW_OWNER_ID}, {"_id": 0, "id": 1, "roles": 1})
    assert user, "New owner user not found"
    result = asyncio.run(authorize_shop_access(
        user_id=user["id"],
        roles=user.get("roles", []),
        x_shop_id=SHOP_B_ID,
        required_role_level="admin",
    ))
    assert result.authorized is True
    assert result.shop_id == SHOP_B_ID
    assert result.is_owner is True


def test_previous_owner_id_no_longer_matches_repaired_shop_owner():
    """Repair safety check: previous owner id is no longer the shop owner id."""
    shop = _sync_db().shops.find_one({"id": SHOP_B_ID}, {"_id": 0, "owner_id": 1})
    assert shop, "Target shop not found"
    assert shop.get("owner_id") != PREVIOUS_OWNER_ID


def test_previous_owner_shop_contexts_exclude_repaired_shop():
    """API verification: previous owner account should not see repaired shop under owner_shops."""
    token, _, _ = _login(PREVIOUS_OWNER)
    response = requests.get(f"{BASE_URL}/api/shop-contexts", headers=_headers(token), timeout=25)
    assert response.status_code == 200, response.text
    payload = response.json()
    owner_shop_ids = [shop["id"] for shop in payload.get("owner_shops", [])]
    assert SHOP_B_ID not in owner_shop_ids


def test_previous_owner_admin_endpoint_for_repaired_shop_denied():
    """API verification: previous owner must be blocked from admin resources in repaired shop."""
    token, _, _ = _login(PREVIOUS_OWNER)
    response = requests.get(
        f"{BASE_URL}/api/admin/orders",
        headers=_headers(token, SHOP_B_ID),
        timeout=25,
    )
    assert response.status_code in [403, 404], response.text


def test_customer_switch_shop_scopes_gallery_bookings_orders():
    """Switching customer shop should scope gallery/bookings/orders to selected shop id."""
    token, _, _ = _login(CUSTOMER_TWO_SHOPS)

    scoped_results = {}
    for shop_id in [SHOP_A_ID, SHOP_B_ID]:
        switched = requests.post(
            f"{BASE_URL}/api/customer/shops/switch",
            headers=_headers(token),
            json={"shop_id": shop_id},
            timeout=25,
        )
        assert switched.status_code == 200, switched.text

        gallery = requests.get(f"{BASE_URL}/api/gallery", headers=_headers(token, shop_id), timeout=25)
        bookings = requests.get(f"{BASE_URL}/api/bookings", headers=_headers(token, shop_id), timeout=25)
        orders = requests.get(f"{BASE_URL}/api/orders", headers=_headers(token, shop_id), timeout=25)
        assert gallery.status_code == 200, gallery.text
        assert bookings.status_code == 200, bookings.text
        assert orders.status_code == 200, orders.text

        g_items = gallery.json()
        b_items = bookings.json()
        o_items = orders.json()
        assert isinstance(g_items, list)
        assert isinstance(b_items, list)
        assert isinstance(o_items, list)

        for row in b_items:
            assert row.get("shop_id") == shop_id
        for row in o_items:
            assert row.get("shop_id") == shop_id
        for row in g_items:
            if row.get("shop_id") is not None:
                assert row.get("shop_id") == shop_id

        scoped_results[shop_id] = {
            "gallery_ids": {x.get("id") for x in g_items if x.get("id")},
            "booking_ids": {x.get("id") for x in b_items if x.get("id")},
            "order_ids": {x.get("id") for x in o_items if x.get("id")},
        }

    # If both shops have records, ensure no cross-shop id overlap in scoped responses.
    if scoped_results[SHOP_A_ID]["booking_ids"] and scoped_results[SHOP_B_ID]["booking_ids"]:
        assert scoped_results[SHOP_A_ID]["booking_ids"].isdisjoint(scoped_results[SHOP_B_ID]["booking_ids"])
    if scoped_results[SHOP_A_ID]["order_ids"] and scoped_results[SHOP_B_ID]["order_ids"]:
        assert scoped_results[SHOP_A_ID]["order_ids"].isdisjoint(scoped_results[SHOP_B_ID]["order_ids"])


def test_last_active_role_persists_across_relogin_and_restores_original():
    """Switch role -> relogin keeps last role, then restore pre-test role preference."""
    token, _, _ = _login(OWNER_A)
    roles_before = requests.get(f"{BASE_URL}/api/auth/roles", headers=_headers(token), timeout=25)
    assert roles_before.status_code == 200, roles_before.text
    original_role = roles_before.json().get("active_role")
    target_role = "shop_admin" if original_role != "shop_admin" else "customer"

    switched = requests.post(
        f"{BASE_URL}/api/auth/switch-role",
        headers=_headers(token),
        json={"role": target_role},
        timeout=25,
    )
    assert switched.status_code == 200, switched.text

    token_after_login, _, _ = _login(OWNER_A)
    roles_after = requests.get(f"{BASE_URL}/api/auth/roles", headers=_headers(token_after_login), timeout=25)
    assert roles_after.status_code == 200, roles_after.text
    assert roles_after.json().get("active_role") == target_role

    if original_role and original_role != target_role:
        restore = requests.post(
            f"{BASE_URL}/api/auth/switch-role",
            headers=_headers(token_after_login),
            json={"role": original_role},
            timeout=25,
        )
        assert restore.status_code == 200, restore.text


def test_owner_workspace_selection_persists_across_relogin_and_restores_original():
    """Owner selected shop context should persist after relogin, then be restored."""
    token, _, _ = _login(OWNER_A)
    before = requests.get(f"{BASE_URL}/api/shop-contexts", headers=_headers(token), timeout=25)
    assert before.status_code == 200, before.text
    original = (before.json().get("workspace_shops") or {}).get("owner")

    selected = requests.post(
        f"{BASE_URL}/api/shop-contexts/select",
        headers=_headers(token),
        json={"mode": "owner", "shop_id": SHOP_A_ID},
        timeout=25,
    )
    assert selected.status_code == 200, selected.text

    token_relogin, _, _ = _login(OWNER_A)
    after = requests.get(f"{BASE_URL}/api/shop-contexts", headers=_headers(token_relogin), timeout=25)
    assert after.status_code == 200, after.text
    assert (after.json().get("workspace_shops") or {}).get("owner") == SHOP_A_ID

    if original and original != SHOP_A_ID:
        restore = requests.post(
            f"{BASE_URL}/api/shop-contexts/select",
            headers=_headers(token_relogin),
            json={"mode": "owner", "shop_id": original},
            timeout=25,
        )
        assert restore.status_code == 200, restore.text


def test_pin_hash_uses_bcrypt_2b_prefix():
    """Auth storage check: known users should have bcrypt hashes with $2b$ prefix."""
    user = _sync_db().users.find_one({"phone": OWNER_A["phone"]}, {"_id": 0, "pin_hash": 1})
    assert user and user.get("pin_hash")
    assert user["pin_hash"].startswith("$2b$")


def test_pin_login_sets_httponly_cookie_for_session_security():
    """Auth transport check from playbook: login should set HttpOnly cookie."""
    _, _, response = _login(OWNER_A)
    set_cookie = response.headers.get("set-cookie", "")
    assert "httponly" in set_cookie.lower(), response.headers
