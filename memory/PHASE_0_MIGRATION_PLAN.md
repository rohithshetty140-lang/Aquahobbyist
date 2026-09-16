# PHASE 0: FINAL MIGRATION PLAN
## Multi-Shop Schema Migration for MongoDB

**Status:** AWAITING APPROVAL - No changes made yet  
**Database:** MongoDB (production)  
**PostgreSQL:** PAUSED (not part of this migration)

---

# EXECUTIVE SUMMARY

| Category | Count | Action |
|----------|-------|--------|
| Records requiring shop_id | 280 | Assign to Legacy Shop |
| Records where tank_id = null | 173 | Keep null (historical) |
| Records confidently mappable to real shop | **0** | None have shop data |
| Records requiring Legacy Shop | **280** | All transactional data |
| New collections to create | 2 | tank_shop_notes, attendance |
| Indexes to create | 25 | See Section E |

---

# A. EXACT COLLECTIONS TO BE MODIFIED

## A.1 Collections Requiring shop_id Addition

| Collection | Current Records | Fields to Add | Notes |
|------------|-----------------|---------------|-------|
| `bookings` | 164 | `shop_id`, `tank_id` | All get Legacy Shop, tank_id = null |
| `amc_plans` | 9 | `shop_id`, `tank_id` | All get Legacy Shop, tank_id = null |
| `product_orders` | 22 | `shop_id` | All get Legacy Shop |
| `products` | 3 | `shop_id`, `is_active` (already exists) | All get Legacy Shop |
| `services` | 2 | `shop_id` | All get Legacy Shop |
| `gallery` | 5 | `shop_id` | All get Legacy Shop |
| `reviews` | 13 | `shop_id` | All get Legacy Shop |
| `slot_locks` | 36 | `shop_id` | All get Legacy Shop |
| `notifications` | 26 | `shop_id` (nullable) | Set to null (user-scoped) |
| `work_items` | 4 | Already has `shop_id` | Update null → Legacy Shop |

## A.2 Collections NOT Modified (Correct As-Is)

| Collection | Records | Reason |
|------------|---------|--------|
| `users` | 37 | Global identity - uses `connected_shops[]` |
| `user_tanks` | 3 | Customer-owned, NOT shop-scoped |
| `shops` | 2 | Is the shop entity itself |

## A.3 New Collections to Create

| Collection | Purpose |
|------------|---------|
| `tank_shop_notes` | Shop-specific notes for customer tanks |
| `attendance` | Staff check-in/check-out records |

---

# B. EXACT FIELDS TO BE ADDED

## B.1 bookings Collection

```javascript
// BEFORE (sample)
{
  "id": "uuid",
  "user_id": "customer-uuid",
  "user_name": "Customer Name",
  "user_phone": "9876543210",
  "service_type": "Aquarium Setup",
  "tank_size": "medium",
  "date": "2025-01-15",
  "time_slot": "10:00 AM - 12:00 PM",
  "status": "completed",
  "price_range": "1500-2000",
  "notes": "...",
  "created_at": "...",
  "updated_at": "..."
}

// AFTER (fields added)
{
  // ... existing fields ...
  "shop_id": "LEGACY_SHOP_ID",           // NEW: Added for tenant isolation
  "tank_id": null,                        // NEW: null for historical records
  "snapshot_service_name": "Aquarium Setup",  // NEW: Copy from service_type
  "snapshot_customer_name": "Customer Name",  // NEW: Copy from user_name
  "snapshot_customer_phone": "9876543210",    // NEW: Copy from user_phone
  "snapshot_address": null,                   // NEW: null for historical
  "migrated_at": "2025-12-XX"                // NEW: Migration timestamp
}
```

## B.2 amc_plans Collection

```javascript
// BEFORE
{
  "id": "uuid",
  "customer_id": "uuid",
  "customer_name": "...",
  "customer_phone": "...",
  "plan_name": "Monthly AMC",
  "tank_size": "large",
  "total_visits": 12,
  "completed_visits": 5,
  "status": "active",
  ...
}

// AFTER (fields added)
{
  // ... existing fields ...
  "shop_id": "LEGACY_SHOP_ID",           // NEW
  "tank_id": null,                        // NEW: null for historical
  "snapshot_plan_name": "Monthly AMC",    // NEW: Copy from plan_name
  "snapshot_customer_name": "...",        // NEW: Copy from customer_name
  "snapshot_customer_phone": "...",       // NEW: Copy from customer_phone
  "migrated_at": "2025-12-XX"
}
```

