"""
Task Assignment Workflow Integration Tests

Covers:
- Owner creates work item, assigns ACTIVE Shop A staff
- Cross-shop staff assignment blocked
- Inactive staff assignment blocked
- Staff can view assigned tasks (own shop only)
- Status transitions: assigned -> in_progress -> completed/not_completed
- Not Completed reason stored in completion_reason
- Staff recommendations only include active shop staff
- Cross-shop tenant isolation
"""
import os
import time
import uuid
import pytest
import requests

BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or "https://service-shop-11.preview.emergentagent.com").rstrip("/")

SHOP_A_ID = "943dccc3-5e1a-4fcf-b21b-fed62d18c0d1"
SHOP_B_ID = "545646d9-d28c-44a6-b60e-9ccfa161f796"
STAFF_A_ID = "8ef9baf3-f890-44a9-bed3-050a8179a4e0"
STAFF_B_ID = "775bbf29-ecae-457a-b9a9-5ddb87b73fb5"
CUSTOMER_ID = "9c8c155d-c45d-40c5-aa28-7836fd212de8"

OWNER_A = {"phone": "9584533999", "pin": "1234"}
OWNER_B = {"phone": "2222222222", "pin": "1234"}
STAFF_A = {"phone": "9115502224", "pin": "1234"}
STAFF_B = {"phone": "9930597679", "pin": "1234"}


def _login(creds):
    r = requests.post(f"{BASE_URL}/api/auth/login/pin", json=creds, timeout=20)
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    d = r.json()
    return d.get("token") or d.get("access_token")


def _hdr(token, shop_id=None):
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if shop_id:
        h["X-Shop-Id"] = shop_id
    return h


# ---------- Fixtures ----------

@pytest.fixture(scope="module")
def owner_a():
    return _login(OWNER_A)


@pytest.fixture(scope="module")
def owner_b():
    return _login(OWNER_B)


@pytest.fixture(scope="module")
def staff_a():
    return _login(STAFF_A)


@pytest.fixture(scope="module")
def staff_b():
    return _login(STAFF_B)


def _create_work_item(token, shop_id, notes="TEST_task_workflow"):
    # Use a future date to avoid daily quota issues across test runs
    from datetime import datetime, timedelta
    future_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    body = {
        "customer_id": CUSTOMER_ID,
        "priority": "normal",
        "notes": notes,
        "schedule_date": future_date,
    }
    r = requests.post(
        f"{BASE_URL}/api/work-items", json=body, headers=_hdr(token, shop_id), timeout=20
    )
    assert r.status_code == 200, f"Create work item failed: {r.status_code} {r.text}"
    return r.json()["work_item"]


# ---------- Owner creates work item ----------

class TestWorkItemCreation:
    def test_owner_a_creates_work_item(self, owner_a):
        wi = _create_work_item(owner_a, SHOP_A_ID)
        assert wi["shop_id"] == SHOP_A_ID
        assert "id" in wi
        assert wi.get("work_item_number", "").startswith("WI-")

    def test_owner_b_creates_work_item_in_own_shop(self, owner_b):
        wi = _create_work_item(owner_b, SHOP_B_ID)
        assert wi["shop_id"] == SHOP_B_ID


# ---------- Staff Assignment ----------

