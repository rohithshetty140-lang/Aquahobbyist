# PHASE 0: SCHEMA DESIGN
## Multi-Shop Tenant Architecture for Matsya

**Status:** DESIGN ONLY - Awaiting Approval  
**Database:** MongoDB (current production)  
**PostgreSQL:** PAUSED - Not part of this phase

---

# A. FINAL ENTITY RELATIONSHIP MODEL

## Core Principles (Per Blueprint)

1. **Global Customer Identity** - Customer exists independently of shops
2. **Tank Ownership** - Tank belongs to Customer, NOT to Shop
3. **Shop-Scoped Transactions** - All business transactions reference shop_id
4. **Historical Integrity** - Snapshots preserve data at transaction time

---

## Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           GLOBAL ENTITIES                                    │
│                    (Not shop-scoped, platform-wide)                         │
└─────────────────────────────────────────────────────────────────────────────┘

    ┌──────────────┐         ┌──────────────┐         ┌──────────────┐
    │    USERS     │         │    SHOPS     │         │  SUPER_ADMIN │
    │  (customers, │         │              │         │   CONFIGS    │
    │   staff,     │◄───────►│  id          │         │              │
    │   owners)    │ connected│  name        │         │  (platform   │
    │              │ _shops[] │  owner_id    │         │   settings)  │
    │  id          │         │  timezone    │         │              │
    │  phone       │         │  status      │         └──────────────┘
    │  name        │         └──────┬───────┘
    │  roles[]     │                │
    │  connected_  │                │ owns/manages
    │   shops[]    │                │
    │  current_    │                ▼
    │   shop_id    │    ┌───────────────────────┐
    └──────┬───────┘    │   SHOP_STAFF_MAPPING  │
           │            │   (staff ↔ shop)      │
           │            │                       │
           │ owns       │   staff_id            │
           ▼            │   shop_id             │
    ┌──────────────┐    │   role                │
    │  USER_TANKS  │    │   status              │
    │              │    └───────────────────────┘
    │  id          │
    │  user_id ────┼──► Customer (owner)
    │  name        │
    │  size        │
    │  type        │
    │  photo_url   │
    │  customer_   │
    │   note       │──► Customer editable
    └──────┬───────┘
           │
           │ Tank Notes per Shop (shop-scoped)
           ▼
    ┌──────────────────┐
    │  TANK_SHOP_NOTES │
    │                  │
    │  tank_id         │
    │  shop_id         │
    │  shop_note ──────┼──► Shop Owner editable, Staff view-only
    │  updated_by      │
    │  updated_at      │
    └──────────────────┘


