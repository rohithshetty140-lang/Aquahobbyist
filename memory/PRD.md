# Matsya — current product requirements

## Product / original goal
Multi-shop freshwater aquarium platform for Customer, Staff, Shop Owner and Super Admin. React + FastAPI + MongoDB; mobile-first, real persisted workflows, strict shop isolation and preserved historical data. Source blueprint: uploaded **Notes 2 - shop.pdf**. Earlier 736-line notes are preserved in `PRD_ARCHIVE_2026-09-17.md`.

## Governing requests (latest takes precedence)
The user reported non-saving services/prices, inconsistent roles/shop links, poor mobile UX, and requested point-by-point blueprint correction. They subsequently specified name/PIN/recovery onboarding, consent-based staffing, and the final consolidated owner architecture below.

### Final owner architecture — approved 2026-09-17
- Exactly **four bottom tabs**: Shop Work, Attendance, Products, More. No Dashboard tab.
- Shop Work is Owner Home/default. More contains Business Management and Reports; Business Management is NOT a primary tab or a direct Home hub shortcut.
- Back arrows use actual router history, consistent with browser/device Back. Never push a hardcoded Business route as Back; no navigation loops.
- Exactly one Owner Settings entry/screen, outside Business Management: Shop Information, Payment & UPI, Notifications, Account & Security.
- One active payment configuration record per shop. Reuse existing `settings` document with `type=upi_settings`; do not create parallel UPI/payment settings. Configuration is separate from order transactions.
- Final Work columns: **Assign | Due | Customer | Service / AMC / Setup | Order | Payment Status | Status | Notes**. Remove generic Task and permanent Tank columns.
- Customer click opens customer details, all tanks/type and this shop's service/AMC/order history. This supersedes the earlier limited workspace/no-history requirement; staff remains limited to assigned work/customer/tank notes.
- Overall/Today changes table and Total/Pending/In Progress/Completed counts. Keep Status + Date + Refresh. Sort Due, Customer, Service/AMC/Setup, Order, Payment Status, Status, Notes ascending/descending.
- Customer cart persists across navigation and reload, keyed by customer and selected shop. Server validates price/quantity/stock.
- Every new product order enters Shop Work automatically. Customer has My Orders.
- Independent order lifecycle: Pending, Confirmed, Packed, Out for Delivery, Delivered (plus cancellation handling). Payment: Pending, Paid, Failed, Refunded, COD.
- COD may be marked collected/Paid only by authorized assigned staff or shop owner. Online Paid requires verified Razorpay evidence, never frontend success alone.
- Reports under More: Today/Overall sales/paid/pending/estimated product profit using actual cost snapshots; unknown costs must remain unknown. No invented service/AMC profit.
- Products and Attendance are direct mobile-first tabs; categories/add/edit/stock/availability/images reuse existing modules.

### Latest staff/navigation rules
See `WORKFORCE_REQUIREMENTS.md`: Home-only role/shop switching; persisted last-role login landing; invitation acceptance archives only previous membership and returns unfinished work to old owner. One active staff shop. Progress ring, bidirectional attendance sliders, manager daily note, task tabs/photos/maps/read-only notes, employment history/calendar/leave, owner daily/period report.
**Assigned staff can change task status on any day with no 30-minute limit.** Authorization, reason validation, concurrency checks and audit history still apply.

### Identity
First time: mobile, own name, exactly 4-digit PIN, favourite colour and mother's name. Returning: mobile/PIN only. Four failed attempts lock for 15 minutes. Recovery requires both hashed answers; old sessions invalid after reset. Legacy recovery setup requires valid PIN/session. No global fixed name.

## Architecture invariants
- MongoDB through backend/.env MONGO_URL and unchanged DB_NAME. PostgreSQL remains explicitly paused.
- Backend `/api` only; React API URL from REACT_APP_BACKEND_URL. Ports remain supervisor-managed 8001/3000.
- Central `shop_context.py` authorizes role + shop + resource. Header is context, never proof. No legacy user.shop_id/associated_shop_id staff grants without active membership.
- Global users/tanks stay global. Shop-scoped transactions/notes/settings require shop_id; exclude Mongo `_id` in API responses.
- UTC server timestamps; shop IANA timezone; only Super Admin changes timezone. No invented attendance/salary thresholds.
- Reuse/refactor existing routes/components/config records. Compatibility aliases must delegate, not create a second active implementation.
- Preserve records, snapshots and audit history. Never reset all test PINs or reassign genuine shops to old test fixtures.

## Protected confirmed owner correction
ABC Test Shop 1 (`545646d9-d28c-44a6-b60e-9ccfa161f796`) belongs to account **8369748043**, user `ed1eac5a-29dc-4d4e-a726-90a55d6ebf44`. User explicitly confirmed and repair verified; see `OWNER_LINK_REPAIR.md`. Former test account2222222222 is NOT that shop's owner. Never undo this for tests. PIN for836 is unknown; do not guess/reset.

## Integrations / credentials
- Existing JWT/PIN and object storage reused. Secrets only in backend environment, never frontend/database responses.
- User supplied Razorpay **test** credentials and explicitly confirmed they bind **ONLY to ABC Test Shop 1** above. Other shops must not use them. Do not put key values in docs/tests.
- Webhook secret/setup not yet provided. Callback verification must include server-held order ID, signature, provider payment/order amount/currency/status checks. No split payments/transfers requested.
- Current account and QA credentials are in `test_credentials.md`; ownership warning there overrides older fixture labels.

## Evidence and current status
- Prior correction phase: 46 distinct backend checks passed across regression/targeted reruns; mobile auth signup/logout/recovery and desktop/mobile layout checks passed. Details in iteration16/17 reports and final merged verification notes.
- Owner correction: 10 focused checks passed; scoped data SHA256/counts unchanged. PIN login for836 not tested (credential unavailable).
- Workforce implementation has smoke/partial tests; deep transfer/slider/calendar/leave end-to-end verification remains pending. A legacy staff API fallback and mobile work-header specificity issue were corrected after iteration18; latest architecture now supersedes the old table.
- **Final owner navigation/settings/cart/order/payment consolidation is IN PROGRESS.** Do not call the entire blueprint complete.

Roadmap/status details: `ROADMAP.md`; changes/evidence: `CHANGELOG.md`; broader blueprint coverage: `BLUEPRINT_VERIFICATION.md` (newer requirements here override its earlier gap rows).