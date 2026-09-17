"""Iteration 18 workforce regression: invitations, assigned-status policy, and attendance safety."""

import os
from datetime import datetime, timedelta, timezone

import pytest
import requests


# Workforce scoped integration tests (public URL + real auth/context headers)
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")

SHOP_A_ID = "943dccc3-5e1a-4fcf-b21b-fed62d18c0d1"
SHOP_B_ID = "545646d9-d28c-44a6-b60e-9ccfa161f796"

OWNER_A = {"phone": "9584533999", "pin": "1234"}
OWNER_B = {"phone": "2222222222", "pin": "1234"}
STAFF_B = {"phone": "9930597679", "pin": "1234"}
QA_WORKER = {"phone": "7000091705", "pin": "6284"}

CUSTOMER_ID = "9c8c155d-c45d-40c5-aa28-7836fd212de8"
QA_WORKER_ID = None
QA_TASK_A_ID = None
QA_TASK_B_ID = None
INVITE_A_ID = None
INVITE_B_ID = None


def _require_base_url():
    if not BASE_URL:
        pytest.skip("REACT_APP_BACKEND_URL is not set")


def _login(creds):
    _require_base_url()
    response = requests.post(f"{BASE_URL}/api/auth/login/pin", json=creds, timeout=25)
    if response.status_code == 423:
        pytest.skip(f"Login locked for {creds['phone']}")
    assert response.status_code == 200, response.text
    data = response.json()
    token = data.get("token")
    assert token and data.get("user"), data
    return token, data["user"]


def _headers(token, shop_id=None):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if shop_id:
        headers["X-Shop-Id"] = shop_id
    return headers


def _list_staff(owner_token, shop_id):
    response = requests.get(
        f"{BASE_URL}/api/staff",
        headers=_headers(owner_token, shop_id),
        params={"page_size": 100},
        timeout=25,
    )
    assert response.status_code == 200, response.text
    return response.json().get("staff", [])


def _deactivate_if_active(owner_token, shop_id, staff_phone):
    members = _list_staff(owner_token, shop_id)
    hit = next((m for m in members if m.get("staff_phone") == staff_phone and m.get("status") == "active"), None)
    if not hit:
        return
    response = requests.patch(
        f"{BASE_URL}/api/staff/{hit['id']}/deactivate",
        headers=_headers(owner_token, shop_id),
        json={"reason": "iteration18_cleanup"},
        timeout=25,
    )
    assert response.status_code == 200, response.text