## B.3 product_orders Collection

```javascript
// BEFORE
{
  "id": "uuid",
  "user_id": "uuid",
  "items": [
    {"product_id": "uuid", "name": "Filter", "price": 150, "quantity": 3, "subtotal": 450}
  ],
  "total": 450,
  "status": "delivered",
  ...
}

// AFTER (fields added)
{
  // ... existing fields ...
  "shop_id": "LEGACY_SHOP_ID",           // NEW
  "snapshot_customer_name": "...",        // NEW
  "snapshot_customer_phone": "...",       // NEW
  "migrated_at": "2025-12-XX",
  "items": [
    {
      "product_id": "uuid",
      "name": "Filter",                   // Rename to snapshot_name in new orders
      "price": 150,                       // Rename to snapshot_price in new orders
      "quantity": 3,
      "subtotal": 450
    }
  ]
}
// Note: Existing items already have name/price which serve as snapshots
// No change needed to item structure for historical data
```

## B.4 products Collection

```javascript
// BEFORE
{
  "id": "uuid",
  "name": "Filter",
  "price": 150,
  "category": "General",
  "stock": 10,
  "is_active": true,
  ...
}

// AFTER (fields added)
{
  // ... existing fields ...
  "shop_id": "LEGACY_SHOP_ID",           // NEW
  "migrated_at": "2025-12-XX"
}
```

## B.5 services Collection

```javascript
// BEFORE
{
  "id": "uuid",
  "name": "Aquarium Cleaning",
  "pricing": {...},
  "is_active": true,
  ...
}

// AFTER (fields added)
{
  // ... existing fields ...
  "shop_id": "LEGACY_SHOP_ID",           // NEW
  "migrated_at": "2025-12-XX"
}
```

## B.6 Other Collections (gallery, reviews, slot_locks)

```javascript
// Add to each:
{
  // ... existing fields ...
  "shop_id": "LEGACY_SHOP_ID",           // NEW
  "migrated_at": "2025-12-XX"
}
```

## B.7 New Collection: tank_shop_notes

```javascript
// Schema
{
  "id": "uuid",                          // Unique ID
  "tank_id": "uuid",                     // Reference to user_tanks.id
  "shop_id": "uuid",                     // Reference to shops.id
  "shop_note": "string",                 // Shop Owner editable, Staff view-only
  "updated_by": "uuid",                  // User who last updated
  "updated_at": "ISO datetime",
  "created_at": "ISO datetime"
}
// Unique constraint: (tank_id, shop_id)
```

## B.8 New Collection: attendance

```javascript
// Schema
{
  "id": "uuid",
  "shop_id": "uuid",                     // Required
  "staff_id": "uuid",                    // Reference to users.id
  "date": "YYYY-MM-DD",                  // Shop local date
  "first_check_in": "ISO datetime",      // Server time
  "last_check_out": "ISO datetime",      // Server time
  "check_events": [                      // Array of all check in/out events
    {"time": "ISO datetime", "type": "in"},
    {"time": "ISO datetime", "type": "out"},
    ...
  ],
  "status": "checked_in|checked_out|auto_closed",
  "created_at": "ISO datetime",
  "updated_at": "ISO datetime"
}
// Unique constraint: (shop_id, staff_id, date)
```

---

# C. LEGACY SHOP HANDLING

## C.1 Create Legacy/System Shop

```javascript
// New shop document to be inserted
{
  "id": "00000000-0000-0000-0000-000000000001",  // Well-known UUID
  "name": "Legacy Data (System)",
  "code": "LEGACY",
  "description": "System shop for historical data migrated before multi-shop support",
  "status": "system",                            // NOT 'active' - hidden from selection
  "is_system": true,                             // Flag to exclude from customer queries
  "owner_id": null,
  "address": "System",
  "city": "System",
  "created_at": "2025-12-XX",
  "migrated_data": true
}
```

## C.2 Exclusion from Customer Shop Selection

```javascript
// API queries must exclude system shops:
db.shops.find({ 
  "status": "active",
  "is_system": { "$ne": true }  // Exclude Legacy Shop
})
```

---

# D. RECORD COUNTS AND MAPPING

## D.1 Records by Confidence Level