┌─────────────────────────────────────────────────────────────────────────────┐
│                         SHOP-SCOPED ENTITIES                                 │
│            (Every record MUST have shop_id for tenant isolation)            │
└─────────────────────────────────────────────────────────────────────────────┘

    SHOP CONFIGURATION (shop-owned master data)
    ═══════════════════════════════════════════

    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
    │   SERVICES   │    │  CATEGORIES  │    │   PRODUCTS   │
    │              │    │              │    │              │
    │  id          │    │  id          │    │  id          │
    │  shop_id ◄───┼────┼──shop_id ◄───┼────┼──shop_id     │
    │  name        │    │  name        │    │  category_id │
    │  description │    │  sort_order  │    │  name        │
    │  base_price  │    │  is_active   │    │  price       │
    │  tank_pricing│    │              │    │  stock       │
    │  is_active   │    └──────────────┘    │  is_active   │
    └──────────────┘                        └──────────────┘


    TRANSACTIONS (shop-scoped, customer-initiated)
    ═══════════════════════════════════════════════

    ┌────────────────────┐
    │      BOOKINGS      │
    │                    │
    │  id                │
    │  shop_id ◄─────────┼──► Tenant isolation
    │  customer_id ◄─────┼──► Global customer reference
    │  tank_id ◄─────────┼──► Customer's tank
    │  service_id        │
    │  date              │
    │  time_slot         │
    │  status            │
    │  ─────────────────│
    │  SNAPSHOTS:        │
    │  snapshot_service_ │
    │   name             │
    │  snapshot_price    │
    │  snapshot_tank_    │
    │   name             │
    │  snapshot_customer_│
    │   name             │
    │  snapshot_customer_│
    │   phone            │
    │  snapshot_address  │
    └────────────────────┘

    ┌────────────────────┐
    │     AMC_PLANS      │
    │                    │
    │  id                │
    │  shop_id ◄─────────┼──► Tenant isolation
    │  customer_id       │
    │  tank_id ◄─────────┼──► Customer's tank (ONE per AMC)
    │  plan_name         │
    │  total_visits      │
    │  completed_visits  │
    │  start_date        │
    │  status            │
    │  ─────────────────│
    │  SNAPSHOTS:        │
    │  snapshot_plan_    │
    │   details          │
    │  snapshot_tank_    │
    │   name             │
    │  snapshot_customer_│
    │   name             │
    │  snapshot_customer_│
    │   phone            │
    └────────────────────┘

    ┌────────────────────┐
    │   PRODUCT_ORDERS   │
    │                    │
    │  id                │
    │  shop_id ◄─────────┼──► Tenant isolation
    │  customer_id       │
    │  items[] ──────────┼──► Array with snapshots
    │    product_id      │
    │    snapshot_name   │
    │    snapshot_price  │
    │    quantity        │
    │  total             │
    │  status            │
    │  delivery_address  │
    │  payment_method    │
    │  payment_status    │
    └────────────────────┘

    ┌────────────────────┐
    │  PRODUCT_REQUESTS  │
    │                    │
    │  id                │
    │  shop_id ◄─────────┼──► Tenant isolation
    │  customer_id       │
    │  product_name      │
    │  description       │
    │  status            │
    │  shop_response     │
    └────────────────────┘


    WORK MANAGEMENT (shop-scoped)
    ══════════════════════════════

    ┌────────────────────┐
    │     WORK_ITEMS     │
    │                    │
    │  id                │
    │  shop_id ◄─────────┼──► Tenant isolation (already exists)
    │  customer_id       │
    │  booking_ids[]     │
    │  amc_visit_ids[]   │
    │  order_ids[]       │
    │  staff_assignments │
    │  schedule_date     │
    │  status            │
    └────────────────────┘

    ┌────────────────────┐
    │    ATTENDANCE      │
    │                    │
    │  id                │
    │  shop_id ◄─────────┼──► Tenant isolation
    │  staff_id          │
    │  date (shop local) │
    │  first_check_in    │
    │  last_check_out    │
    │  check_events[] ───┼──► [{time, type: in/out}]
    │  status            │
    └────────────────────┘


    OTHER SHOP-SCOPED ENTITIES
    ═══════════════════════════

    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
    │   GALLERY    │    │   REVIEWS    │    │ SLOT_LOCKS   │
    │              │    │              │    │              │
    │  shop_id     │    │  shop_id     │    │  shop_id     │
    │  image_url   │    │  customer_id │    │  date        │
    │  notes       │    │  rating      │    │  time_slot   │
    └──────────────┘    │  feedback    │    │  booking_id  │
                        └──────────────┘    └──────────────┘

    ┌────────────────────┐
    │   NOTIFICATIONS    │
    │                    │
    │  id                │
    │  user_id           │
    │  shop_id (optional)│──► For shop-specific notifications
    │  type              │
    │  message           │
    │  read              │
    └────────────────────┘

    ┌────────────────────┐
    │    AUDIT_LOGS      │
    │                    │
    │  id                │
    │  shop_id           │
    │  user_id           │
    │  action            │
    │  entity_type       │
    │  entity_id         │
    │  old_value         │
    │  new_value         │
    │  timestamp         │
    └────────────────────┘

    ┌────────────────────┐
    │  BUSINESS_CONFIG   │
    │  (per shop)        │
    │                    │
    │  shop_id ◄─────────┼──► One config per shop
    │  min_order_amount  │
    │  working_days      │
    │  time_slots        │
    │  tank_sizes        │
    │  social_links      │
    │  reschedule_hours  │
    │  blocked_dates[]   │
    └────────────────────┘
