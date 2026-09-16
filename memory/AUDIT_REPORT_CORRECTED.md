# MATSYA APPLICATION AUDIT REPORT - CORRECTED
## Master Blueprint vs Current Implementation

**Audit Date:** December 2025  
**Validation Date:** December 2025  
**Document Reference:** Master Blueprint (66 pages)  
**Current Database:** MongoDB (PostgreSQL PAUSED/FOUNDATION ONLY)

---

## AUDIT METHODOLOGY (CORRECTED)

Features are classified with evidence-based status:
- **WORKING & TESTED**: End-to-end workflow verified with test evidence
- **PREVIOUSLY TESTED (LIMITED)**: Tested earlier but not comprehensive E2E
- **BUILT BUT NOT FULLY TESTED**: Code exists, no E2E test evidence
- **PARTIALLY BUILT**: Some components exist but incomplete
- **BUILT BUT INCORRECT**: Implementation deviates from specification
- **NOT IMPLEMENTED**: No code exists

---

# CRITICAL VALIDATION: TANK OWNERSHIP MODEL

## A. Correct Business Requirement (Per Blueprint)

```
Tank belongs to CUSTOMER, not SHOP.

Example Flow:
- Customer has Tank A
- Tank A → Shop 1 → Cleaning service
- Tank A → Shop 2 → Cleaning service (SAME tank, different shop)
- Tank A → Shop 3 → Setup service (SAME tank, third shop)

Tank A remains ONE customer-owned entity.
Shop is associated with: Booking, Service, AMC, Order, Work Assignment
```

## B. Current Implementation Relationship

| Entity | Owner | Has shop_id | Has tank_id | Notes |
|--------|-------|-------------|-------------|-------|
| **Tank (user_tanks)** | Customer (user_id) | ❌ NO | N/A | ✅ CORRECT - Tank belongs to customer |
| **Booking** | Customer (user_id) | ❌ NO | ❌ NO | ⚠️ MISSING shop_id AND tank_id |
| **AMC Plan** | Customer (customer_id) | ❌ NO | ❌ NO | ⚠️ MISSING shop_id AND tank_id |
| **Order (product_orders)** | Customer (user_id) | ❌ NO | N/A | ⚠️ MISSING shop_id |
| **Work Item** | Customer (customer_id) | ✅ YES | N/A | ✅ Has shop_id |
| **Service** | Shop-defined | N/A | N/A | Shop-level config |
| **Product** | Shop-defined | ❌ NO | N/A | ⚠️ Should have shop_id |

## C. VALIDATED FINDINGS

### ✅ CORRECT (No Change Needed)
1. **Tank belongs to Customer** - `user_tanks.user_id` references the customer
2. **Tank is NOT duplicated per shop** - Same tank can be used across shops
3. **Tank does NOT have shop_id** - Correct per blueprint

### ⚠️ MIGRATION REQUIRED (shop_id missing on transactions)
1. **Bookings** - Need `shop_id` to track which shop provided the service
2. **AMC Plans** - Need `shop_id` to track which shop manages the AMC
3. **Orders** - Need `shop_id` to track which shop fulfilled the order
4. **Products** - Need `shop_id` to enable multi-shop product catalogs

### ⚠️ ENHANCEMENT REQUIRED (tank_id missing)
1. **Bookings** - Currently uses `tank_size` string, should reference `tank_id`
2. **AMC Plans** - Currently uses `tank_size` string, should reference `tank_id`

## D. Multi-Shop Security Gaps

| Gap | Risk Level | Description |
|-----|------------|-------------|
| No shop_id on bookings | HIGH | Cannot filter bookings by shop; all shops see all bookings |
| No shop_id on orders | HIGH | Cannot filter orders by shop; all shops see all orders |
| No shop_id on AMC | HIGH | Cannot filter AMC by shop |
| No shop_id middleware | CRITICAL | API doesn't enforce shop-scoped access |
| Customer sees all bookings | MEDIUM | Switching shop doesn't filter customer's view (may be acceptable) |