class TestStaffAssignment:
    def test_owner_a_assigns_active_shop_a_staff(self, owner_a):
        wi = _create_work_item(owner_a, SHOP_A_ID)
        r = requests.post(
            f"{BASE_URL}/api/work-items/{wi['id']}/assign",
            json={"staff_id": STAFF_A_ID, "role": "service"},
            headers=_hdr(owner_a, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 200, f"Assign failed: {r.status_code} {r.text}"
        data = r.json()
        # verify via GET
        g = requests.get(
            f"{BASE_URL}/api/work-items/{wi['id']}",
            headers=_hdr(owner_a, SHOP_A_ID),
            timeout=20,
        )
        assert g.status_code == 200
        assigned_ids = [a["staff_id"] for a in g.json().get("staff_assignments", [])]
        assert STAFF_A_ID in assigned_ids

    def test_cross_shop_assignment_blocked(self, owner_a):
        """Owner A creates work item in Shop A; assigning Staff B (Shop B) must fail."""
        wi = _create_work_item(owner_a, SHOP_A_ID)
        r = requests.post(
            f"{BASE_URL}/api/work-items/{wi['id']}/assign",
            json={"staff_id": STAFF_B_ID, "role": "service"},
            headers=_hdr(owner_a, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 400, f"Expected 400, got {r.status_code} {r.text}"
        assert "not active staff" in r.text.lower() or "staff" in r.text.lower()

    def test_inactive_staff_assignment_blocked(self, owner_a):
        """Deactivate Staff A, attempt to assign, then reactivate."""
        # find membership id
        r = requests.get(
            f"{BASE_URL}/api/staff",
            headers=_hdr(owner_a, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 200
        membership = next(
            (m for m in r.json()["staff"] if m["staff_id"] == STAFF_A_ID), None
        )
        assert membership, "Staff A membership must exist"
        mid = membership["id"]

        # deactivate
        d = requests.patch(
            f"{BASE_URL}/api/staff/{mid}/deactivate",
            json={"reason": "test"},
            headers=_hdr(owner_a, SHOP_A_ID),
            timeout=20,
        )
        assert d.status_code == 200, d.text

        try:
            wi = _create_work_item(owner_a, SHOP_A_ID)
            r = requests.post(
                f"{BASE_URL}/api/work-items/{wi['id']}/assign",
                json={"staff_id": STAFF_A_ID, "role": "service"},
                headers=_hdr(owner_a, SHOP_A_ID),
                timeout=20,
            )
            assert r.status_code == 400, f"Expected 400, got {r.status_code} {r.text}"
        finally:
            # reactivate for other tests
            a = requests.patch(
                f"{BASE_URL}/api/staff/{mid}/activate",
                headers=_hdr(owner_a, SHOP_A_ID),
                timeout=20,
            )
            assert a.status_code == 200, a.text

    def test_owner_b_cannot_assign_to_shop_a_work_item(self, owner_a, owner_b):
        """Cross-shop: Owner B trying to hit Shop A work item should get 404."""
        wi = _create_work_item(owner_a, SHOP_A_ID)
        r = requests.post(
            f"{BASE_URL}/api/work-items/{wi['id']}/assign",
            json={"staff_id": STAFF_B_ID, "role": "service"},
            headers=_hdr(owner_b, SHOP_B_ID),
            timeout=20,
        )
        assert r.status_code in (404, 403), f"Expected 404/403, got {r.status_code} {r.text}"


# ---------- Staff Recommendations ----------

class TestStaffRecommendations:
    def test_recommendations_only_shop_a_staff(self, owner_a):
        wi = _create_work_item(owner_a, SHOP_A_ID)
        r = requests.get(
            f"{BASE_URL}/api/work-items/{wi['id']}/staff-recommendations",
            headers=_hdr(owner_a, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 200, r.text
        recs = r.json().get("recommendations", [])
        rec_ids = {rec["staff_id"] for rec in recs}
        # Staff B should never appear
        assert STAFF_B_ID not in rec_ids, f"Staff B leaked into Shop A recommendations: {rec_ids}"


# ---------- Staff Task Views ----------

class TestStaffTaskViews:
    def test_staff_a_views_assigned_task(self, owner_a, staff_a):
        wi = _create_work_item(owner_a, SHOP_A_ID)
        # assign
        r = requests.post(
            f"{BASE_URL}/api/work-items/{wi['id']}/assign",
            json={"staff_id": STAFF_A_ID, "role": "service"},
            headers=_hdr(owner_a, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 200, r.text

        # staff A views tasks
        g = requests.get(
            f"{BASE_URL}/api/staff/my/tasks",
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert g.status_code == 200, g.text
        task_ids = [t["id"] for t in g.json().get("tasks", [])]
        assert wi["id"] in task_ids

        # staff A views task detail
        d = requests.get(
            f"{BASE_URL}/api/staff/my/tasks/{wi['id']}",
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert d.status_code == 200, d.text
        assert d.json()["id"] == wi["id"]

    def test_staff_a_cannot_access_shop_b_tasks(self, staff_a):
        r = requests.get(
            f"{BASE_URL}/api/staff/my/tasks",
            headers=_hdr(staff_a, SHOP_B_ID),
            timeout=20,
        )
        assert r.status_code == 403, f"Expected 403, got {r.status_code} {r.text}"

    def test_staff_a_cannot_access_shop_b_task_by_id(self, owner_b, staff_a):
        """Even with knowledge of a Shop B work item ID, Staff A can't access it."""
        wi_b = _create_work_item(owner_b, SHOP_B_ID)
        r = requests.get(
            f"{BASE_URL}/api/staff/my/tasks/{wi_b['id']}",
            headers=_hdr(staff_a, SHOP_A_ID),  # using own shop header
            timeout=20,
        )
        assert r.status_code == 404, f"Expected 404, got {r.status_code} {r.text}"


# ---------- Status Workflow ----------

class TestStaffStatusWorkflow:
    def _assigned_task(self, owner_a):
        wi = _create_work_item(owner_a, SHOP_A_ID)
        r = requests.post(
            f"{BASE_URL}/api/work-items/{wi['id']}/assign",
            json={"staff_id": STAFF_A_ID, "role": "service"},
            headers=_hdr(owner_a, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 200, r.text
        return wi["id"]

    def test_assigned_to_in_progress(self, owner_a, staff_a):
        wid = self._assigned_task(owner_a)
        r = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wid}/status",
            json={"status": "in_progress"},
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 200, r.text
        assert r.json()["new_status"] == "in_progress"

    def test_in_progress_to_completed(self, owner_a, staff_a):
        wid = self._assigned_task(owner_a)
        r1 = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wid}/status",
            json={"status": "in_progress"},
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert r1.status_code == 200
        r2 = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wid}/status",
            json={"status": "completed", "notes": "done"},
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert r2.status_code == 200, r2.text
        assert r2.json()["new_status"] == "completed"

    def test_in_progress_to_not_completed_with_reason(self, owner_a, staff_a):
        wid = self._assigned_task(owner_a)
        r1 = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wid}/status",
            json={"status": "in_progress"},
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert r1.status_code == 200
        r2 = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wid}/status",
            json={
                "status": "not_completed",
                "completion_reason": "customer_unavailable",
                "notes": "Nobody home",
            },
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert r2.status_code == 200, r2.text
        assert r2.json()["new_status"] == "not_completed"

        # Verify completion_reason stored
        d = requests.get(
            f"{BASE_URL}/api/staff/my/tasks/{wid}",
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert d.status_code == 200
        assert d.json().get("completion_reason") == "customer_unavailable"

    def test_invalid_transition_rejected(self, owner_a, staff_a):
        """assigned -> completed directly is invalid; must go through in_progress."""
        wid = self._assigned_task(owner_a)
        r = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wid}/status",
            json={"status": "completed"},
            headers=_hdr(staff_a, SHOP_A_ID),
            timeout=20,
        )
        assert r.status_code == 400, f"Expected 400, got {r.status_code} {r.text}"

    def test_staff_b_cannot_manipulate_shop_a_task(self, owner_a, staff_b):
        wid = self._assigned_task(owner_a)
        r = requests.patch(
            f"{BASE_URL}/api/staff/my/tasks/{wid}/status",
            json={"status": "in_progress"},
            headers=_hdr(staff_b, SHOP_B_ID),
            timeout=20,
        )
        assert r.status_code == 404, f"Expected 404, got {r.status_code} {r.text}"
