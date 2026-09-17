"""Iteration 20 workforce deep regression: consent transfer, task correction, attendance, notes, leave, reports."""

import os
import uuid
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests
from pymongo import MongoClient


# Workforce deep-flow coverage for invitation/membership/task/attendance/note/leave/report APIs.
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
MONGO_URL = os.environ.get("MONGO_URL")
DB_NAME = os.environ.get("DB_NAME")

SUPER_ADMIN = {"phone": "9221802706", "pin": "1595"}

QA = {
    "owner_a": {
        "phone": "7000091721",
        "pin": "7211",
        "name": "QA Owner Alpha",
        "favourite_colour": "Cobalt Blue",
        "mother_name": "QA Nila",
    },
    "owner_b": {
        "phone": "7000091722",
        "pin": "7222",
        "name": "QA Owner Beta",
        "favourite_colour": "Saffron",
        "mother_name": "QA Tara",
    },
    "worker": {
        "phone": "7000091723",
        "pin": "7233",
        "name": "QA Worker Prime",
        "favourite_colour": "Forest Green",
        "mother_name": "QA Maya",
    },
    "stranger": {
        "phone": "7000091724",
        "pin": "7244",
        "name": "QA Stranger Staff",
        "favourite_colour": "Crimson",
        "mother_name": "QA Sia",
    },
    "customer": {
        "phone": "7000091725",
        "pin": "7255",
        "name": "QA Customer Tank",
        "favourite_colour": "Aqua",
        "mother_name": "QA Leela",
    },
}


def _require_env():
    if not BASE_URL:
        pytest.skip("REACT_APP_BACKEND_URL is not set")
    if not MONGO_URL or not DB_NAME:
        pytest.skip("MONGO_URL/DB_NAME is required")


def _db():
    _require_env()
    return MongoClient(MONGO_URL)[DB_NAME]


def _login(creds):
    _require_env()
    response = requests.post(f"{BASE_URL}/api/auth/login/pin", json=creds, timeout=30)
    if response.status_code == 423:
        pytest.skip(f"Account locked: {creds['phone']}")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data.get("token") and data.get("user"), data
    return data["token"], data["user"]