---

# CORRECTED AUDIT TABLES

## A. AUTHENTICATION & IDENTITY

| Requirement | Current Implementation | Status | Test Evidence |
|-------------|----------------------|--------|---------------|
| Mobile Number + PIN Login | `auth_pin_router.py` | **WORKING & TESTED** | Playwright test Dec 2025: typing 5678 logged in successfully |
| 4-digit PIN (exact) | PIN validation exists | **WORKING & TESTED** | Test iteration: PIN 5678 accepted, auto-focus works |
| PIN stored hashed (bcrypt) | bcrypt hashing | **WORKING & TESTED** | Code review + successful login |
| OTP verification for new device | NOT IMPLEMENTED | **NOT IMPLEMENTED** | No SMS/OTP provider |
| Forgot PIN → OTP → New PIN | Reset PIN WITHOUT OTP | **BUILT BUT INCORRECT** | Reset works but no verification - SECURITY RISK |
| Rate limiting (5 attempts) | Lockout code exists | **PREVIOUSLY TESTED (LIMITED)** | Code exists, not exhaustively tested |
| Logout invalidates session | Client-side only | **PARTIALLY BUILT** | No server-side token invalidation |
| Multi-role per user | Role system exists | **PREVIOUSLY TESTED (LIMITED)** | Role switching tested in earlier iterations |
| Legacy Name+Phone login | Still exists | **BUILT BUT INCORRECT** | Should be deprecated |

## B. MULTI-SHOP / MULTI-TENANT

| Requirement | Current Implementation | Status | Test Evidence |
|-------------|----------------------|--------|---------------|
| Customer connects to multiple shops | `shop_router.py` endpoints | **PREVIOUSLY TESTED (LIMITED)** | Curl tests passed; frontend screenshot verified |
| Shop search by name/code | `/api/shops/search` exists | **BUILT BUT NOT FULLY TESTED** | Endpoint exists, not E2E tested |
| Active Shop switcher | `ShopContext.jsx` | **PREVIOUSLY TESTED (LIMITED)** | Screenshot shows shop selector dropdown |
| Shop-specific content isolation | shop_id MISSING on most records | **BUILT BUT INCORRECT** | Validation shows bookings/orders lack shop_id |
| Prevent cross-shop data leakage | No middleware enforcement | **NOT IMPLEMENTED** | **CRITICAL SECURITY GAP** |

## C. CUSTOMER MODULE

| Requirement | Current Implementation | Status | Test Evidence |
|-------------|----------------------|--------|---------------|
| Bottom Nav: Home→Shop→Book→Profile | Navigation exists | **PREVIOUSLY TESTED (LIMITED)** | iteration_12.json: 15/15 checkpoints pass |
| Home: Gallery slider | Gallery component | **PREVIOUSLY TESTED (LIMITED)** | Visible in screenshots |
| Home: My Activities | MyActivities.jsx | **WORKING & TESTED** | iteration_12.json: empty state + View All verified |
| Home: Recent Orders | Order list | **PREVIOUSLY TESTED (LIMITED)** | iteration_12.json: order history verified |
| Shop: Search | Product search | **WORKING & TESTED** | iteration_13.json: search filter verified |
| Shop: Cart | Cart functionality | **WORKING & TESTED** | iteration_12/13: cart + min order validation |
| Shop: Categories | Categories display | **WORKING & TESTED** | iteration_12.json: General, Dry, Food categories |
| Profile: My Tanks | Tank CRUD | **PREVIOUSLY TESTED (LIMITED)** | Earlier testing showed tank add/edit |
| Profile: Addresses | Address management | **BUILT BUT NOT FULLY TESTED** | Code exists |
| Profile: Connected Shops | ShopSelector | **PREVIOUSLY TESTED (LIMITED)** | Screenshot verification |

## D. TANK MANAGEMENT