```

---

# B. REQUIRED FIELD ADDITIONS

## Collections Requiring shop_id Addition

| Collection | Current Fields | Add Fields | Notes |
|------------|----------------|------------|-------|
| **bookings** | user_id, service_type, tank_size, date, time_slot, status | `shop_id`, `tank_id`, `snapshot_*` fields | Critical for tenant isolation |
| **amc_plans** | customer_id, customer_phone, plan_name, total_visits | `shop_id`, `tank_id`, `snapshot_*` fields | Critical for tenant isolation |
| **product_orders** | user_id, items[], total, status | `shop_id`, snapshot fields in items[] | Critical for tenant isolation |
| **products** | name, price, category, stock | `shop_id`, `is_active` | Enable per-shop catalogs |
| **services** | name, base_price, tank_pricing | `shop_id`, `is_active` | Enable per-shop services |
| **categories** | name | `shop_id`, `sort_order`, `is_active` | Enable per-shop categories |
| **product_requests** | (if exists) | `shop_id`, `customer_id` | If collection exists |
| **gallery** | filename, image_url | `shop_id` | Shop-specific gallery |
| **reviews** | user_id, rating, feedback | `shop_id` | Shop-specific reviews |
| **slot_locks** | date, time_slot | `shop_id` | Shop-specific slot management |
| **notifications** | user_id, message | `shop_id` (optional) | For shop-scoped notifications |
| **audit_logs** | entity_type, action | `shop_id` | Audit per shop |
| **business_config** | (various settings) | `shop_id` (as key) | One config per shop |

## New Collection Required

| Collection | Purpose | Fields |
|------------|---------|--------|
| **tank_shop_notes** | Shop-specific notes for customer tanks | `tank_id`, `shop_id`, `shop_note`, `updated_by`, `updated_at` |
| **attendance** | Staff check-in/out | `shop_id`, `staff_id`, `date`, `first_check_in`, `last_check_out`, `check_events[]` |
| **shop_staff** | Staff-shop mapping | `staff_id`, `shop_id`, `role`, `status`, `joined_at` |

## Fields NOT Requiring shop_id (Correct as-is)

| Collection | Reason |
|------------|--------|
| **users** | Global identity; uses `connected_shops[]` for relationships |
| **user_tanks** | Belongs to customer, not shop; tank travels with customer |
| **shops** | Is the shop itself |

---

# C. EXISTING RECORDS AFFECTED

| Collection | Record Count | Migration Type | Risk Level |
|------------|--------------|----------------|------------|
| **bookings** | 164 | Add shop_id + backfill | HIGH - Core transactions |
| **amc_plans** | 9 | Add shop_id + backfill | MEDIUM |
| **product_orders** | 22 | Add shop_id + backfill | MEDIUM |
| **products** | 3 | Add shop_id + backfill | LOW |
| **services** | 2 | Add shop_id + backfill | LOW |
| **gallery** | 5 | Add shop_id + backfill | LOW |
| **reviews** | 13 | Add shop_id + backfill | LOW |
| **slot_locks** | 36 | Add shop_id + backfill | LOW |
| **notifications** | 26 | Add shop_id (optional) | LOW |
| **user_tanks** | 3 | NO CHANGE | N/A |
| **users** | 37 | NO CHANGE | N/A |
| **work_items** | 4 | Already has shop_id | N/A |

**Total records requiring migration:** ~254 records

---

# D. MIGRATION / BACKFILL STRATEGY

## Step 1: Identify Default Shop

```javascript
// Current shops in database:
// 1. TEST Shop 6660 (943dccc3-5e1a-4fcf-b21b-fed62d18c0d1) - active
// 2. ABC Test Shop 1 (545646d9-d28c-44a6-b60e-9ccfa161f796) - active

// Decision needed: Which shop should own legacy records?
// Recommendation: Assign to FIRST active shop or create "Legacy Shop"
```

## Step 2: Migration Scripts (MongoDB)

### 2.1 Add shop_id to Bookings
```javascript
// Add shop_id field with default value
db.bookings.updateMany(
  { shop_id: { $exists: false } },
  { $set: { shop_id: "<DEFAULT_SHOP_ID>" } }
)

// Add tank_id (initially null, requires manual linking or UI update)
db.bookings.updateMany(
  { tank_id: { $exists: false } },
  { $set: { tank_id: null } }
)

// Add snapshot fields for historical integrity
db.bookings.updateMany(
  { snapshot_service_name: { $exists: false } },
  { $set: {
    snapshot_service_name: "$service_type",  // Copy from existing
    snapshot_customer_name: "$user_name",
    snapshot_customer_phone: "$user_phone"
  }}
)
```

### 2.2 Add shop_id to AMC Plans
```javascript
db.amc_plans.updateMany(
  { shop_id: { $exists: false } },
  { $set: { shop_id: "<DEFAULT_SHOP_ID>" } }
)
```

### 2.3 Add shop_id to Orders
```javascript
db.product_orders.updateMany(
  { shop_id: { $exists: false } },
  { $set: { shop_id: "<DEFAULT_SHOP_ID>" } }
)
```

### 2.4 Add shop_id to Products/Services/Categories
```javascript
// Products
db.products.updateMany(
  { shop_id: { $exists: false } },
  { $set: { shop_id: "<DEFAULT_SHOP_ID>", is_active: true } }
)

// Services
db.services.updateMany(
  { shop_id: { $exists: false } },
  { $set: { shop_id: "<DEFAULT_SHOP_ID>", is_active: true } }
)
```

### 2.5 Create tank_shop_notes Collection
```javascript
// New collection - no migration needed
// Will be populated when shop owners add notes to customer tanks
```

## Step 3: Validation Queries

```javascript
// Verify all bookings have shop_id
db.bookings.countDocuments({ shop_id: { $exists: false } })  // Should be 0