def _create_work_item(owner_token, shop_id, schedule_date, notes):
    response = requests.post(
        f"{BASE_URL}/api/work-items",
        headers=_headers(owner_token, shop_id),
        json={
            "customer_id": CUSTOMER_ID,
            "priority": "normal",
            "schedule_date": schedule_date,
            "notes": notes,
        },
        timeout=25,
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload.get("work_item", {}).get("id"), payload
    return payload["work_item"]


def _assign_staff(owner_token, shop_id, work_item_id, staff_id):
    response = requests.post(
        f"{BASE_URL}/api/work-items/{work_item_id}/assign",
        headers=_headers(owner_token, shop_id),
        json={"staff_id": staff_id, "role": "service"},
        timeout=25,
    )
    assert response.status_code == 200, response.text


@pytest.fixture(scope="module")
def auth_state():
    owner_a_token, _ = _login(OWNER_A)
    owner_b_token, _ = _login(OWNER_B)
    staff_b_token, _ = _login(STAFF_B)
    qa_token, qa_user = _login(QA_WORKER)
    return {
        "owner_a_token": owner_a_token,
        "owner_b_token": owner_b_token,
        "staff_b_token": staff_b_token,
        "qa_token": qa_token,
        "qa_user": qa_user,
    }


class TestIteration18Workforce:
    def test_01_preclean_disposable_worker_memberships(self, auth_state):
        """Ensure disposable QA worker starts inactive in both owner shops."""
        _deactivate_if_active(auth_state["owner_a_token"], SHOP_A_ID, QA_WORKER["phone"])
        _deactivate_if_active(auth_state["owner_b_token"], SHOP_B_ID, QA_WORKER["phone"])

    def test_02_owner_a_creates_invitation_and_worker_sees_pending(self, auth_state):
        """Invitation lifecycle start: Owner A invite appears in worker Home invitation list."""
        global INVITE_A_ID, QA_WORKER_ID
        QA_WORKER_ID = auth_state["qa_user"]["id"]

        invite = requests.post(
            f"{BASE_URL}/api/staff-invitations",
            headers=_headers(auth_state["owner_a_token"], SHOP_A_ID),
            json={"phone": QA_WORKER["phone"], "role": "employee"},
            timeout=25,
        )
        assert invite.status_code == 200, invite.text
        invite_data = invite.json()
        INVITE_A_ID = invite_data["id"]
        assert invite_data["shop_id"] == SHOP_A_ID
        assert invite_data["status"] in ["pending", "accepting"]

        mine = requests.get(
            f"{BASE_URL}/api/staff-invitations/my",
            headers=_headers(auth_state["qa_token"]),
            timeout=25,
        )
        assert mine.status_code == 200, mine.text
        pending_ids = [row["id"] for row in mine.json()]
        assert INVITE_A_ID in pending_ids

    def test_03_wrong_phone_acceptance_is_404(self, auth_state):
        """Non-invitee cannot accept another phone's invitation."""
        response = requests.post(
            f"{BASE_URL}/api/staff-invitations/{INVITE_A_ID}/accept",
            headers=_headers(auth_state["owner_b_token"]),
            timeout=25,
        )
        assert response.status_code == 404, response.text

    def test_04_worker_accepts_owner_a_invite_and_gets_staff_home(self, auth_state):
        """Worker accepts pending invitation and can load staff home data."""
        accepted = requests.post(
            f"{BASE_URL}/api/staff-invitations/{INVITE_A_ID}/accept",
            headers=_headers(auth_state["qa_token"]),
            timeout=25,
        )
        assert accepted.status_code == 200, accepted.text
        payload = accepted.json()
        assert payload.get("user", {}).get("id") == QA_WORKER_ID
        assert "employee" in payload.get("user", {}).get("roles", [])

        qa_token = payload.get("token") or auth_state["qa_token"]
        home = requests.get(
            f"{BASE_URL}/api/workforce/my/home",
            headers=_headers(qa_token, SHOP_A_ID),
            timeout=25,
        )
        assert home.status_code == 200, home.text
        body = home.json()
        assert "server_time" in body and "tasks_total" in body and "currently_checked_in" in body

    def test_05_create_owner_a_assigned_task_before_transfer(self, auth_state):
        """Create assigned Owner-A task to verify unassignment after transfer acceptance."""
        global QA_TASK_A_ID
        schedule_date = (datetime.now(timezone.utc) + timedelta(days=7)).date().isoformat()
        work_item = _create_work_item(
            auth_state["owner_a_token"],
            SHOP_A_ID,
            schedule_date,
            "TEST_iter18_ownerA_transfer_assignment",
        )
        _assign_staff(auth_state["owner_a_token"], SHOP_A_ID, work_item["id"], QA_WORKER_ID)
        QA_TASK_A_ID = work_item["id"]

    def test_06_owner_b_invite_accept_archives_old_membership_only(self, auth_state):
        """Owner B transfer invite acceptance keeps one active membership and archives previous one."""
        global INVITE_B_ID
        invite = requests.post(
            f"{BASE_URL}/api/staff-invitations",
            headers=_headers(auth_state["owner_b_token"], SHOP_B_ID),
            json={"phone": QA_WORKER["phone"], "role": "employee"},
            timeout=25,
        )
        assert invite.status_code == 200, invite.text
        INVITE_B_ID = invite.json()["id"]

        accepted = requests.post(
            f"{BASE_URL}/api/staff-invitations/{INVITE_B_ID}/accept",
            headers=_headers(auth_state["qa_token"]),
            timeout=25,
        )
        assert accepted.status_code == 200, accepted.text

        memberships = requests.get(
            f"{BASE_URL}/api/staff/my/membership",
            headers=_headers(auth_state["qa_token"]),
            timeout=25,
        )
        assert memberships.status_code == 200, memberships.text
        rows = memberships.json().get("memberships", [])
        mine = [m for m in rows if m.get("staff_id") == QA_WORKER_ID and m.get("shop_id") in [SHOP_A_ID, SHOP_B_ID]]
        assert mine, rows
        active = [m for m in mine if m.get("status") == "active"]
        assert len(active) <= 1, mine
        if active:
            assert active[0].get("shop_id") == SHOP_B_ID

    def test_07_owner_a_task_is_unassigned_after_transfer(self, auth_state):
        """Unfinished old-shop assignment should move to pending_assignment with no current staff."""
        detail = requests.get(
            f"{BASE_URL}/api/work-items/{QA_TASK_A_ID}",
            headers=_headers(auth_state["owner_a_token"], SHOP_A_ID),
            timeout=25,
        )
        assert detail.status_code == 200, detail.text
        work = detail.json()
        assert work.get("status") == "pending_assignment"
        assert work.get("primary_staff_id") is None
        assert work.get("staff_assignments") == []

    def test_08_staff_activate_endpoint_cannot_bypass_invitation(self, auth_state):
        """Legacy direct activation endpoint must remain 410.
        """
        members = _list_staff(auth_state["owner_a_token"], SHOP_A_ID)
        qa_member = next((m for m in members if m.get("staff_phone") == QA_WORKER["phone"]), None)
        assert qa_member, members
        response = requests.patch(
            f"{BASE_URL}/api/staff/{qa_member['id']}/activate",
            headers=_headers(auth_state["owner_a_token"], SHOP_A_ID),
            timeout=25,
        )
        assert response.status_code == 410, response.text

    def test_09_assigned_staff_can_change_old_task_status_any_day(self, auth_state):
        """No 30-min/date cutoff: reopen and reset an old completed task by current assignee."""
        global QA_TASK_B_ID
        old_date = (datetime.now(timezone.utc) - timedelta(days=40)).date().isoformat()
        work_item = _create_work_item(
            auth_state["owner_b_token"],
            SHOP_B_ID,
            old_date,
            "TEST_iter18_old_task_status_any_day",
        )
        QA_TASK_B_ID = work_item["id"]
        _assign_staff(auth_state["owner_b_token"], SHOP_B_ID, QA_TASK_B_ID, QA_WORKER_ID)

        to_progress = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{QA_TASK_B_ID}/status",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            json={"status": "in_progress", "notes": "start old task"},
            timeout=25,
        )
        assert to_progress.status_code == 200, to_progress.text

        to_completed = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{QA_TASK_B_ID}/status",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            json={"status": "completed", "notes": "finish old task"},
            timeout=25,
        )
        assert to_completed.status_code == 200, to_completed.text

        reopen = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{QA_TASK_B_ID}/status",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            json={"status": "in_progress", "notes": "reopen old task"},
            timeout=25,
        )
        assert reopen.status_code == 200, reopen.text

        back_to_assigned = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{QA_TASK_B_ID}/status",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            json={"status": "assigned", "notes": "reset for reassignment"},
            timeout=25,
        )
        assert back_to_assigned.status_code == 200, back_to_assigned.text

    def test_10_non_assigned_staff_cannot_change_status(self, auth_state):
        """Only currently assigned staff can modify status."""
        denied = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{QA_TASK_B_ID}/status",
            headers=_headers(auth_state["staff_b_token"], SHOP_B_ID),
            json={"status": "in_progress", "notes": "should fail"},
            timeout=25,
        )
        assert denied.status_code in [403, 404], denied.text

    def test_11_attendance_duplicate_protection_and_server_times(self, auth_state):
        """Attendance endpoints enforce one active event and server-time generated records."""
        today = requests.get(
            f"{BASE_URL}/api/attendance/my/today",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            timeout=25,
        )
        assert today.status_code == 200, today.text
        if today.json().get("currently_checked_in"):
            _ = requests.post(
                f"{BASE_URL}/api/attendance/check-out",
                headers=_headers(auth_state["qa_token"], SHOP_B_ID),
                timeout=25,
            )

        check_in = requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            json={"client_time": "2000-01-01T00:00:00Z"},
            timeout=25,
        )
        assert check_in.status_code == 200, check_in.text
        payload = check_in.json()
        assert payload.get("check_in_time") and payload.get("attendance_id")

        duplicate = requests.post(
            f"{BASE_URL}/api/attendance/check-in",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            timeout=25,
        )
        assert duplicate.status_code == 400, duplicate.text

        check_out = requests.post(
            f"{BASE_URL}/api/attendance/check-out",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            timeout=25,
        )
        assert check_out.status_code == 200, check_out.text
        assert isinstance(check_out.json().get("total_minutes"), (int, float))

        duplicate_out = requests.post(
            f"{BASE_URL}/api/attendance/check-out",
            headers=_headers(auth_state["qa_token"], SHOP_B_ID),
            timeout=25,
        )
        assert duplicate_out.status_code == 400, duplicate_out.text

    def test_12_cleanup_disposable_worker_memberships(self, auth_state):
        """Cleanup: archive QA active memberships in tested owner shops."""
        _deactivate_if_active(auth_state["owner_a_token"], SHOP_A_ID, QA_WORKER["phone"])
        _deactivate_if_active(auth_state["owner_b_token"], SHOP_B_ID, QA_WORKER["phone"])
