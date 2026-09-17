## CRITICAL ownership correction — user approved 2026-09-17
- **ABC Test Shop 1** (`545646d9-d28c-44a6-b60e-9ccfa161f796`) now correctly belongs to **8369748043**, user `ed1eac5a-29dc-4d4e-a726-90a55d6ebf44`, display name ROHIT SHETTY. Its PIN is **UNKNOWN / NOT PROVIDED**. Do not guess or reset it.
- Former test-owner account **2222222222** (`0f478d07-73cc-4ed4-9b18-95b29fd2e7e4`) no longer owns that shop. Do NOT restore its ownership during test cleanup. Older ownership labels below are historical only.
- Legacy tests that assume account2222222222 owns shop545646... are now obsolete fixtures. Use disposable QA shops/owners for multi-tenant tests instead; never modify confirmed ownership.
- User8369748043 retains last role Customer intentionally; switch to Owner on Home to manage its newly repaired shop. No PIN/role changes were made.

# Test Credentials

## Shops
- **Shop A ID**: `943dccc3-5e1a-4fcf-b21b-fed62d18c0d1`
- **Shop A Name**: TEST Shop 6660
- **Shop A Timezone**: Asia/Kolkata
- **Shop B ID**: `545646d9-d28c-44a6-b60e-9ccfa161f796`
- **Shop B Name**: ABC Test Shop 1
- **Shop B Timezone**: Asia/Kolkata
- **Legacy Shop ID**: `00000000-0000-0000-0000-000000000001`

## Users

### Shop A Owner
- **Phone**: 9584533999
- **Name**: TEST Customer RR
- **PIN**: 1234
- **Roles**: shop_admin

### Shop B Owner
- **Phone**: 2222222222
- **Name**: Owner B
- **PIN**: 1234
- **Roles**: shop_admin

### Staff A (Shop A Staff Member)
- **Phone**: 9115502224
- **Name**: TEST Customer Staff
- **PIN**: 1234
- **User ID**: `8ef9baf3-f890-44a9-bed3-050a8179a4e0`
- **Staff Membership**: Active in Shop A (employee role)

### Staff B (Shop B Staff Member)
- **Phone**: 9930597679
- **Name**: ROHIT SHETTY
- **PIN**: 1234
- **User ID**: `775bbf29-ecae-457a-b9a9-5ddb87b73fb5`
- **Staff Membership**: Active in Shop B (senior_staff role)

### Customer (Connected to BOTH shops)
- **Phone**: 3333333333
- **Name**: FAQ User
- **PIN**: 1234
- **User ID**: `9c8c155d-c45d-40c5-aa28-7836fd212de8`
- **Connected Shops**: Shop A, Shop B
- **Tank ID**: `17b64476-dcc2-4b23-b07a-d13d50a57a65`

### Isolated QA Auth User (Disposable)
- **Phone**: 7000091701
- **Name**: QA Freshwater Hobbyist
- **PIN**: 2468 (current as of iteration 17; reset-to-7531 test skipped due active lock window)
- **Recovery Answers**: favourite colour = "Sky Blue", mother name = "Meera"
- **Roles**: customer
- **Status**: LOCKED during iteration-17 negative lockout tests; reuse after lock window only

### Isolated QA Reset User (Disposable)
- **Phone**: 7000091702
- **Name**: QA Reset Freshwater
- **PIN**: 9753 (updated via reset from old 8642 during iteration 17)
- **Recovery Answers**: favourite colour = "Aqua", mother name = "Latha"
- **Roles**: customer
- **Status**: Active for reset/session-version regression

### Super Admin
- **Phone**: 9221802706
- **Name**: Rohit shetty
- **PIN**: 1595 (user-confirmed 2026-09-17; aligned only this preview account using manual migration, token_version incremented and test-induced lock cleared)
- **Roles**: customer, shop_admin, super_admin

### Fresh QA retest fixtures (2026-09-17)
- Phone 7000091703; name QA Freshwater Hobbyist; initial/current PIN 2468; colour Sky Blue; mother Meera. Fresh fixture for exactly four-attempt login/recovery tests (expected locked after negative cases). Not a real user.
- Phone 7000091704; name QA Reset Freshwater; initial PIN 8642; expected/current post-test PIN 9753; colour Aqua; mother Latha. Dedicated session-reset fixture. Not a real user.
- Phone 7000091705; name QA Aquascape Explorer; CURRENT PIN 6284 (initial 4826 revoked by successful UI recovery); colour Forest Green; mother QA Maya. Disposable account. Full mobile signup/logout/recovery/returning-login verified. May be used for isolated staff-invitation tests, never transfer real staff accounts.

## Default PIN
Legacy shop/staff/customer test accounts use PIN **1234**. Super-admin uses the separately documented user-confirmed PIN above. Do not reset other accounts.

## PIN Lockout
- Max failed attempts: 4
- Lockout duration: 15 minutes
- PIN reset via `/api/auth/reset-pin` requires BOTH stored recovery answers. Existing real accounts must configure their own answers after PIN verification; never add test answers to real users.

## Task Assignment Flow
1. Owner creates work item (POST /api/work-items)
2. Owner assigns ACTIVE staff (POST /api/work-items/{id}/assign)
3. Staff views tasks (GET /api/staff/my/tasks)
4. Staff updates status: Assigned → In Progress (PATCH /api/staff/my/tasks/{id}/status)
5. Staff completes: In Progress → Completed OR Not Completed (with reason)

## Staff Status Workflow
- `assigned` → `in_progress` (Start Work)
- `in_progress` → `completed` (Mark Completed)
- `in_progress` → `not_completed` (with completion_reason required)
- `not_completed` → `assigned` (can be reassigned)

## Not Completed Reasons
- customer_unavailable
- customer_reschedule
- material_unavailable
- access_issue
- other (requires explanation)

## Staff Management Test Scenarios
- **Owner A → Shop A staff**: ALLOWED (list, add, activate/deactivate)
- **Owner A → Shop B staff**: BLOCKED (403)
- **Staff A → Own membership**: ALLOWED
- **Staff A → Shop A tasks**: ALLOWED
- **Staff A → Shop B tasks**: BLOCKED (403)
- **Inactive staff → assignment**: BLOCKED (400)

## Phase 1 Security Test Scenarios
- **A**: Shop A → Shop A data = ALLOWED
- **B**: Shop A → Shop B data = BLOCKED (404)
- **C**: Shop B → Shop A data = BLOCKED (404)
- **D**: Customer Tank → Shop A transaction = ALLOWED
- **E**: Same Customer Tank → Shop B transaction = ALLOWED
- **F**: Shop A → Shop B tank note = BLOCKED (404)
- **G**: Staff Shop A → Shop B work item = BLOCKED (404)
- **H**: Manipulated shop_id = BLOCKED (400/403)