// Verify referential integrity
db.bookings.aggregate([
  { $lookup: { from: "shops", localField: "shop_id", foreignField: "id", as: "shop" } },
  { $match: { shop: { $size: 0 } } },
  { $count: "orphaned_bookings" }
])
```

## Step 4: Rollback Strategy

```javascript
// If migration fails, remove added fields
db.bookings.updateMany({}, { $unset: { shop_id: "", tank_id: "" } })
```

---

# E. REQUIRED INDEXES FOR CURRENT DATABASE (MongoDB)

## Primary Indexes (Essential for Performance)

### Bookings
```javascript
db.bookings.createIndex({ "shop_id": 1, "status": 1 })              // Shop dashboard queries
db.bookings.createIndex({ "shop_id": 1, "date": 1, "time_slot": 1 }) // Availability check
db.bookings.createIndex({ "shop_id": 1, "customer_id": 1 })          // Customer history per shop
db.bookings.createIndex({ "user_id": 1, "status": 1 })              // Customer's all bookings
db.bookings.createIndex({ "tank_id": 1 })                           // Tank service history
```

### AMC Plans
```javascript
db.amc_plans.createIndex({ "shop_id": 1, "status": 1 })             // Shop AMC management
db.amc_plans.createIndex({ "shop_id": 1, "customer_id": 1 })        // Customer AMC per shop
db.amc_plans.createIndex({ "customer_phone": 1 })                   // Lookup by phone
db.amc_plans.createIndex({ "tank_id": 1 })                          // Tank AMC history
```

### Orders
```javascript
db.product_orders.createIndex({ "shop_id": 1, "status": 1 })        // Shop order management
db.product_orders.createIndex({ "shop_id": 1, "created_at": -1 })   // Recent orders
db.product_orders.createIndex({ "user_id": 1, "status": 1 })        // Customer orders
```

### Products
```javascript
db.products.createIndex({ "shop_id": 1, "is_active": 1 })           // Active products per shop
db.products.createIndex({ "shop_id": 1, "category": 1 })            // Category filter
db.products.createIndex({ "shop_id": 1, "stock": 1 })               // Stock management
```

### Services
```javascript
db.services.createIndex({ "shop_id": 1, "is_active": 1 })           // Active services per shop
```

### Work Items
```javascript
// Already has shop_id, add compound indexes
db.work_items.createIndex({ "shop_id": 1, "schedule_date": 1, "status": 1 })
db.work_items.createIndex({ "shop_id": 1, "staff_assignments.staff_id": 1 })
```

### Tank Shop Notes (New)
```javascript
db.tank_shop_notes.createIndex({ "tank_id": 1, "shop_id": 1 }, { unique: true })
```

### Attendance (New)
```javascript
db.attendance.createIndex({ "shop_id": 1, "staff_id": 1, "date": 1 }, { unique: true })
db.attendance.createIndex({ "shop_id": 1, "date": 1 })              // Daily attendance view
```

### Slot Locks
```javascript
db.slot_locks.createIndex({ "shop_id": 1, "date": 1, "time_slot": 1 }, { unique: true })
```

### Gallery
```javascript
db.gallery.createIndex({ "shop_id": 1, "created_at": -1 })
```

### Reviews
```javascript
db.reviews.createIndex({ "shop_id": 1, "status": 1 })
db.reviews.createIndex({ "shop_id": 1, "user_id": 1 })
```

### Notifications
```javascript
db.notifications.createIndex({ "user_id": 1, "read": 1, "created_at": -1 })
db.notifications.createIndex({ "shop_id": 1, "created_at": -1 })    // Shop-scoped notifications
```

### Audit Logs
```javascript
db.audit_logs.createIndex({ "shop_id": 1, "created_at": -1 })
db.audit_logs.createIndex({ "shop_id": 1, "entity_type": 1, "entity_id": 1 })
```

---

# F. SECURITY / TENANT ENFORCEMENT POINTS

## API-Level Enforcement Required

### 1. Middleware: Shop Context Injection
```
For every authenticated request:
1. Extract user from JWT
2. If user has current_shop_id → inject into request context
3. All shop-scoped queries MUST include this shop_id
```

### 2. Endpoint Security Matrix

| Endpoint Pattern | Enforcement Rule |
|------------------|------------------|
| `GET /api/bookings` | Filter by `user_id` (customer) OR `shop_id` (staff/admin) |
| `POST /api/bookings` | Set `shop_id` from user's current shop context |
| `GET /api/products` | Filter by `shop_id` from current shop context |
| `GET /api/admin/*` | Verify user has role for `shop_id` |
| `GET /api/staff/*` | Verify staff assigned to `shop_id` |
| `PUT /api/tank-notes/{tank_id}` | Shop owner: edit shop_note; Customer: edit customer_note |

### 3. Cross-Shop Prevention

```python
# Every shop-scoped query MUST include:
async def get_bookings(shop_id: str, ...):
    # NEVER query without shop_id for admin/staff views
    query = {"shop_id": shop_id, ...}
    
# Validation on write:
async def create_booking(booking_data: dict, current_user: dict):
    # Inject shop_id from user's context
    booking_data["shop_id"] = current_user["current_shop_id"]
    
    # Verify shop_id matches user's connected shops
    if booking_data["shop_id"] not in current_user.get("connected_shops", []):
        raise HTTPException(403, "Not connected to this shop")
```

### 4. Tank Notes Permission Enforcement

```python
# Tank belongs to customer - shop_note stored separately
async def update_tank_shop_note(tank_id: str, shop_id: str, note: str, current_user: dict):
    # Only shop owner/admin can edit shop notes
    if current_user["role"] not in ["shop_admin", "super_admin"]:
        raise HTTPException(403, "Only shop owner can edit shop notes")
    
    # Upsert into tank_shop_notes collection
    await db.tank_shop_notes.update_one(
        {"tank_id": tank_id, "shop_id": shop_id},
        {"$set": {"shop_note": note, "updated_by": current_user["user_id"], "updated_at": now}},
        upsert=True
    )

async def update_tank_customer_note(tank_id: str, note: str, current_user: dict):
    # Only tank owner can edit customer note
    tank = await db.user_tanks.find_one({"id": tank_id})
    if tank["user_id"] != current_user["user_id"]:
        raise HTTPException(403, "Only tank owner can edit customer notes")
    
    await db.user_tanks.update_one(
        {"id": tank_id},
        {"$set": {"customer_note": note}}
    )
```

### 5. Staff Access Control

```python
# Staff can only access their assigned work
async def get_staff_work_items(current_user: dict):
    # Must verify staff is assigned to the shop
    shop_id = current_user["current_shop_id"]
    
    # Query only work items where staff is assigned
    return await db.work_items.find({
        "shop_id": shop_id,
        "staff_assignments.staff_id": current_user["user_id"]
    }).to_list(100)

# Staff cannot access customer data outside their assignments
async def get_tank_for_staff(work_item_id: str, current_user: dict):
    # First verify the work item is assigned to this staff
    work_item = await db.work_items.find_one({
        "id": work_item_id,
        "staff_assignments.staff_id": current_user["user_id"]
    })
    if not work_item:
        raise HTTPException(403, "Not assigned to this work")
    
    # Then get tank details (limited view)
    # Staff should see tank info but NOT edit notes
```

---

# SUMMARY: WHAT NEEDS APPROVAL

## Schema Changes
1. ✅ Add `shop_id` to: bookings, amc_plans, product_orders, products, services, gallery, reviews, slot_locks
2. ✅ Add `tank_id` to: bookings, amc_plans (reference actual tank)
3. ✅ Add snapshot fields for historical integrity
4. ✅ Create new collection: `tank_shop_notes` (for shop-specific tank notes)
5. ✅ Create new collection: `attendance` (for staff check-in/out)

## Migration Decisions Needed
1. **Default Shop for Legacy Records:** Which shop_id should be assigned to existing 164 bookings, 22 orders, 9 AMC plans?
   - Option A: First active shop (TEST Shop 6660)
   - Option B: Create a "Legacy/Migration" shop
   - Option C: Leave null and require manual assignment

2. **Tank Linking:** Existing bookings use `tank_size` string, not `tank_id`
   - Option A: Leave tank_id null, UI prompts to link
   - Option B: Attempt auto-match by user_id + tank_size
   - Option C: Ignore for historical records, enforce only for new

3. **Products/Services Sharing:** 
   - Option A: Each shop has separate products (full isolation)
   - Option B: Shared catalog with shop-level visibility toggle
   - Recommendation: **Full isolation** (separate products per shop)

---

# ⚠️ STOP - AWAITING APPROVAL

**No code changes will be made until explicit approval is received.**

Please confirm:
1. Schema changes as designed above
2. Default shop for legacy records (Option A/B/C)
3. Tank linking strategy (Option A/B/C)
4. Products/Services isolation approach