| Category | Count | Action |
|----------|-------|--------|
| **Confidently mappable to real shop** | **0** | No records have shop references |
| **Requiring Legacy Shop** | **280** | All transactional records |

### Breakdown:
- Bookings: 164 → Legacy Shop
- AMC Plans: 9 → Legacy Shop
- Orders: 22 → Legacy Shop
- Products: 3 → Legacy Shop
- Services: 2 → Legacy Shop
- Gallery: 5 → Legacy Shop
- Reviews: 13 → Legacy Shop
- Slot Locks: 36 → Legacy Shop
- Work Items: 4 → Legacy Shop (update null → Legacy)
- Notifications: 26 → shop_id = null (user-scoped, no change)

## D.2 Tank ID Handling

| Collection | Records | tank_id Value |
|------------|---------|---------------|
| Bookings (historical) | 164 | `null` |
| AMC Plans (historical) | 9 | `null` |
| **NEW bookings** | future | **Required - must reference valid tank** |
| **NEW AMC** | future | **Required - must reference valid tank** |

## D.3 Records That Cannot Be Safely Migrated

| Issue | Count | Resolution |
|-------|-------|------------|
| None identified | 0 | All records have required base fields |

All 280 records can be safely migrated with `shop_id = LEGACY_SHOP_ID`.

---

# E. EXACT INDEXES TO BE CREATED (MongoDB)

## E.1 Bookings Indexes

```javascript
// Shop-scoped queries
db.bookings.createIndex({ "shop_id": 1, "status": 1 })
db.bookings.createIndex({ "shop_id": 1, "date": 1 })
db.bookings.createIndex({ "shop_id": 1, "date": 1, "time_slot": 1 })
db.bookings.createIndex({ "shop_id": 1, "user_id": 1 })

// Customer queries (cross-shop)
db.bookings.createIndex({ "user_id": 1, "status": 1 })
db.bookings.createIndex({ "user_id": 1, "created_at": -1 })

// Tank history
db.bookings.createIndex({ "tank_id": 1 })
```

## E.2 AMC Indexes

```javascript
db.amc_plans.createIndex({ "shop_id": 1, "status": 1 })
db.amc_plans.createIndex({ "shop_id": 1, "customer_id": 1 })
db.amc_plans.createIndex({ "customer_phone": 1 })
db.amc_plans.createIndex({ "tank_id": 1 })
```

## E.3 Orders Indexes

```javascript
db.product_orders.createIndex({ "shop_id": 1, "status": 1 })
db.product_orders.createIndex({ "shop_id": 1, "created_at": -1 })
db.product_orders.createIndex({ "user_id": 1, "created_at": -1 })
```

## E.4 Products/Services Indexes

```javascript
db.products.createIndex({ "shop_id": 1, "is_active": 1 })
db.products.createIndex({ "shop_id": 1, "category": 1 })

db.services.createIndex({ "shop_id": 1, "is_active": 1 })
```

## E.5 New Collections Indexes

```javascript
// tank_shop_notes - Unique per tank+shop
db.tank_shop_notes.createIndex(
  { "tank_id": 1, "shop_id": 1 }, 
  { unique: true }
)

// attendance - Unique per staff+shop+date
db.attendance.createIndex(
  { "shop_id": 1, "staff_id": 1, "date": 1 }, 
  { unique: true }
)
db.attendance.createIndex({ "shop_id": 1, "date": 1 })
```

## E.6 Other Collection Indexes

```javascript
db.gallery.createIndex({ "shop_id": 1, "created_at": -1 })
db.reviews.createIndex({ "shop_id": 1, "status": 1 })
db.slot_locks.createIndex(
  { "shop_id": 1, "date": 1, "time_slot": 1 }, 
  { unique: true }
)
db.work_items.createIndex({ "shop_id": 1, "schedule_date": 1, "status": 1 })
db.work_items.createIndex({ "shop_id": 1, "staff_assignments.staff_id": 1 })
```

**Total indexes: 25**

---

# F. ROLLBACK / SAFETY APPROACH

## F.1 Pre-Migration Backup

```javascript
// Export all affected collections before migration
const collections = [
  'bookings', 'amc_plans', 'product_orders', 'products', 
  'services', 'gallery', 'reviews', 'slot_locks', 'work_items'
];

// Create timestamped backup
for (const coll of collections) {
  db[coll].aggregate([
    { $out: `backup_${coll}_20251216` }
  ]);
}
```

