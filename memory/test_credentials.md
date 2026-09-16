# Test Credentials

## Shops
- **Shop A ID**: `943dccc3-5e1a-4fcf-b21b-fed62d18c0d1`
- **Shop A Name**: TEST Shop 6660
- **Shop B ID**: `545646d9-d28c-44a6-b60e-9ccfa161f796`
- **Shop B Name**: ABC Test Shop 1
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
- **Staff Membership**: Active in Shop B (senior_staff role)

### Customer (Connected to BOTH shops)
- **Phone**: 3333333333
- **Name**: FAQ User
- **PIN**: 1234
- **Connected Shops**: Shop A, Shop B
- **Tank ID**: `17b64476-dcc2-4b23-b07a-d13d50a57a65`

### Super Admin
- **Phone**: 9221802706
- **Name**: Rohit shetty
- **PIN**: 1234
- **Roles**: customer, shop_admin, super_admin

## Default PIN
All test accounts use PIN: **1234**

## PIN Lockout
- Max failed attempts: 5
- Lockout duration: 15 minutes
- PIN reset available via `/api/auth/reset-pin`

## Staff Management Test Scenarios
- **Owner A → Shop A staff**: ALLOWED (list, add, activate/deactivate)
- **Owner A → Shop B staff**: BLOCKED (403)
- **Staff A → Own membership**: ALLOWED
- **Staff A → Shop A tasks**: ALLOWED
- **Staff A → Shop B tasks**: BLOCKED (403)

## Phase 1 Security Test Scenarios
- **A**: Shop A → Shop A data = ALLOWED
- **B**: Shop A → Shop B data = BLOCKED (404)
- **C**: Shop B → Shop A data = BLOCKED (404)
- **D**: Customer Tank → Shop A transaction = ALLOWED
- **E**: Same Customer Tank → Shop B transaction = ALLOWED
- **F**: Shop A → Shop B tank note = BLOCKED (404)
- **G**: Staff Shop A → Shop B work item = BLOCKED (404)
- **H**: Manipulated shop_id = BLOCKED (400/403)
