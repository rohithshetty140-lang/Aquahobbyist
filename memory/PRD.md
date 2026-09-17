# Aquaworld Nature Gallery — PRD / Current State

Live-ready aquarium shop operations app: React + FastAPI + MongoDB.
Roles: Super Admin, Shop Admin (owner), Staff, Customer.

## Go-live state (2026-06 / session 2026-09-17)
- Brand renamed from "Matsya" to **Aquaworld Nature Gallery** across UI, page title, API title, CSV exports.
- All demo/test data deleted by `backend/scripts/golive_reset.py`
  (backup: `/app/mongodb_backup/pre_golive_202609171306`). Seeded:
  - Super Admin **9221802706** (roles: customer, shop_admin, super_admin), PIN 1234
  - Shop **Aquaworld Nature Gallery** (active, Asia/Kolkata) owned by that account, with 4 retained products / 3 categories
  - Canonical payment settings record for the shop (COD on, UPI off, online off)
- Obsolete pytest suites, `test_reports/`, `backend_test.py`, `test_result.md` removed at user request.
- Real users have started signing up. **Do not create test data in this database.**

## Architecture rules in force
- Backend routes under `/api`; frontend uses `REACT_APP_BACKEND_URL`; Mongo via `MONGO_URL`/`DB_NAME`.
- Tenant authorization only via `backend/shop_context.py`; `X-Shop-Id` is context, never proof.
- One Settings entry point (owner: More → Settings), one payment source (`services/payment_settings.py`).
- Order status and payment status are separate at all times.

## Implemented (verified this session)
### Navigation / structure
- Owner bottom tabs: Shop Work, Attendance, Products, More. Business Management + Settings live under More.
- Header gear removed for owner mode (single Settings path). Back uses real history (`useAppBack`).
- Super Admin sub-pages (Shop Requests, Global Users, Manage Shops) return to `/super-admin`.
- Multi-shop users pick a shop inline on `/shop` (`shop-picker`); single-shop users auto-enter.

### Shop Work
- Columns: Assign | Due | Customer | Service / AMC / Setup | Order | Payment Status | Status | Notes.
- Overall / Today scope, Total / Pending / In Progress / Completed counts, sortable Due / Customer / Order / Status.
- `not_completed` renders as **Action Required**; clicking Status shows the audit trail (status, timestamp, user).
- Customer cell opens the workspace (tank, customer note, editable shop note, service history list).
- Product orders become work items automatically; AMC visits become work items 7 days before the visit date.

### Orders / payments
- Checkout: `checkout_key` + `expected_total_paise`, COD / direct UPI / Razorpay (online only when configured).
- Cart persists in localStorage per shop; delivery charge from shop payment settings.
- Owner and assigned staff can change order status (pending → confirmed → packed → out_for_delivery → delivered)
  and record "payment received" for COD/UPI. COD stays **COD pending** until collection is recorded.
- Customer My Orders shows order status and payment status separately; tracker uses the real `packed` state.
- Razorpay: server creates the order and verifies the signature before marking paid (bound to `RAZORPAY_SHOP_ID`).

### Auth
- Registration/recovery uses ONE user-chosen question (favourite colour OR mother's name).
- Reset PIN answers the saved question; Super Admin can reset any member's PIN from the Super Admin dashboard.
- 4-attempt lockout retained.

### Onboarding / roles
- New signups are customers. New customers see "Welcome! Please connect to a shop…" with Connect Shop search
  (no more random shop auto-connect, which also caused 403s on /orders, /bookings, /my-amc).
- "I run a shop" request form: Shop Name, Owner Name, read-only mobile, Email, Address + City/State/Pincode,
  mandatory Aadhar photo, optional GST. Super Admin sees all details incl. the Aadhar image, then Approve/Reject
  (payload mismatch that broke both buttons is fixed). Approval activates the shop and grants shop_admin.
- Staff self-requests approved by the owner now also create the `shop_staff` membership.

### Services / AMC
- AMC tracks **Total agreed / Completed / Pending** separately. A mid-way contract is entered as
  total_visits 13 + pending_visits 5 → completed 8, and only the 5 pending visits are scheduled from the
  start date (numbered 9–13). Applies to the manual form, the API and the Excel/CSV import.
- Reschedule (service or AMC visit) resets assignment to Unassigned for re-verification, and is blocked once the
  task is `in_progress`.
- Bulk **Import AMC via Excel/CSV** under More → Business Management (template with pending_visits,
  per-row error report, rejects pending > total).
- **Export AMC to Excel** from the AMC Plans header (`GET /api/admin/amc/export`): customer, mobile, plan,
  service, tank size, start date, interval, total agreed, completed, pending, next visit, status, created.

## Backlog
- P1: Business summary/reporting page under More → Business (profit, visits, revenue).
- P1: Owner weekly/monthly attendance summaries (status thresholds need the owner's policy).
- P2: Aadhar images are served by the public `/api/uploads/{filename}` route — move KYC files behind an
  authenticated route if compliance requires it.
- P2: Razorpay webhook secret (`RAZORPAY_WEBHOOK_SECRET`) not set; reconciliation relies on client verify + manual.
- P2: Mobile polish for Products and Attendance screens.