def _register_or_login(user_payload):
    _require_env()
    check = requests.get(f"{BASE_URL}/api/auth/check-phone/{user_payload['phone']}", timeout=30)
    assert check.status_code == 200, check.text
    if check.json().get("registered"):
        return _login({"phone": user_payload["phone"], "pin": user_payload["pin"]})
    response = requests.post(
        f"{BASE_URL}/api/auth/register",
        json=user_payload,
        timeout=30,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data.get("token") and data.get("user"), data
    return data["token"], data["user"]


def _headers(token, shop_id=None):
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if shop_id:
        h["X-Shop-Id"] = shop_id
    return h


def _invite(owner_token, shop_id, phone, role="employee"):
    response = requests.post(
        f"{BASE_URL}/api/staff-invitations",
        headers=_headers(owner_token, shop_id),
        json={"phone": phone, "role": role},
        timeout=30,
    )
    assert response.status_code == 200, response.text
    return response.json()


def _create_work_item(owner_token, shop_id, customer_id, schedule_date, notes, booking_id=None, tank_id=None):
    payload = {
        "customer_id": customer_id,
        "priority": "normal",
        "schedule_date": schedule_date,
        "notes": notes,
    }
    if booking_id:
        payload["booking_ids"] = [booking_id]
    if tank_id:
        payload["tank_id"] = tank_id
    response = requests.post(
        f"{BASE_URL}/api/work-items",
        headers=_headers(owner_token, shop_id),
        json=payload,
        timeout=30,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body.get("work_item", {}).get("id"), body
    return body["work_item"]


def _assign(owner_token, shop_id, work_item_id, staff_id):
    response = requests.post(
        f"{BASE_URL}/api/work-items/{work_item_id}/assign",
        headers=_headers(owner_token, shop_id),
        json={"staff_id": staff_id, "role": "service"},
        timeout=30,
    )
    assert response.status_code == 200, response.text


@pytest.fixture(scope="module")
def qa_state():
    database = _db()

    super_token, super_user = _login(SUPER_ADMIN)

    people = {}
    for key, person in QA.items():
        token, user = _register_or_login(person)
        people[key] = {"token": token, "user": user, "payload": person}

    qa_tag = "ITER20_QA_WORKFORCE"
    owner_a = people["owner_a"]["user"]
    owner_b = people["owner_b"]["user"]
    worker = people["worker"]["user"]
    stranger = people["stranger"]["user"]
    customer = people["customer"]["user"]

    now = datetime.now(timezone.utc).isoformat()

    # Seed QA roles only.
    database.users.update_one(
        {"id": owner_a["id"]},
        {"$addToSet": {"roles": "shop_admin"}, "$set": {"last_active_role": "shop_admin", "updated_at": now}},
    )
    database.users.update_one(
        {"id": owner_b["id"]},
        {"$addToSet": {"roles": "shop_admin"}, "$set": {"last_active_role": "shop_admin", "updated_at": now}},
    )
    database.users.update_one(
        {"id": worker["id"]},
        {"$addToSet": {"roles": "employee"}, "$set": {"last_active_role": "employee", "updated_at": now}},
    )
    database.users.update_one(
        {"id": stranger["id"]},
        {"$addToSet": {"roles": "employee"}, "$set": {"last_active_role": "employee", "updated_at": now}},
    )

    shop_a = database.shops.find_one({"qa_tag": qa_tag, "slot": "A"}, {"_id": 0})
    if not shop_a:
        shop_a = {
            "id": str(uuid.uuid4()),
            "name": "QA Workforce Shop A",
            "owner_id": owner_a["id"],
            "owner_name": owner_a["name"],
            "owner_phone": owner_a["phone"],
            "status": "active",
            "timezone": "Asia/Kolkata",
            "qa_tag": qa_tag,
            "slot": "A",
            "created_at": now,
            "updated_at": now,
        }
        database.shops.insert_one(shop_a.copy())
    else:
        database.shops.update_one(
            {"id": shop_a["id"]},
            {
                "$set": {
                    "owner_id": owner_a["id"],
                    "owner_name": owner_a["name"],
                    "owner_phone": owner_a["phone"],
                    "status": "active",
                    "timezone": "Asia/Kolkata",
                    "updated_at": now,
                }
            },
        )

    shop_b = database.shops.find_one({"qa_tag": qa_tag, "slot": "B"}, {"_id": 0})
    if not shop_b:
        shop_b = {
            "id": str(uuid.uuid4()),
            "name": "QA Workforce Shop B",
            "owner_id": owner_b["id"],
            "owner_name": owner_b["name"],
            "owner_phone": owner_b["phone"],
            "status": "active",
            "timezone": "Asia/Kolkata",
            "qa_tag": qa_tag,
            "slot": "B",
            "created_at": now,
            "updated_at": now,
        }
        database.shops.insert_one(shop_b.copy())
    else:
        database.shops.update_one(
            {"id": shop_b["id"]},
            {
                "$set": {
                    "owner_id": owner_b["id"],
                    "owner_name": owner_b["name"],
                    "owner_phone": owner_b["phone"],
                    "status": "active",
                    "timezone": "Asia/Kolkata",
                    "updated_at": now,
                }
            },
        )

    # Customer connected to both QA shops for controlled task/booking creation.
    database.users.update_one(
        {"id": customer["id"]},
        {
            "$addToSet": {"connected_shops": {"$each": [shop_a["id"], shop_b["id"]}},
            "$set": {"current_shop_id": shop_b["id"], "updated_at": now},
        },
    )

    tank = database.user_tanks.find_one({"user_id": customer["id"], "qa_tag": qa_tag}, {"_id": 0})
    if not tank:
        tank = {
            "id": str(uuid.uuid4()),
            "user_id": customer["id"],
            "name": "QA Workforce Tank",
            "size": "120L",
            "fish": "Tetra",
            "notes": "QA customer note for workforce",
            "qa_tag": qa_tag,
            "created_at": now,
            "updated_at": now,
        }
        database.user_tanks.insert_one(tank.copy())

    state = {
        "db": database,
        "qa_tag": qa_tag,
        "super_admin": {"token": super_token, "user": super_user},
        "people": people,
        "shop_a": shop_a,
        "shop_b": shop_b,
        "tank": tank,
        "transfer_invite": None,
        "open_old_task_id": None,
        "completed_old_task_id": None,
        "linked_task_id": None,
        "linked_booking_id": None,
    }

    yield state

    # Post-test cleanup: deactivate QA staff memberships and suspend QA shops to avoid phantom staff.
    for shop in [shop_a, shop_b]:
        owner_key = "owner_a" if shop["slot"] == "A" else "owner_b"
        owner_token = people[owner_key]["token"]
        listed = requests.get(
            f"{BASE_URL}/api/staff",
            headers=_headers(owner_token, shop["id"]),
            params={"page_size": 100},
            timeout=30,
        )
        if listed.status_code == 200:
            for member in listed.json().get("staff", []):
                if member.get("staff_phone") in {QA["worker"]["phone"], QA["stranger"]["phone"]} and member.get("status") == "active":
                    requests.patch(
                        f"{BASE_URL}/api/staff/{member['id']}/deactivate",
                        headers=_headers(owner_token, shop["id"]),
                        json={"reason": "iteration20_cleanup"},
                        timeout=30,
                    )
        state["db"].shops.update_one({"id": shop["id"]}, {"$set": {"status": "suspended", "updated_at": datetime.now(timezone.utc).isoformat()}})


class TestIteration20WorkforceDeep:
    def test_01_fixture_accounts_and_shops_exist(self, qa_state):
        """QA fixtures are disposable, isolated, and not tied to real repaired ownership."""
        assert qa_state["shop_a"]["owner_phone"] == QA["owner_a"]["phone"]
        assert qa_state["shop_b"]["owner_phone"] == QA["owner_b"]["phone"]
        assert qa_state["shop_a"]["status"] == "active"
        assert qa_state["shop_b"]["status"] == "active"

    def test_02_invitation_wrong_person_denied_then_accept_and_reaccept_idempotent(self, qa_state):
        """Invite worker, deny stranger acceptance, then worker accepts and re-accept is idempotent."""
        owner_token = qa_state["people"]["owner_a"]["token"]
        worker_phone = QA["worker"]["phone"]
        invite = _invite(owner_token, qa_state["shop_a"]["id"], worker_phone)

        wrong = requests.post(
            f"{BASE_URL}/api/staff-invitations/{invite['id']}/accept",
            headers=_headers(qa_state["people"]["stranger"]["token"]),
            timeout=30,
        )
        assert wrong.status_code == 404, wrong.text

        accepted = requests.post(
            f"{BASE_URL}/api/staff-invitations/{invite['id']}/accept",
            headers=_headers(qa_state["people"]["worker"]["token"]),
            timeout=30,
        )
        assert accepted.status_code == 200, accepted.text

        accepted_again = requests.post(
            f"{BASE_URL}/api/staff-invitations/{invite['id']}/accept",
            headers=_headers(qa_state["people"]["worker"]["token"]),
            timeout=30,
        )
        assert accepted_again.status_code == 200, accepted_again.text

        memberships = requests.get(
            f"{BASE_URL}/api/staff/my/membership",
            headers=_headers(qa_state["people"]["worker"]["token"]),
            timeout=30,
        )
        assert memberships.status_code == 200, memberships.text
        active = [m for m in memberships.json().get("memberships", []) if m.get("status") == "active"]
        assert len(active) == 1
        assert active[0]["shop_id"] == qa_state["shop_a"]["id"]

    def test_03_transfer_accept_ends_old_membership_preserves_history_and_unassigns_open_work(self, qa_state):
        """Transfer to new QA shop keeps one active membership and returns old unfinished tasks."""
        owner_a_token = qa_state["people"]["owner_a"]["token"]
        owner_b_token = qa_state["people"]["owner_b"]["token"]
        worker_id = qa_state["people"]["worker"]["user"]["id"]

        today = datetime.now(timezone.utc).date().isoformat()
        old_date = (datetime.now(timezone.utc) - timedelta(days=35)).date().isoformat()

        open_item = _create_work_item(
            owner_a_token,
            qa_state["shop_a"]["id"],
            qa_state["people"]["customer"]["user"]["id"],
            today,
            "ITER20_OPEN_BEFORE_TRANSFER",
            tank_id=qa_state["tank"]["id"],
        )
        _assign(owner_a_token, qa_state["shop_a"]["id"], open_item["id"], worker_id)
        qa_state["open_old_task_id"] = open_item["id"]

        completed_item = _create_work_item(
            owner_a_token,
            qa_state["shop_a"]["id"],
            qa_state["people"]["customer"]["user"]["id"],
            old_date,
            "ITER20_COMPLETED_OLD_SHOP",
            tank_id=qa_state["tank"]["id"],
        )
        _assign(owner_a_token, qa_state["shop_a"]["id"], completed_item["id"], worker_id)
        qa_state["completed_old_task_id"] = completed_item["id"]

        to_prog = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{completed_item['id']}/status",
            headers=_headers(qa_state["people"]["worker"]["token"], qa_state["shop_a"]["id"]),
            json={"status": "in_progress", "notes": "complete-old-before-transfer"},
            timeout=30,
        )
        assert to_prog.status_code == 200, to_prog.text

        to_done = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{completed_item['id']}/status",
            headers=_headers(qa_state["people"]["worker"]["token"], qa_state["shop_a"]["id"]),
            json={"status": "completed", "notes": "done-old-before-transfer"},
            timeout=30,
        )
        assert to_done.status_code == 200, to_done.text

        note_day = datetime.now(timezone.utc).date().isoformat()
        note_put = requests.put(
            f"{BASE_URL}/api/workforce/notes/{worker_id}/{note_day}",
            headers=_headers(owner_a_token, qa_state["shop_a"]["id"]),
            json={"note": "ITER20 manager note shop A"},
            timeout=30,
        )
        assert note_put.status_code == 200, note_put.text

        invite_b = _invite(owner_b_token, qa_state["shop_b"]["id"], QA["worker"]["phone"])
        qa_state["transfer_invite"] = invite_b["id"]
        accept_b = requests.post(
            f"{BASE_URL}/api/staff-invitations/{invite_b['id']}/accept",
            headers=_headers(qa_state["people"]["worker"]["token"]),
            timeout=30,
        )
        assert accept_b.status_code == 200, accept_b.text

        memberships = requests.get(
            f"{BASE_URL}/api/staff/my/membership",
            headers=_headers(qa_state["people"]["worker"]["token"]),
            timeout=30,
        )
        assert memberships.status_code == 200, memberships.text
        relevant = [m for m in memberships.json().get("memberships", []) if m.get("shop_id") in {qa_state["shop_a"]["id"], qa_state["shop_b"]["id"]}]
        active = [m for m in relevant if m.get("status") == "active"]
        inactive = [m for m in relevant if m.get("status") == "inactive"]
        assert len(active) == 1 and active[0]["shop_id"] == qa_state["shop_b"]["id"]
        assert any(m.get("shop_id") == qa_state["shop_a"]["id"] and m.get("left_at") for m in inactive)

        old_open = requests.get(
            f"{BASE_URL}/api/work-items/{open_item['id']}",
            headers=_headers(owner_a_token, qa_state["shop_a"]["id"]),
            timeout=30,
        )
        assert old_open.status_code == 200, old_open.text
        payload = old_open.json()
        assert payload.get("status") == "pending_assignment"
        assert payload.get("staff_assignments") == []

        old_done = requests.get(
            f"{BASE_URL}/api/work-items/{completed_item['id']}",
            headers=_headers(owner_a_token, qa_state["shop_a"]["id"]),
            timeout=30,
        )
        assert old_done.status_code == 200, old_done.text
        assert old_done.json().get("status") == "completed"

    def test_04_concurrent_accept_results_safe_and_finally_single_active(self, qa_state):
        """Concurrent accept calls should not create multiple active memberships."""
        owner_a_token = qa_state["people"]["owner_a"]["token"]
        worker_token = qa_state["people"]["worker"]["token"]
        invite = _invite(owner_a_token, qa_state["shop_a"]["id"], QA["worker"]["phone"])
        invite_id = invite["id"]

        def hit_accept():
            r = requests.post(
                f"{BASE_URL}/api/staff-invitations/{invite_id}/accept",
                headers=_headers(worker_token),
                timeout=30,
            )
            return r.status_code

        with ThreadPoolExecutor(max_workers=2) as ex:
            statuses = list(ex.map(lambda _: hit_accept(), [0, 1]))

        assert all(code in {200, 404, 409} for code in statuses), statuses

        memberships = requests.get(
            f"{BASE_URL}/api/staff/my/membership",
            headers=_headers(worker_token),
            timeout=30,
        )
        assert memberships.status_code == 200, memberships.text
        active = [m for m in memberships.json().get("memberships", []) if m.get("status") == "active"]
        assert len(active) == 1

    def test_05_associated_shop_id_alone_cannot_list_tasks_or_validate(self, qa_state):
        """Legacy associated_shop_id fallback must not bypass active membership checks."""
        db = qa_state["db"]
        stranger = qa_state["people"]["stranger"]["user"]
        owner_b_token = qa_state["people"]["owner_b"]["token"]

        db.shop_staff.update_many(
            {"staff_id": stranger["id"], "shop_id": qa_state["shop_b"]["id"]},
            {"$set": {"status": "inactive", "left_at": datetime.now(timezone.utc).isoformat()}},
        )
        db.users.update_one(
            {"id": stranger["id"]},
            {"$set": {"associated_shop_id": qa_state["shop_b"]["id"], "last_active_role": "employee"}},
        )

        stranger_token, _ = _login({"phone": QA["stranger"]["phone"], "pin": QA["stranger"]["pin"]})
        tasks = requests.get(
            f"{BASE_URL}/api/staff/my/tasks",
            headers=_headers(stranger_token, qa_state["shop_b"]["id"]),
            timeout=30,
        )
        assert tasks.status_code == 403, tasks.text

        validate = requests.get(
            f"{BASE_URL}/api/staff/validate/{stranger['id']}",
            headers=_headers(owner_b_token, qa_state["shop_b"]["id"]),
            timeout=30,
        )
        assert validate.status_code == 200, validate.text
        assert validate.json().get("valid") is False

    def test_06_task_status_reasons_and_old_completed_reopen_any_day(self, qa_state):
        """Assigned staff can correct old tasks any time; four not-completed reasons accepted."""
        owner_b_token = qa_state["people"]["owner_b"]["token"]
        worker_token = qa_state["people"]["worker"]["token"]
        worker_id = qa_state["people"]["worker"]["user"]["id"]
        customer_id = qa_state["people"]["customer"]["user"]["id"]
        shop_id = qa_state["shop_b"]["id"]
        today = datetime.now(timezone.utc).date().isoformat()

        # Ensure worker is active in Shop B for this block.
        invite = _invite(owner_b_token, shop_id, QA["worker"]["phone"])
        accepted = requests.post(
            f"{BASE_URL}/api/staff-invitations/{invite['id']}/accept",
            headers=_headers(worker_token),
            timeout=30,
        )
        assert accepted.status_code == 200, accepted.text

        reasons = ["customer_unavailable", "fish_sick", "material_unavailable", "access_issue"]
        for reason in reasons:
            wi = _create_work_item(
                owner_b_token,
                shop_id,
                customer_id,
                today,
                f"ITER20_REASON_{reason}",
                tank_id=qa_state["tank"]["id"],
            )
            _assign(owner_b_token, shop_id, wi["id"], worker_id)

            start = requests.patch(
                f"{BASE_URL}/api/staff/my/tasks/{wi['id']}/status",
                headers=_headers(worker_token, shop_id),
                json={"status": "in_progress", "notes": f"start {reason}"},
                timeout=30,
            )
            assert start.status_code == 200, start.text

            finish = requests.patch(
                f"{BASE_URL}/api/staff/my/tasks/{wi['id']}/status",
                headers=_headers(worker_token, shop_id),
                json={"status": "not_completed", "completion_reason": reason, "notes": f"reason {reason}"},
                timeout=30,
            )
            assert finish.status_code == 200, finish.text

        old_day = (datetime.now(timezone.utc) - timedelta(days=65)).date().isoformat()
        old_item = _create_work_item(
            owner_b_token,
            shop_id,
            customer_id,
            old_day,
            "ITER20_OLD_REOPEN",
            tank_id=qa_state["tank"]["id"],
        )
        _assign(owner_b_token, shop_id, old_item["id"], worker_id)

        for status in ["in_progress", "completed", "in_progress"]:
            res = requests.patch(
                f"{BASE_URL}/api/staff/my/tasks/{old_item['id']}/status",
                headers=_headers(worker_token, shop_id),
                json={"status": status, "notes": f"ITER20 {status}"},
                timeout=30,
            )
            assert res.status_code == 200, res.text

        detail = requests.get(
            f"{BASE_URL}/api/staff/my/tasks/{old_item['id']}",
            headers=_headers(worker_token, shop_id),
            timeout=30,
        )
        assert detail.status_code == 200, detail.text
        assert detail.json().get("status") == "in_progress"

    def test_07_only_current_assignee_can_change_status_and_previous_is_denied(self, qa_state):
        """Current assignee can update; another active staff user is denied."""
        owner_b_token = qa_state["people"]["owner_b"]["token"]
        worker = qa_state["people"]["worker"]
        stranger = qa_state["people"]["stranger"]
        shop_id = qa_state["shop_b"]["id"]
        customer_id = qa_state["people"]["customer"]["user"]["id"]
        today = datetime.now(timezone.utc).date().isoformat()

        # Bring stranger as active member via invitation consent.
        invite_s = _invite(owner_b_token, shop_id, QA["stranger"]["phone"])
        accepted_s = requests.post(
            f"{BASE_URL}/api/staff-invitations/{invite_s['id']}/accept",
            headers=_headers(stranger["token"]),
            timeout=30,
        )
        assert accepted_s.status_code == 200, accepted_s.text

        wi = _create_work_item(owner_b_token, shop_id, customer_id, today, "ITER20_CURRENT_ASSIGNEE_ONLY", tank_id=qa_state["tank"]["id"])
        _assign(owner_b_token, shop_id, wi["id"], worker["user"]["id"])

        worker_ok = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wi['id']}/status",
            headers=_headers(worker["token"], shop_id),
            json={"status": "in_progress", "notes": "worker can start"},
            timeout=30,
        )
        assert worker_ok.status_code == 200, worker_ok.text

        # Reassign to stranger: worker becomes previous assignee and must be denied.
        _assign(owner_b_token, shop_id, wi["id"], stranger["user"]["id"])
        denied = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wi['id']}/status",
            headers=_headers(worker["token"], shop_id),
            json={"status": "completed", "notes": "old assignee should fail"},
            timeout=30,
        )
        assert denied.status_code == 404, denied.text

    def test_08_linked_booking_status_and_audit_updates_with_task_status(self, qa_state):
        """Task status transitions should sync linked booking status + status history audit."""
        db = qa_state["db"]
        owner_b_token = qa_state["people"]["owner_b"]["token"]
        worker_token = qa_state["people"]["worker"]["token"]
        worker_id = qa_state["people"]["worker"]["user"]["id"]
        customer = qa_state["people"]["customer"]["user"]
        shop_id = qa_state["shop_b"]["id"]

        booking_id = str(uuid.uuid4())
        qa_state["linked_booking_id"] = booking_id
        date_value = datetime.now(timezone.utc).date().isoformat()
        db.bookings.update_one(
            {"id": booking_id},
            {
                "$set": {
                    "id": booking_id,
                    "shop_id": shop_id,
                    "user_id": customer["id"],
                    "user_name": customer["name"],
                    "user_phone": customer["phone"],
                    "tank_id": qa_state["tank"]["id"],
                    "service_address": "QA Address",
                    "snapshot_service_name": "QA Service",
                    "status": "requested",
                    "date": date_value,
                    "time_slot": "10:00 AM",
                    "status_history": [],
                    "qa_tag": qa_state["qa_tag"],
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            },
            upsert=True,
        )

        wi = _create_work_item(
            owner_b_token,
            shop_id,
            customer["id"],
            date_value,
            "ITER20_LINKED_BOOKING",
            booking_id=booking_id,
            tank_id=qa_state["tank"]["id"],
        )
        qa_state["linked_task_id"] = wi["id"]
        _assign(owner_b_token, shop_id, wi["id"], worker_id)

        to_progress = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wi['id']}/status",
            headers=_headers(worker_token, shop_id),
            json={"status": "in_progress", "notes": "ITER20 linked progress"},
            timeout=30,
        )
        assert to_progress.status_code == 200, to_progress.text

        to_done = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wi['id']}/status",
            headers=_headers(worker_token, shop_id),
            json={"status": "completed", "notes": "ITER20 linked done"},
            timeout=30,
        )
        assert to_done.status_code == 200, to_done.text

        booking = db.bookings.find_one({"id": booking_id}, {"_id": 0})
        assert booking and booking.get("status") == "completed"
        history = booking.get("status_history", [])
        assert any(h.get("new_status") == "in_progress" for h in history)
        assert any(h.get("new_status") == "completed" and h.get("changed_by") == worker_id for h in history)

    def test_09_attendance_server_time_only_duplicate_rejected_multiple_cycles(self, qa_state):
        """Attendance check-in/out uses server time and blocks duplicate events."""
        worker_token = qa_state["people"]["worker"]["token"]
        shop_id = qa_state["shop_b"]["id"]

        today = requests.get(f"{BASE_URL}/api/attendance/my/today", headers=_headers(worker_token, shop_id), timeout=30)
        assert today.status_code == 200, today.text
        if today.json().get("currently_checked_in"):
            requests.post(f"{BASE_URL}/api/attendance/check-out", headers=_headers(worker_token, shop_id), timeout=30)

        check_in = requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_headers(worker_token, shop_id),
            json={"client_time": "1999-01-01T00:00:00Z"},
            timeout=30,
        )
        assert check_in.status_code == 200, check_in.text
        in_time = datetime.fromisoformat(check_in.json()["check_in_time"].replace("Z", "+00:00"))
        assert abs((datetime.now(timezone.utc) - in_time).total_seconds()) < 180

        duplicate_in = requests.post(f"{BASE_URL}/api/attendance/check-in", headers=_headers(worker_token, shop_id), timeout=30)
        assert duplicate_in.status_code == 400, duplicate_in.text

        out_one = requests.post(f"{BASE_URL}/api/attendance/check-out", headers=_headers(worker_token, shop_id), timeout=30)
        assert out_one.status_code == 200, out_one.text

        # second cycle
        in_two = requests.post(f"{BASE_URL}/api/attendance/check-in", headers=_headers(worker_token, shop_id), timeout=30)
        assert in_two.status_code == 200, in_two.text
        out_two = requests.post(f"{BASE_URL}/api/attendance/check-out", headers=_headers(worker_token, shop_id), timeout=30)
        assert out_two.status_code == 200, out_two.text

        duplicate_out = requests.post(f"{BASE_URL}/api/attendance/check-out", headers=_headers(worker_token, shop_id), timeout=30)
        assert duplicate_out.status_code == 400, duplicate_out.text

    def test_10_owner_note_worker_home_calendar_leave_and_report_integration(self, qa_state):
        """Owner note, leave lifecycle, and report rows integrate for the same QA worker/shop."""
        owner_b_token = qa_state["people"]["owner_b"]["token"]
        worker_token = qa_state["people"]["worker"]["token"]
        worker_id = qa_state["people"]["worker"]["user"]["id"]
        shop_id = qa_state["shop_b"]["id"]
        today = datetime.now(timezone.utc).date().isoformat()

        note = requests.put(
            f"{BASE_URL}/api/workforce/notes/{worker_id}/{today}",
            headers=_headers(owner_b_token, shop_id),
            json={"note": "ITER20 OWNER DAILY NOTE"},
            timeout=30,
        )
        assert note.status_code == 200, note.text
        assert note.json().get("note") == "ITER20 OWNER DAILY NOTE"

        home = requests.get(f"{BASE_URL}/api/workforce/my/home", headers=_headers(worker_token, shop_id), timeout=30)
        assert home.status_code == 200, home.text
        assert home.json().get("daily_note") == "ITER20 OWNER DAILY NOTE"

        cal = requests.get(
            f"{BASE_URL}/api/workforce/my/calendar",
            headers=_headers(worker_token, shop_id),
            params={"start_date": today, "end_date": today},
            timeout=30,
        )
        assert cal.status_code == 200, cal.text
        day_row = cal.json().get("days", [])[0]
        assert day_row.get("daily_note") == "ITER20 OWNER DAILY NOTE"

        reasons = ["sick", "personal", "holiday"]
        created_request_ids = []
        for idx, reason in enumerate(reasons, start=1):
            leave_day = (datetime.now(timezone.utc).date() + timedelta(days=idx)).isoformat()
            req = requests.post(
                f"{BASE_URL}/api/workforce/my/leave",
                headers=_headers(worker_token, shop_id),
                json={"date": leave_day, "reason": reason},
                timeout=30,
            )
            assert req.status_code == 200, req.text
            created_request_ids.append(req.json()["id"])

        pending = requests.get(f"{BASE_URL}/api/workforce/leave", headers=_headers(owner_b_token, shop_id), timeout=30)
        assert pending.status_code == 200, pending.text
        pending_ids = {row["id"] for row in pending.json()}
        assert set(created_request_ids).issubset(pending_ids)

        for rid in created_request_ids:
            approved = requests.patch(
                f"{BASE_URL}/api/workforce/leave/{rid}",
                headers=_headers(owner_b_token, shop_id),
                json={"status": "approved"},
                timeout=30,
            )
            assert approved.status_code == 200, approved.text
            assert approved.json().get("status") == "approved"

        my_leave = requests.get(f"{BASE_URL}/api/workforce/my/leave", headers=_headers(worker_token, shop_id), timeout=30)
        assert my_leave.status_code == 200, my_leave.text
        mine = {row["id"]: row for row in my_leave.json()}
        for rid in created_request_ids:
            assert mine[rid]["status"] == "approved"

        daily_report = requests.get(
            f"{BASE_URL}/api/workforce/report",
            headers=_headers(owner_b_token, shop_id),
            params={"start_date": today, "end_date": today},
            timeout=30,
        )
        assert daily_report.status_code == 200, daily_report.text
        rows = daily_report.json().get("rows", [])
        worker_rows = [r for r in rows if r.get("staff_id") == worker_id and r.get("date") == today]
        assert worker_rows, rows
        assert worker_rows[0].get("daily_note") == "ITER20 OWNER DAILY NOTE"
        assert isinstance(worker_rows[0].get("progress"), (int, float))

        period_report = requests.get(
            f"{BASE_URL}/api/workforce/report",
            headers=_headers(owner_b_token, shop_id),
            params={
                "start_date": (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat(),
                "end_date": today,
                "staff_id": worker_id,
            },
            timeout=30,
        )
        assert period_report.status_code == 200, period_report.text
        assert period_report.json().get("rows")
        assert period_report.json().get("summary", {}).get("tasks_total") >= 0

    def test_11_cross_shop_note_leave_report_denials(self, qa_state):
        """Cross-shop owner access must be denied for notes/leaves/reports."""
        owner_a_token = qa_state["people"]["owner_a"]["token"]
        worker_id = qa_state["people"]["worker"]["user"]["id"]
        today = datetime.now(timezone.utc).date().isoformat()

        note_denied = requests.put(
            f"{BASE_URL}/api/workforce/notes/{worker_id}/{today}",
            headers=_headers(owner_a_token, qa_state["shop_a"]["id"]),
            json={"note": "cross-shop should fail"},
            timeout=30,
        )
        assert note_denied.status_code == 404, note_denied.text

        leave_denied = requests.get(
            f"{BASE_URL}/api/workforce/leave",
            headers=_headers(owner_a_token, qa_state["shop_a"]["id"]),
            timeout=30,
        )
        assert leave_denied.status_code == 200, leave_denied.text
        assert all(item.get("shop_id") == qa_state["shop_a"]["id"] for item in leave_denied.json())

        report_denied = requests.get(
            f"{BASE_URL}/api/workforce/report",
            headers=_headers(owner_a_token, qa_state["shop_a"]["id"]),
            params={"start_date": today, "end_date": today, "staff_id": worker_id},
            timeout=30,
        )
        assert report_denied.status_code == 404, report_denied.text


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])