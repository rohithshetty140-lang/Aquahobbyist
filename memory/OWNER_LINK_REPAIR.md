# Confirmed owner-link repair — 2026-09-17

User asked why 8369748043 appeared as Shop Admin but had no shop. Inspection showed:
- Global role `shop_admin` present, approved shop-admin request `25378886-209f-4d96-871e-3ed082d64c82`.
- No `shops.owner_id` matched its user ID. ABC Test Shop 1 had the same business contact number but belonged to the legacy test-owner user.
- User explicitly confirmed: **ABC Test Shop 1 should be owned by 8369748043**. Business contact alone was not treated as authorization.

Applied exact compare-and-set:
- Shop: `545646d9-d28c-44a6-b60e-9ccfa161f796`
- Previous owner: `0f478d07-73cc-4ed4-9b18-95b29fd2e7e4`
- Correct owner: `ed1eac5a-29dc-4d4e-a726-90a55d6ebf44`
- Audit: `c979fc26-045a-596c-99bf-06a00d83667b` in shop ownership_history (atomic with update), mirrored to audit_logs.
- Backup: `/app/mongodb_backup/owner-repair-c979fc26-045a-596c-99bf-06a00d83667b.json`
- SHA256/count comparison verified no changes to this shop's bookings, product_orders, work_items, AMC, attendance, staff memberships, tank notes, gallery or settings. Existing shop business fields unchanged.
- No credential guessing, PIN reset, broad role grants, or global user/tank reassignment. Current PIN for this account unknown.

Also removed legacy `users.shop_id` / `associated_shop_id` staff authorization fallbacks to enforce the latest consent-based membership rule. Metadata/history preserved.
Shop context refreshes when returning to the app, and after role changes; no cache-clearing workaround.

Verification: owner CAS/data fingerprint checks passed. Targeted test report `/app/test_reports/iteration_18.json` and JUnit `iteration19_backend.xml`: 10 checks passed, including correct-owner authorization, previous-owner admin denial and exclusion from owner shop options. The actual PIN login for 8369748043 was NOT tested because its PIN was not provided; no PIN guesses or resets were attempted. Separate workforce end-to-end tests remain in progress. Do not revert this mapping for old test fixtures.