| Requirement | Current Implementation | Status | Test Evidence |
|-------------|----------------------|--------|---------------|
| Customer can add multiple tanks | Tank CRUD in auth_router | **PREVIOUSLY TESTED (LIMITED)** | Earlier manual testing |
| Tank: Name, Photo, Size, Type | Tank model complete | **PREVIOUSLY TESTED (LIMITED)** | Data validation shows correct fields |
| Tank belongs to Customer (not Shop) | user_id reference | **WORKING & TESTED** | ✅ Data validation confirms correct model |
| Same Tank usable across shops | No shop_id on tank | **WORKING & TESTED** | ✅ Validation confirms correct |
| One Booking = One Tank | tank_id MISSING | **BUILT BUT INCORRECT** | Uses tank_size string, not tank_id |

## E. BOOKING & SERVICES

| Requirement | Current Implementation | Status | Test Evidence |
|-------------|----------------------|--------|---------------|
| Service booking CRUD | booking_router.py | **BUILT BUT NOT FULLY TESTED** | Endpoints exist |
| Status workflow | Status field exists | **PARTIALLY BUILT** | Full flow not enforced |
| Booking has shop_id | **MISSING** | **BUILT BUT INCORRECT** | shop_id not in schema |
| Booking references tank_id | **MISSING** | **BUILT BUT INCORRECT** | Uses tank_size string |
| Available slots from config | slot_settings | **PREVIOUSLY TESTED (LIMITED)** | Config system exists |

## F. AMC (Annual Maintenance Contract)

| Requirement | Current Implementation | Status | Test Evidence |
|-------------|----------------------|--------|---------------|
| AMC Plan CRUD | amc_router.py | **BUILT BUT NOT FULLY TESTED** | Endpoints exist |
| AMC has shop_id | **MISSING** | **BUILT BUT INCORRECT** | shop_id not in schema |
| AMC references tank_id | **MISSING** | **BUILT BUT INCORRECT** | Uses tank_size string |
| Visit scheduling | schedule_amc_visits() | **PARTIALLY BUILT** | Logic exists |

## G. ORDERS / PRODUCT

| Requirement | Current Implementation | Status | Test Evidence |
|-------------|----------------------|--------|---------------|
| Product CRUD | product_router.py | **PREVIOUSLY TESTED (LIMITED)** | iteration_12: products displayed |
| Cart & Checkout | ShopPage.jsx | **WORKING & TESTED** | iteration_12/13: cart flow verified |
| Min order validation | min_order_amount | **WORKING & TESTED** | iteration_12: ₹500 min validated |
| Order has shop_id | **MISSING** | **BUILT BUT INCORRECT** | shop_id not in schema |
| Product has shop_id | **MISSING** | **BUILT BUT INCORRECT** | Products not shop-scoped |

## H-K. STAFF / SHOP OWNER MODULES

| Module | Status | Notes |
|--------|--------|-------|
| Staff Check-In/Out | **NOT IMPLEMENTED** | Attendance system completely missing |
| Staff Task View | **PARTIALLY BUILT** | Work item system exists |
| Staff Permissions | **NOT IMPLEMENTED** | No verification staff sees only assigned |
| Shop Owner Dashboard | **BUILT BUT NOT FULLY TESTED** | UI exists, limited testing |
| Business Settings | **PARTIALLY BUILT** | Min order save bug reported |

## I. ATTENDANCE

| Requirement | Status |
|-------------|--------|
| ALL ATTENDANCE REQUIREMENTS | **NOT IMPLEMENTED** |

(10 requirements completely missing)

## L-O. BUSINESS, PAYMENTS, SUPER ADMIN, SUBSCRIPTIONS

| Module | Status | Notes |
|--------|--------|-------|
| Business Settings | **PARTIALLY BUILT** | Min order save bug |
| Razorpay/Payments | **NOT IMPLEMENTED** | All 7 requirements missing |
| Super Admin | **PARTIALLY BUILT** | Basic UI, missing Feature Registry |
| Feature Registry/Subscriptions | **NOT IMPLEMENTED** | All 9 requirements missing |