## F.2 Migration Script with Validation

```javascript
// Each migration step validates before proceeding
async function migrateCollection(collName, updates) {
  const countBefore = await db[collName].countDocuments({});
  
  // Apply migration
  await db[collName].updateMany({}, updates);
  
  const countAfter = await db[collName].countDocuments({});
  const withShopId = await db[collName].countDocuments({ shop_id: { $exists: true } });
  
  // Validate
  if (countBefore !== countAfter) {
    throw new Error(`Record count mismatch: ${countBefore} → ${countAfter}`);
  }
  if (withShopId !== countAfter) {
    throw new Error(`Not all records have shop_id: ${withShopId}/${countAfter}`);
  }
  
  return { success: true, migrated: countAfter };
}
```

## F.3 Rollback Script

```javascript
// If migration fails, restore from backup
async function rollback(collName) {
  const backupColl = `backup_${collName}_20251216`;
  
  // Drop modified collection
  await db[collName].drop();
  
  // Restore from backup
  await db[backupColl].aggregate([
    { $out: collName }
  ]);
  
  // Verify restore
  const count = await db[collName].countDocuments({});
  console.log(`Restored ${collName}: ${count} records`);
}
```

## F.4 Field-Level Rollback (Surgical)

```javascript
// Remove added fields without dropping collection
async function rollbackFields(collName) {
  await db[collName].updateMany({}, {
    $unset: {
      shop_id: "",
      tank_id: "",
      snapshot_service_name: "",
      snapshot_customer_name: "",
      snapshot_customer_phone: "",
      snapshot_address: "",
      migrated_at: ""
    }
  });
}
```

---

# G. MIGRATION EXECUTION PLAN

## Step 1: Create Backup (5 minutes)
- Export all 9 collections to backup collections
- Verify backup counts match originals

## Step 2: Create Legacy Shop (1 minute)
- Insert Legacy Data (System) shop with well-known UUID
- Verify shop is created with `is_system: true`

## Step 3: Migrate Collections (per collection, ~10 minutes total)

| Order | Collection | Action |
|-------|------------|--------|
| 1 | products | Add shop_id |
| 2 | services | Add shop_id |
| 3 | bookings | Add shop_id, tank_id, snapshots |
| 4 | amc_plans | Add shop_id, tank_id, snapshots |
| 5 | product_orders | Add shop_id, snapshots |
| 6 | gallery | Add shop_id |
| 7 | reviews | Add shop_id |
| 8 | slot_locks | Add shop_id |
| 9 | work_items | Update null shop_id → Legacy |

## Step 4: Create New Collections (2 minutes)
- Create tank_shop_notes (empty)
- Create attendance (empty)

## Step 5: Create Indexes (5 minutes)
- Create all 25 indexes
- Verify index creation

## Step 6: Validation (5 minutes)
- Verify all records have shop_id
- Verify record counts match pre-migration
- Verify Legacy Shop exists and is excluded from active queries
- Test sample queries

## Step 7: Update API Code (separate phase)
- Update all routers to use shop_id
- Add shop context injection
- Add permission checks
- **This is Phase 1 - NOT part of this migration**

---

# H. ACCEPTANCE CRITERIA

After migration, the following must be true:

1. ✅ All 280 transactional records have `shop_id` = Legacy Shop ID
2. ✅ All 164 bookings have `tank_id` = null (historical)
3. ✅ All 9 AMC plans have `tank_id` = null (historical)
4. ✅ Legacy Shop exists with `is_system: true` and `status: "system"`
5. ✅ Legacy Shop does NOT appear in customer shop selection queries
6. ✅ User tanks remain unchanged (customer-owned, no shop_id)
7. ✅ Users collection remains unchanged (global identity)
8. ✅ All 25 indexes created successfully
9. ✅ Backup collections exist for rollback
10. ✅ Application continues to function (backward compatible)

---

# ⚠️ STOP - AWAITING APPROVAL

**No database changes will be made until you approve this plan.**

**Summary:**
- 280 records → Legacy Shop
- 173 bookings/AMC → tank_id = null
- 0 records confidently mappable to real shops
- 25 indexes to create
- 2 new collections (empty)
- Full backup + rollback strategy ready

**Please confirm to proceed with migration execution.**