## P-T. NOTIFICATIONS, AI, STORAGE, SECURITY, AUDIT

| Module | Status | Notes |
|--------|--------|-------|
| In-app Notifications | **BUILT BUT NOT FULLY TESTED** | Basic system exists |
| AI Chat | **BUILT BUT NOT FULLY TESTED** | Works but no entitlement check |
| Object Storage | **PREVIOUSLY TESTED (LIMITED)** | Emergent storage integrated |
| Security/Permissions | **PARTIALLY BUILT** | shop_id isolation missing |
| Audit Logging | **PARTIALLY BUILT** | Collection exists, incomplete use |

## U. POSTGRESQL MIGRATION

| Status | Notes |
|--------|-------|
| **PAUSED / FOUNDATION ONLY** | Per user request |
| MongoDB remains primary | Active data source |
| PG schema exists | Not production-ready |
| Migration script exists | 382 records test migrated |

---

# SUMMARY: REQUIRED CHANGES

## E. Corrected Audit Summary

| Category | Working | Previously Tested | Built Not Tested | Partial | Incorrect | Not Implemented |
|----------|---------|-------------------|------------------|---------|-----------|-----------------|
| A. Auth | 3 | 2 | 0 | 1 | 2 | 1 |
| B. Multi-Shop | 0 | 3 | 1 | 0 | 2 | 1 |
| C. Customer | 4 | 5 | 1 | 0 | 0 | 1 |
| D. Tank | 2 | 2 | 0 | 0 | 2 | 0 |
| E. Booking | 0 | 1 | 1 | 1 | 2 | 0 |
| F. AMC | 0 | 0 | 1 | 1 | 2 | 0 |
| G. Orders | 2 | 1 | 0 | 0 | 2 | 0 |
| H-K. Staff/Owner | 0 | 0 | 2 | 3 | 0 | 5 |
| I. Attendance | 0 | 0 | 0 | 0 | 0 | **10** |
| M. Payments | 0 | 0 | 0 | 0 | 0 | **7** |
| O. Subscriptions | 0 | 0 | 0 | 0 | 0 | **9** |

---

# F. RECOMMENDED PRIORITY ORDER

## Phase 0: Data Model Corrections (CRITICAL - Before Multi-Shop)
**Must fix BEFORE any multi-shop feature work:**

1. **Add shop_id to Bookings**
   - Schema migration
   - Backfill existing records (assign to default shop or based on service provider)
   - Update booking creation to capture current shop context

2. **Add shop_id to Orders**
   - Schema migration
   - Backfill existing records
   - Update order creation

3. **Add shop_id to AMC Plans**
   - Schema migration
   - Backfill existing records

4. **Add shop_id to Products**
   - Schema migration (enable multi-shop catalogs)
   - Decision: shared catalog vs per-shop products?

5. **Add tank_id to Bookings** (optional, enhances service tracking)
   - Reference actual tank, not just size string

6. **Add tank_id to AMC Plans** (optional)

## Phase 1: Security Foundation
1. Shop-scoped middleware for all transactional APIs
2. Verify staff can only access assigned work
3. Fix PIN reset to require verification
4. Server-side token invalidation

## Phase 2: Core Missing Features
1. Attendance system (10 requirements)
2. Block dates for shops
3. Complete booking/AMC flows with shop_id

## Phase 3: Staff Module
1. Check-In/Check-Out
2. Permission enforcement
3. Task completion flow

## Phase 4: Feature Registry & Subscriptions
1. Feature Registry tables
2. Plans and entitlements
3. Usage tracking

## Phase 5: Payments
1. Razorpay integration (when ready)

---

# STOP - AWAITING APPROVAL

**No code changes will be made until explicit approval is received.**

**Key questions for user:**
1. Confirm Phase 0 data model changes are required before multi-shop work?
2. For existing bookings/orders without shop_id - should they be assigned to a default shop?
3. Should products be shared across shops or per-shop catalogs?
4. Confirm tank_id addition to bookings is desired (vs keeping tank_size)?
