# AQUAWORLD NATURE GALLERY V2.0
# MASTER DOCUMENT ARCHITECTURE ANALYSIS

**Document Source:** Notes 2 - shop.pdf (66 pages)  
**Analysis Date:** December 2025  
**Status:** AWAITING USER ARCHITECTURE APPROVAL

---

## EXECUTIVE SUMMARY

The master document defines a **multi-tenant Aquarium CRM + ERP platform** supporting:
- 4 distinct user roles: Customer, Staff, Shop Owner, Super Admin
- Multi-shop architecture where one user can belong to multiple shops with different roles
- Tank-centric transaction model (Booking/AMC/Service → one Tank)
- Feature/subscription entitlement system controlled by Super Admin
- Target scale: 5,000+ shops, lakhs of customers, millions of transactions

**Critical Architecture Decision Required:**
The document explicitly states "Prefer PostgreSQL for the primary transactional database" (Page 61), but the current application uses MongoDB. This requires user decision before implementation.

---

## A. MODULE LIST

### DOCUMENT REQUIREMENT

| Module | Description | Roles |
|--------|-------------|-------|
| **Authentication** | OTP/PIN/Biometric login, session management | All |
| **Customer Module** | Home, Shop, Book, Profile with tank management | Customer |
| **Staff Module** | Tasks, Check-In/Out, Attendance | Staff |
| **Shop Owner Module** | Dashboard, Customers, Shop, Business, Tasks, Profile | Shop Owner |
| **Super Admin Module** | Platform management, subscriptions, features, analytics | Super Admin |
| **Tank Management** | Customer tank CRUD, notes (customer + shop) | Customer, Shop Owner, Staff (view) |
| **Booking/Service** | Service booking with tank linkage | Customer, Staff, Shop Owner |
| **AMC** | Annual maintenance contracts with visit tracking | Customer, Staff, Shop Owner |
| **Orders** | Product orders with inventory management | Customer, Staff (delivery), Shop Owner |
| **Product Requests** | Customer requests for unavailable products | Customer, Shop Owner |
| **Payments** | Razorpay integration, COD, shop-specific accounts | Customer, Shop Owner, Super Admin |
| **Attendance** | Staff check-in/out, auto-checkout, GPS-ready | Staff, Shop Owner |
| **Notifications** | Event-driven notifications | All |
| **AI Services** | AI assistant with entitlement/limits | Customer, Shop Owner (view), Super Admin |
| **Subscriptions/Features** | Feature registry, plans, entitlements | Super Admin |
| **Analytics** | Dashboard analytics, platform analytics | Shop Owner, Super Admin |
| **Help & Support** | FAQs, How-to, Problem reporting | All |
| **Global Masters** | Countries, States, Cities, Pincodes, Timezones | Super Admin |
| **Audit & Security** | Action logging, data isolation | Super Admin |

### TECHNICAL RECOMMENDATION
- Implement as modular FastAPI routers with clear separation
- Each module should have its own models, services, and routes
- Use dependency injection for cross-module services

### MISSING / AMBIGUOUS INFORMATION
- [ ] No explicit module for "Delivery" - document says deliveries stay in Orders
- [ ] Staff salary/incentive calculation mentioned but not detailed
- [ ] Loyalty program mentioned as future but no specification

---

## B. PER-ROLE NAVIGATION

### DOCUMENT REQUIREMENT

#### Customer (Bottom Navigation)
```
Home → Shop → Book → Profile
```
- **Home:** Gallery slider, My Activities, Recent Orders, AI Assistant, Connect with Shop (WhatsApp/Instagram)
- **Shop:** Search, Categories, Products, Cart, Order History, Product Requests
- **Book:** New Booking (Services), AMC, Booking History
- **Profile:** My Tanks, Addresses, Connected Shops, Request New Role, Help, Logout

#### Staff (Bottom Navigation)
```
Home → Tasks → Profile
```
- **Home:** Today's Tasks (Pending/Completed), Check-In/Check-Out, Activity Count
- **Tasks:** Task list with Customer, Tank, Service/Order, Status, Action
- **Profile:** Name, Photo, Assigned Shop, Attendance/History, Task History, Help, Logout

#### Shop Owner (Bottom Navigation)
```
Dashboard → Customers → Shop → Business → Tasks → Profile
```
- **Dashboard:** Period filters, Summary cards, Today's Tasks
- **Customers:** Work table, Customer workspace
- **Shop:** Products, Categories, Gallery, Product Requests
- **Business:** Shop Info, Services, AMC Plans, Staff, Operations, Payments, Social, Export, AI Services
- **Tasks:** Task assignment, status management
- **Profile:** Owner profile, Help, Logout

#### Super Admin (Side Navigation)
```
Dashboard
Shops (Requests, All Shops, Activity)
Users & Roles (Customers, Shop Owners, Staff, Roles)
Subscriptions & Features (Plans, Feature Registry, Entitlements, Usage, Status)
Analytics (Platform, Revenue, Growth, Shop Performance)
Payments (Razorpay, Monitoring)
AI Management (Overview, Usage, Configuration)
Help & Support (FAQs, How to Use, Problems)
Global Masters (Locations, Pincodes, Timezones, Units)
Notifications
Platform Health
Audit & Security
Platform Settings
Profile / Logout
```

### TECHNICAL RECOMMENDATION
- Implement role-based routing in React with lazy loading per role
- Backend must validate role+shop access on every API call
- Use React Router with protected route wrappers

### CONFLICTS / CONTRADICTIONS
- Page 22: "Dashboard → Customers → Shop → Business → Tasks → Profile" 
- Page 43: "Dashboard → business overview, Customers → customer master..."
- These are consistent but redundant specifications

---

## C. DATABASE ENTITIES / TABLES

### DOCUMENT REQUIREMENT

| Entity | Key Fields | Shop-Scoped |
|--------|-----------|-------------|
| **User** | id, mobile, pin_hash, name, profile_photo | No (global) |
| **Role** | id, user_id, shop_id, role_type (customer/staff/shop_owner/super_admin) | Yes |
| **Shop** | id, name, logo, address, contact, gst, timezone, status | No (global) |
| **ShopRequest** | id, user_id, shop details, documents, status, remarks | No |
| **Customer** | user_id, shop_id (linked via Role) | Yes |
| **Tank** | id, customer_id, name, photo, size, type, livestock, customer_note, shop_note | Yes |
| **Product** | id, shop_id, name, photo, category_id, price, description, stock, active | Yes |
| **Category** | id, shop_id, name, active | Yes |
| **Service** | id, shop_id, category (setup/maintenance), name, description, tank_size, unit, price, active | Yes |
| **ExtraCharge** | id, shop_id, service_id, name, amount, active | Yes |
| **AMCPlan** | id, shop_id, name, duration, visit_frequency, num_visits, tank_size, price, active | Yes |
| **Booking** | id, shop_id, customer_id, tank_id, service_id, slot_id, date, time, status, assigned_staff | Yes |
| **AMC** | id, shop_id, customer_id, tank_id, plan_id, start_date, status, payment_status | Yes |
| **AMCVisit** | id, amc_id, visit_number, scheduled_date, status, staff_id, customer_confirmed | Yes |
| **Order** | id, shop_id, customer_id, items[], total, payment_method, payment_status, status | Yes |
| **OrderItem** | id, order_id, product_id, quantity, price_at_purchase, product_name_snapshot | Yes |
| **ProductRequest** | id, shop_id, customer_id, item_name, photo, notes, status | Yes |
| **Task** | id, shop_id, type (booking/amc_visit/order), reference_id, tank_id, customer_id, assigned_staff[], status, due_date, priority | Yes |
| **TaskHistory** | id, task_id, status_from, status_to, changed_by, timestamp, reason | Yes |
| **Attendance** | id, staff_id, shop_id, date (shop local), first_check_in, last_check_out, working_minutes, auto_checkout | Yes |
| **AttendanceEvent** | id, attendance_id, event_type (check_in/check_out), timestamp_utc, gps_lat, gps_lng, gps_accuracy | Yes |
| **Payment** | id, shop_id, order_id/booking_id/amc_id, amount, method, razorpay_order_id, razorpay_payment_id, status, verified_at | Yes |
| **Notification** | id, user_id, shop_id, type, title, body, read, created_at | Yes |
| **Gallery** | id, shop_id, image_url, caption, display_order, active | Yes |
| **TimeSlot** | id, shop_id, day_of_week, start_time, end_time, active | Yes |
| **BlockedDate** | id, shop_id, date, reason | Yes |
| **WorkingDay** | id, shop_id, day_of_week, available | Yes |
| **ShopConfig** | id, shop_id, reschedule_restriction_hours, online_payment_enabled, cod_enabled, min_order_value | Yes |
| **SocialLinks** | id, shop_id, whatsapp, instagram, facebook | Yes |
| **Plan** | id, name, description, price, billing_cycle, active | No (global) |
| **Feature** | id, name, description, limit_type, applicable_roles[], active | No (global) |
| **PlanFeature** | id, plan_id, feature_id, limit_value | No (global) |
| **ShopSubscription** | id, shop_id, plan_id, status (trial/active/expired/suspended/cancelled), start_date, end_date | Yes |
| **ShopFeatureOverride** | id, shop_id, feature_id, limit_value, enabled | Yes |
| **FeatureUsage** | id, shop_id, feature_id, period, usage_count | Yes |
| **RazorpayAccount** | id, shop_id, account_id, connection_status, kyc_status, activation_status | Yes |
| **AuditLog** | id, user_id, role, shop_id, action, resource_type, resource_id, old_value, new_value, timestamp, ip_address | Yes (or global) |
| **FAQ** | id, question, answer, active | No (global) |
| **HowToUse** | id, title, content, active | No (global) |
| **ProblemReport** | id, user_id, role, shop_id, problem, status, resolution, created_at | Yes |
| **GlobalMaster** | type (country/state/city/pincode/timezone/unit), code, name, parent_code | No (global) |

### TECHNICAL RECOMMENDATION

**If staying with MongoDB:**
- Use embedded documents for: OrderItem in Order, TaskHistory in Task
- Reference IDs for: Tank→Customer, Booking→Tank, etc.
- Create compound indexes: (shop_id, status), (shop_id, date), (customer_id, shop_id)
- Use transactions for atomic operations (MongoDB 4.0+)

**If migrating to PostgreSQL:**
- Use proper foreign keys with cascading deletes/updates
- Use JSONB for flexible fields (extra_charges, metadata)
- Use PostgreSQL's native UUID for IDs
- Use timestamptz for all timestamps
- Implement row-level security for shop isolation

### ARCHITECTURAL RISKS
- **MongoDB vs PostgreSQL:** Document explicitly prefers PostgreSQL (Page 61). Current system uses MongoDB. Migration is non-trivial.
- **Multi-tenancy:** shop_id isolation must be enforced at every query level
- **Historical snapshots:** Order must store price_at_purchase, product_name_snapshot to preserve history

### MISSING / AMBIGUOUS INFORMATION
- [ ] Address entity structure not detailed (Page 14 mentions "Addresses" in profile)
- [ ] Customer address vs Shop address relationship unclear
- [ ] Delivery address per order vs saved addresses unclear
- [ ] Staff-to-Shop relationship: Can staff belong to multiple shops? Document unclear

---

## D. ENTITY RELATIONSHIPS

### DOCUMENT REQUIREMENT

```
User (1) ────────────── (N) Role
                              │
                              ├── Customer Role → Shop
                              ├── Staff Role → Shop
                              ├── Shop Owner Role → Shop
                              └── Super Admin Role → Platform

Customer (1) ────────── (N) Tank
                              │
                              └── Tank (1) ────── (N) Booking
                                           ────── (N) AMC
                                           ────── (N) AMCVisit

Shop (1) ────────────── (N) Product
                        (N) Service
                        (N) AMCPlan
                        (N) Category
                        (N) TimeSlot
                        (N) Gallery
                        (N) Staff
                        (N) Customer (via Role)
                        (1) ShopConfig
                        (1) SocialLinks
                        (1) ShopSubscription
                        (N) RazorpayAccount

Order (1) ────────────── (N) OrderItem ────── (1) Product (snapshot)

Task ───────────────── References: Booking | AMCVisit | Order
                        (N) Assigned Staff
                        (N) TaskHistory

Plan (1) ────────────── (N) PlanFeature ────── (N) Feature
Shop (1) ────────────── ShopSubscription ────── Plan
                        (N) ShopFeatureOverride ────── Feature
```

### TECHNICAL RECOMMENDATION
- Use foreign key constraints (PostgreSQL) or application-level validation (MongoDB)
- Implement soft delete (active/inactive) for referenced entities
- Never cascade delete transactional data

### CONFLICTS / CONTRADICTIONS
- None identified in relationships

---

## E. API / MODULE BOUNDARIES

### DOCUMENT REQUIREMENT

Based on the modular backend requirement (Page 61-62):

| API Prefix | Module | Key Endpoints |
|------------|--------|---------------|
| `/api/auth` | Authentication | login, verify-otp, create-pin, logout, refresh |
| `/api/users` | Users | profile, update, addresses |
| `/api/shops` | Shops | list, connect, disconnect, switch-active, info |
| `/api/shop-requests` | Shop Onboarding | create, list, update-status (Super Admin) |
| `/api/tanks` | Tank Management | CRUD, notes |
| `/api/products` | Products | CRUD, categories, search, stock |
| `/api/services` | Services | CRUD, extra-charges |
| `/api/bookings` | Bookings | create, reschedule, cancel, list, slots |
| `/api/amc` | AMC | plans, subscribe, visits, confirm |
| `/api/orders` | Orders | create, list, status, payment |
| `/api/product-requests` | Product Requests | create, list, update-status |
| `/api/tasks` | Tasks | list, assign, update-status, history |
| `/api/attendance` | Attendance | check-in, check-out, history, corrections |
| `/api/payments` | Payments | create-order, verify, webhook |
| `/api/notifications` | Notifications | list, mark-read, preferences |
| `/api/gallery` | Gallery | CRUD, reorder |
| `/api/config` | Shop Config | get, update (operations, payments, social) |
| `/api/subscriptions` | Subscriptions | plans, features, entitlements, usage |
| `/api/ai` | AI Services | ask, usage, availability |
| `/api/analytics` | Analytics | dashboard, reports, exports |
| `/api/admin` | Super Admin | shops, users, platform-health, audit |
| `/api/masters` | Global Masters | locations, timezones, units |
| `/api/help` | Help & Support | faqs, how-to, report-problem |

### TECHNICAL RECOMMENDATION
- Use FastAPI APIRouter for each module
- Implement dependency injection for auth, shop context, rate limiting
- Version APIs: `/api/v1/...`
- Document with OpenAPI/Swagger

### MISSING / AMBIGUOUS INFORMATION
- [ ] API versioning strategy not specified
- [ ] Rate limiting thresholds not specified
- [ ] File upload endpoints not detailed

---

## F. PERMISSION MATRIX

### DOCUMENT REQUIREMENT

| Resource | Customer | Staff | Shop Owner | Super Admin |
|----------|----------|-------|------------|-------------|
| **Own Profile** | RW | RW | RW | RW |
| **Own Tanks** | CRUD | R (assigned only) | R | R |
| **Tank Customer Note** | RW | R | R | R |
| **Tank Shop Note** | R | R | RW | R |
| **Products (Shop)** | R | R | CRUD | R |
| **Services (Shop)** | R | R | CRUD | R |
| **Own Bookings** | CRU, Cancel* | Update Status | CRUD, Assign | R |
| **Own AMC** | R, Confirm Visit | Update Status | CRUD, Assign | R |
| **Own Orders** | CR, Cancel* | Update Delivery | CRUD | R |
| **Product Requests** | CRU, Cancel* | - | RU | R |
| **Tasks (Shop)** | - | R/Update (assigned) | CRUD | R |
| **Staff (Shop)** | - | R (self) | CRUD | R |
| **Attendance** | - | Check-In/Out, R (self) | R, Correct | R |
| **Shop Config** | - | - | RW | R (view), W (timezone) |
| **Shop Gallery** | R | - | CRUD | R |
| **Analytics (Shop)** | - | - | R | R |
| **Plans/Features** | - | - | - | CRUD |
| **Shop Entitlements** | - | R (via AI view) | R | RW |
| **Platform Analytics** | - | - | - | R |
| **Global Masters** | - | - | - | CRUD |
| **Audit Logs** | - | - | - | R |

*Cancel subject to business rules (timing restrictions, status)

### TECHNICAL RECOMMENDATION
- Implement role+shop middleware that validates on every request
- Use FastAPI dependencies for permission checks
- Never rely on frontend hiding alone

### ARCHITECTURAL RISKS
- Cross-shop data leakage if shop_id validation is missed
- Staff accessing unassigned customer data

---

## G. BUSINESS RULES

### DOCUMENT REQUIREMENT

#### Tank Rules (Page 7-9)
1. One Customer → Multiple Tanks
2. One Booking/Service/AMC → Exactly ONE Tank (no multi-select)
3. Tank ID is the permanent reference; don't duplicate tank data in transactions
4. Customer Note: Customer edits, others view
5. Shop Note: Shop Owner edits, others view

#### Booking Rules (Page 5-6, 14)
1. Status flow: Requested → Confirmed → Assigned → In Progress → Done
2. Optional: Cancelled, Rescheduled
3. Customer can reschedule outside the configured restriction window
4. Slot booking must be atomic (prevent double-booking)

#### AMC Rules (Page 31-32)
1. One AMC = One Tank
2. AMC payment is upfront, not per-visit
3. Individual visits don't require payment
4. Visit completion requires Customer confirmation
5. Existing customers can be marked "Already Paid"

#### Order Rules (Page 26-27, 64)
1. Stock validation must be server-side during checkout
2. Successful orders reduce available stock atomically
3. Cancelled orders restore stock (based on workflow)
4. Historical orders retain price_at_purchase and product_name_snapshot
5. Out-of-stock products must not be orderable
6. Atomic inventory operations to prevent overselling

#### Product Request Rules (Page 13, 27-28)
1. Status: Requested → Confirmed → Arrived
2. Customer can cancel only in Requested status
3. Shop Owner can cancel in Requested or Confirmed status
4. Keep separate from Order system

#### Attendance Rules (Page 16-19)
1. One Staff + One Shop + One Shop Local Date = One Attendance Record
2. First Check-In = Start, Last Check-Out = End
3. Working hours = (Last Check-Out - First Check-In), no break deduction
4. Server time only; device time ignored
5. Auto Check-Out at 11:59 PM shop local time if not checked out
6. Staff cannot edit attendance; only Shop Owner can correct (with audit)

#### Task Rules (Page 19-20, 24)
1. Status: Assigned → In Progress → Completed
2. "Not Completed" requires mandatory reason selection
3. Staff can only access their assigned tasks
4. Task history records who changed what and when

#### Payment Rules (Page 37-38, 51)
1. Each shop has its own Razorpay account
2. Payment must be verified server-side via webhook
3. Never trust only browser/mobile success response
4. Razorpay handles KYC; Aquaworld stores connection status only
5. Never mix payment accounts between shops

#### Reschedule/Cancellation Rules (Page 35-36)
1. Shop Owner configures restriction window (12/24/48 hours)
2. Customer cannot reschedule within restriction window
3. Cancellation updates all modules: Customer status, Staff task, Shop Owner dashboard

#### Time/Timezone Rules (Page 29, 33-34, 45)
1. One Shop = One Fixed Timezone (set by Super Admin)
2. Store timestamps in UTC
3. Display using shop's fixed timezone
4. Server time is source of truth; never trust device time
5. Staff cannot manipulate attendance by changing device time

#### AI Rules (Page 39-40, 46, 49-50)
1. Super Admin controls: Global AI on/off, Shop AI on/off, limits
2. Shop Owner can only view AI availability/usage
3. Customer uses AI only when: Super Admin enabled, Shop enabled, limit available
4. Global kill switch overrides all shop settings
5. AI features must be in Feature Registry, not hard-coded

#### Subscription/Feature Rules (Page 46-49, 57-58)
1. Never hard-code subscription limits into the application
2. Check: User → Shop → Subscription → Feature Entitlement → Usage Limit → Access
3. Super Admin can override individual shop entitlements
4. Support limit types: Unlimited, Per Month, Per Day, Per User, Per Shop

### TECHNICAL RECOMMENDATION
- Implement each rule as a service-layer validation
- Use database transactions for atomic operations
- Create audit trail for all critical state changes

### MISSING / AMBIGUOUS INFORMATION
- [ ] Order status flow not explicitly detailed (Page 6 says "Use the simple order flow")
- [ ] Delivery workflow not detailed
- [ ] Payment failure retry logic not specified
- [ ] AI question types/categories not detailed

---

## H. BACKGROUND JOBS

### DOCUMENT REQUIREMENT (Page 3, 53-54)

| Job | Trigger | Action |
|-----|---------|--------|
| **Auto Check-Out** | 11:59 PM shop local time | Check out all checked-in staff |
| **Booking Reminders** | Configurable before booking time | Send notification to customer/staff |
| **AMC Visit Reminders** | Before scheduled visit | Send notification |
| **Analytics Aggregation** | Daily/Weekly/Monthly | Pre-compute dashboard metrics |
| **Notification Delivery** | Event-driven | Send push/SMS/email |
| **Stock Reservation Expiry** | After timeout | Release reserved stock |
| **Failed Job Retry** | On failure | Retry with backoff |
| **Database Backup** | Daily | Automated backup |
| **Cache Invalidation** | On data change | Clear relevant cache |

### TECHNICAL RECOMMENDATION
- Use Celery with Redis for job queue
- Implement dead-letter queue for failed jobs
- Add job status tracking table
- Use cron-like scheduling for time-based jobs

### MISSING / AMBIGUOUS INFORMATION
- [ ] Reminder timing (how many hours/minutes before) not specified
- [ ] Retry policy (max attempts, backoff) not specified
- [ ] Analytics aggregation granularity not detailed

---

## I. INTEGRATIONS

### DOCUMENT REQUIREMENT

| Integration | Purpose | Scope |
|-------------|---------|-------|
| **Razorpay** | Payment processing | Per-shop accounts, webhooks |
| **AI Provider** (OpenAI/etc) | AI Assistant | Platform-level, usage tracked per shop |
| **SMS/OTP Provider** | Authentication | Platform-level |
| **Push Notifications** | Mobile notifications | Platform-level |
| **Object Storage** (S3/etc) | File/image storage | Platform-level |
| **WhatsApp** | Customer contact | Shop-level (social link) |
| **Instagram** | Customer contact | Shop-level (social link) |
| **Google Maps** | GPS/Location (future) | Platform-level |

### TECHNICAL RECOMMENDATION
- Implement each integration behind a service interface
- Use environment variables for all credentials
- Create webhook signature verification for payments
- Use async file upload with progress tracking

### ARCHITECTURAL RISKS
- Razorpay account per shop adds complexity
- AI provider failure affects all shops

### MISSING / AMBIGUOUS INFORMATION
- [ ] SMS provider not specified
- [ ] Push notification provider not specified
- [ ] Email sending not mentioned (only SMS/OTP)
- [ ] File storage provider not specified

---

## J. SUBSCRIPTION / ENTITLEMENT ARCHITECTURE

### DOCUMENT REQUIREMENT (Page 46-49)

```
Plan (Basic/Pro/Enterprise)
    └── PlanFeature (limit per feature)
            └── Feature (AI Text, Photo AI, etc.)

Shop
    └── ShopSubscription (plan_id, status)
    └── ShopFeatureOverride (custom limits)
    └── FeatureUsage (tracked per period)
```

**Subscription Status Values:**
- Trial
- Active
- Expired
- Suspended
- Cancelled

**Limit Types:**
- Unlimited
- Per Month
- Per Day
- Per User
- Per Shop

**Access Check Flow:**
```
User Request → Shop → Subscription Status → Feature Entitlement → Usage Limit → Allow/Deny
```

### TECHNICAL RECOMMENDATION
- Implement as middleware that checks entitlement on every feature-gated endpoint
- Cache entitlements with shop-level invalidation
- Track usage atomically to prevent race conditions
- Create Feature Registry as a seed/master table

### CONFLICTS / CONTRADICTIONS
- None identified

---

## K. AI ARCHITECTURE

### DOCUMENT REQUIREMENT (Page 39-40, 49-50)

**Control Hierarchy:**
1. Global AI Kill Switch (Super Admin)
2. Shop AI Enabled/Disabled (Super Admin)
3. Feature-specific limits (Plan + Override)
4. Usage tracking per period

**Current Features:**
- AI Text Questions
- AI Photo Questions

**Future Features (registered but disabled):**
- Product Recommendation
- Aquarium Care Guidance
- Customer Assistant
- Shop Business Assistant
- Order Assistance
- AMC Intelligence
- Staff Assistant
- Business Analytics AI

### TECHNICAL RECOMMENDATION
- Implement AI service with provider abstraction (can swap OpenAI/etc)
- Track usage atomically (prevent over-limit due to race conditions)
- Cache AI availability check results
- Implement graceful degradation if AI provider fails

### MISSING / AMBIGUOUS INFORMATION
- [ ] AI response format not specified
- [ ] Context/memory per conversation not detailed
- [ ] Photo AI input/output format not detailed
- [ ] Rate limiting per request not specified

---

## L. NOTIFICATIONS

### DOCUMENT REQUIREMENT (Page 48, 53-54)

**Notification Triggers:**
- Shop approval/rejection/correction required
- Booking created/confirmed/assigned/completed
- AMC visit scheduled/completed
- Order placed/shipped/delivered
- Task assigned/updated
- Attendance events
- Payment received
- Platform announcements
- Support responses

**Notification Properties:**
- Event-driven generation
- User + Shop + Role aware
- Tenant-isolated

### TECHNICAL RECOMMENDATION
- Implement event bus for notification generation
- Create notification templates per event type
- Support multiple channels: In-app, Push, SMS (future: Email)
- Paginate notification list API

### MISSING / AMBIGUOUS INFORMATION
- [ ] Push notification provider not specified
- [ ] SMS notification content not detailed
- [ ] Notification preferences per user not detailed
- [ ] Real-time vs batched delivery not specified

---

## M. SECURITY ARCHITECTURE

### DOCUMENT REQUIREMENT (Page 10-11, 54-55)

**Authentication:**
- Mobile number + OTP for new device/login
- 4-digit PIN for subsequent logins
- Optional Biometric (Face ID/Fingerprint)
- Secure session management
- Logout invalidates session
- Support trusted device revocation

**Authorization:**
- Backend-enforced role + shop + resource validation
- UI hiding is NOT sufficient
- Staff can only access assigned tasks
- Shop data isolated by shop_id on every query
- Cross-shop access prevented at API level

**Audit:**
- Record: User, Role, Shop, Action, Timestamp, Old/New Value
- Critical actions: Shop approval, suspension, role changes, subscription changes, AI changes, payment changes, timezone changes

**Data Isolation:**
- Super Admin: Platform-wide
- Shop Owner: Own shop only
- Staff: Own shop + assigned tasks only
- Customer: Own data + connected shops only

### TECHNICAL RECOMMENDATION
- Use JWT with short expiration + refresh tokens
- Store PIN hashed (bcrypt)
- Implement rate limiting on auth endpoints
- Add IP/device fingerprinting for audit
- Use parameterized queries (prevent SQL injection)
- Implement CORS properly

### ARCHITECTURAL RISKS
- PIN-based auth is weaker than password; mitigate with OTP on new device
- Session hijacking if tokens not properly secured

### MISSING / AMBIGUOUS INFORMATION
- [ ] Token expiration times not specified
- [ ] Session timeout behavior not specified
- [ ] Device fingerprinting method not specified
- [ ] Brute force protection limits not specified

---

## N. PERFORMANCE / SCALABILITY

### DOCUMENT REQUIREMENT (Page 2-3, 59-60, 64-65)

**Target Scale:**
- 5,000+ shops
- Lakhs of customers
- Millions of orders/transactions

**Requirements:**
- Indexed database fields for high-volume searches
- Server-side pagination for large lists
- Date/period filtering (day/week/month/quarter/year)
- Avoid loading entire historical datasets
- Separate transactional data from analytics
- Connection pooling
- Caching for high-read/low-change data
- Lazy loading/code splitting in frontend
- Image optimization/thumbnails
- Asynchronous exports

### TECHNICAL RECOMMENDATION

**Database:**
- Create compound indexes: (shop_id, status), (shop_id, created_at), (customer_id, shop_id)
- Use covered indexes for common queries
- Implement cursor-based pagination for large datasets
- Use read replicas for analytics queries

**Caching:**
- Cache shop config, feature entitlements, master data
- Use Redis with TTL
- Invalidate on relevant data changes

**Frontend:**
- Lazy load role-specific modules
- Virtual scrolling for large lists
- Image lazy loading with placeholders
- Progressive image loading

**API:**
- Rate limiting per user/IP
- Request timeout handling
- Async file processing

### ARCHITECTURAL RISKS
- MongoDB aggregation performance at scale
- Analytics queries impacting operational performance
- Cache invalidation complexity in multi-tenant system

---

## O. MOBILE PERFORMANCE / UI

### DOCUMENT REQUIREMENT (Page 5, 58, 64-65)

**Principles:**
- Mobile-first design
- Simple interface
- Progressive disclosure
- Minimal clicks
- Information minimization (show only what's needed for next action)
- Responsive on mobile
- Loading states, empty states, error states
- All Back buttons work correctly
- All Refresh actions work correctly

**Role-Specific Focus:**
- Customer: "What do I need to do?"
- Staff: "What do I need to do today?"
- Shop Owner: "Which customer/task needs attention?"
- Super Admin: "Which shop/platform area needs attention?"

**Code Splitting:**
- Customer, Staff, Shop Owner, Super Admin should not load together
- User loads only their role's modules

### TECHNICAL RECOMMENDATION
- Use React.lazy() for role-based code splitting
- Implement skeleton loading states
- Use optimistic UI updates where appropriate
- Minimize bundle size per role
- Test on 3G network conditions

### MISSING / AMBIGUOUS INFORMATION
- [ ] Offline support not mentioned
- [ ] PWA requirements not specified
- [ ] Minimum supported devices/browsers not specified

---

## P. FUTURE EXTENSION POINTS

### DOCUMENT REQUIREMENT (Page 46-49, 65)

**Explicitly Future/V2+:**
- Before/After Service Photos (registered but disabled)
- GPS attendance validation
- Facebook social link
- Automated subscription billing
- Advanced analytics
- Staff salary/incentive calculation

**Architecture Must Support:**
- New features added to Feature Registry without core changes
- New payment providers without architecture change
- New AI features without architecture change
- New modules without restructuring existing data
- GPS events can attach to Staff/Task without redesign

### TECHNICAL RECOMMENDATION
- Implement Feature Registry from day one
- Use feature flags for progressive rollout
- Design GPS-ready attendance model now
- Create service interfaces for swappable providers

---

## Q. CONTRADICTIONS / CONFLICTS IDENTIFIED

### CRITICAL

| Issue | Page Reference | Resolution Needed |
|-------|---------------|-------------------|
| **PostgreSQL vs MongoDB** | Page 61: "Prefer PostgreSQL" | Current app uses MongoDB. User must decide: migrate or document technical reason for MongoDB |

### MINOR

| Issue | Page Reference | Note |
|-------|---------------|------|
| Page count mismatch | User said 70 pages, PDF has 66 | Using actual PDF content |
| Order status flow | Page 6: "Use the simple order flow" | Not explicitly detailed; needs clarification |

---

## R. MISSING / AMBIGUOUS REQUIREMENTS

### CRITICAL (Blocks Implementation)

1. **Database choice:** PostgreSQL preference stated but current app uses MongoDB
2. **Order status flow:** Not explicitly detailed
3. **Delivery workflow:** How orders get delivered, who marks delivered
4. **Address management:** Structure of customer addresses, delivery addresses
5. **SMS/OTP provider:** Not specified
6. **Push notification provider:** Not specified
7. **File storage provider:** Not specified

### IMPORTANT (Needs Clarification)

8. **Staff multi-shop:** Can one staff belong to multiple shops?
9. **Email notifications:** Not mentioned; is email required?
10. **Token expiration:** JWT/session timeout values
11. **Rate limiting thresholds:** Specific limits per endpoint
12. **Reminder timing:** How far before booking/AMC visit to send reminders
13. **Retry policy:** Max attempts and backoff for failed jobs
14. **AI context:** Per-conversation memory handling

### NICE TO HAVE (Can Use Defaults)

15. **Analytics aggregation schedule:** Daily/weekly granularity
16. **Image sizes:** Thumbnail and full-size dimensions
17. **Search algorithm:** Full-text vs partial match

---

## S. ARCHITECTURAL RISKS

### HIGH RISK

| Risk | Impact | Mitigation |
|------|--------|------------|
| **MongoDB vs PostgreSQL mismatch** | Architecture deviation from spec | Get user approval for MongoDB or plan migration |
| **Multi-tenant data leakage** | Security breach | Mandatory shop_id filter on every query |
| **Payment double-charge** | Financial loss, trust | Idempotency keys, webhook verification |
| **Inventory overselling** | Customer dissatisfaction | Atomic stock operations with transactions |
| **Slot double-booking** | Service disruption | Atomic slot reservation |

### MEDIUM RISK

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Analytics query performance** | Slow dashboards | Separate analytics DB/cache, pre-aggregation |
| **AI provider failure** | Feature unavailable | Graceful degradation, error messages |
| **Background job failures** | Missed reminders/checkouts | Retry queue, monitoring, alerts |
| **Cache invalidation bugs** | Stale data displayed | Conservative TTLs, explicit invalidation |

### LOW RISK

| Risk | Impact | Mitigation |
|------|--------|------------|
| **PIN brute force** | Account compromise | Rate limiting, OTP on suspicious activity |
| **Large file uploads** | Timeout/failure | Chunked uploads, progress tracking |

---

## T. IMPLEMENTATION SEQUENCE

### DOCUMENT REQUIREMENT (Page 58-59)

Priority order:
1. Correct architecture
2. Working functionality
3. Simple user experience
4. Performance
5. Future scalability

### RECOMMENDED IMPLEMENTATION PHASES

#### Phase 0: Architecture Decision (CURRENT)
- [ ] **USER DECISION REQUIRED:** PostgreSQL vs MongoDB
- [ ] Confirm order status flow
- [ ] Confirm delivery workflow
- [ ] Confirm integration providers (SMS, Push, Storage)

#### Phase 1: Core Foundation
- [ ] Database schema with all entities (with chosen DB)
- [ ] Authentication (OTP, PIN, Sessions)
- [ ] User/Role/Shop relationships
- [ ] Shop isolation middleware
- [ ] Audit logging foundation

#### Phase 2: Customer Module
- [ ] Tank management (CRUD, notes)
- [ ] Product catalog (categories, search, stock)
- [ ] Booking system (services, slots, tank selection)
- [ ] Order system (cart, checkout, payment integration)
- [ ] AMC subscription and visits
- [ ] Product requests
- [ ] Profile (addresses, connected shops)

#### Phase 3: Staff Module
- [ ] Attendance (check-in/out, auto-checkout job)
- [ ] Task management (assigned tasks, status updates)
- [ ] Task history and accountability
- [ ] Minimal UI (information minimization)

#### Phase 4: Shop Owner Module
- [ ] Dashboard with period filters
- [ ] Customer workspace (tank view, notes)
- [ ] Product/Service/AMC management
- [ ] Staff management and attendance review
- [ ] Business operations (slots, blocked dates, reschedule rules)
- [ ] Payment configuration (Razorpay connection)
- [ ] Task assignment and monitoring
- [ ] Gallery management

#### Phase 5: Super Admin Module
- [ ] Shop request approval workflow
- [ ] User/Role management
- [ ] Feature Registry and Plans
- [ ] Shop entitlements and overrides
- [ ] AI management (global/shop controls, usage)
- [ ] Platform analytics
- [ ] Global masters
- [ ] Audit and security dashboard

#### Phase 6: Integrations & Polish
- [ ] Razorpay full integration with webhooks
- [ ] AI integration with usage tracking
- [ ] Notification system (in-app, push)
- [ ] Background jobs (reminders, auto-checkout, analytics)
- [ ] File upload/storage optimization
- [ ] Caching layer
- [ ] Performance optimization

#### Phase 7: Testing & Hardening
- [ ] Role isolation testing
- [ ] Multi-shop/multi-role testing
- [ ] Payment flow testing
- [ ] Concurrency testing (inventory, slots)
- [ ] Performance testing (pagination, search)
- [ ] Security audit

---

## SPECIFIC EVALUATION AREAS

### 1. PostgreSQL vs MongoDB

**DOCUMENT REQUIREMENT:** 
> "Prefer PostgreSQL for the primary transactional database unless a documented technical reason requires another database." (Page 61)

**CURRENT STATE:** Application uses MongoDB via Motor (async driver)

**TECHNICAL ANALYSIS:**

| Aspect | PostgreSQL | MongoDB |
|--------|-----------|---------|
| **Transactions** | Full ACID, multi-table | Limited (single document, or multi-doc since 4.0) |
| **Relationships** | Native foreign keys, joins | Application-level, $lookup |
| **Schema** | Strict, migrations | Flexible, schema-less |
| **Concurrency** | MVCC, row-level locking | Document-level locking |
| **Aggregations** | SQL, window functions | Aggregation pipeline |
| **Scalability** | Vertical + read replicas | Horizontal sharding |

**RECOMMENDATION:**

Given the document's explicit PostgreSQL preference and requirements for:
- Complex relational data (User→Role→Shop→Transactions)
- Transactional integrity (payments, inventory, bookings)
- Audit trails with proper relational references
- Scale to millions of records with complex queries

**Options:**
1. **Migrate to PostgreSQL:** Better long-term fit, but requires significant rewrite
2. **Stay with MongoDB with documentation:** Document technical reasons (existing codebase, Motor async benefits, MongoDB transactions for critical ops)

**USER DECISION REQUIRED**

---

### 2. Database Structure and Relationships

**DOCUMENT REQUIREMENT:** 
- Multi-tenant with shop_id isolation
- One User → Multiple Roles → Multiple Shops
- Tank-centric transactions
- Historical data preservation
- No duplicate data across modules

**TECHNICAL RECOMMENDATION:**

See Section C for complete entity list. Key patterns:

```python
# Shop isolation middleware
async def get_current_shop_context(
    user: User = Depends(get_current_user),
    shop_id: str = Header(..., alias="X-Shop-ID")
):
    # Verify user has role in this shop
    role = await db.roles.find_one({
        "user_id": user.id,
        "shop_id": shop_id,
        "active": True
    })
    if not role:
        raise HTTPException(403, "No access to this shop")
    return ShopContext(shop_id=shop_id, role=role.role_type)

# Every shop-scoped query
async def get_products(shop_ctx: ShopContext = Depends(get_current_shop_context)):
    return await db.products.find({"shop_id": shop_ctx.shop_id}).to_list(100)
```

---

### 3. Multi-Shop / Multi-Role Architecture

**DOCUMENT REQUIREMENT:** 
> "Never assume one User = one Shop = one Role. The architecture must support multiple shops and multiple roles per user without creating duplicate user accounts." (Page 7)

**TECHNICAL RECOMMENDATION:**

```
users collection/table:
  - id
  - mobile
  - pin_hash
  - name
  - created_at

roles collection/table:
  - id
  - user_id (FK to users)
  - shop_id (FK to shops)
  - role_type (customer/staff/shop_owner)
  - active
  - created_at

user_sessions collection/table:
  - id
  - user_id
  - active_shop_id (current context)
  - active_role_type
  - device_fingerprint
  - expires_at
```

**Implementation:**
- Login returns user with list of roles
- Frontend stores active shop/role in context
- Every API call includes shop_id header
- Backend validates user has role for that shop

---

### 4. Scalability for 5,000+ Shops

**DOCUMENT REQUIREMENT:** 
> "System should be designed for 5,000+ shops, lakhs of customers and millions of transactions/orders." (Page 3)

**TECHNICAL RECOMMENDATION:**

**Indexes (MongoDB):**
```javascript
// High-priority compound indexes
db.bookings.createIndex({ shop_id: 1, status: 1, created_at: -1 })
db.orders.createIndex({ shop_id: 1, status: 1, created_at: -1 })
db.tasks.createIndex({ shop_id: 1, assigned_staff: 1, status: 1 })
db.attendance.createIndex({ shop_id: 1, staff_id: 1, date: 1 })
db.products.createIndex({ shop_id: 1, category_id: 1, active: 1 })
db.feature_usage.createIndex({ shop_id: 1, feature_id: 1, period: 1 })
```

**Pagination:**
```python
# Cursor-based pagination for large datasets
async def list_orders(
    shop_id: str,
    cursor: Optional[str] = None,
    limit: int = 20
):
    query = {"shop_id": shop_id}
    if cursor:
        query["_id"] = {"$lt": ObjectId(cursor)}
    
    orders = await db.orders.find(query).sort("_id", -1).limit(limit + 1).to_list(limit + 1)
    
    has_more = len(orders) > limit
    if has_more:
        orders = orders[:-1]
    
    return {
        "items": orders,
        "next_cursor": str(orders[-1]["_id"]) if has_more else None
    }
```

**Caching:**
```python
# Cache shop config (changes rarely)
@cached(ttl=300, key="shop_config:{shop_id}")
async def get_shop_config(shop_id: str):
    return await db.shop_config.find_one({"shop_id": shop_id})
```

---

### 5. API / Backend Architecture

**DOCUMENT REQUIREMENT:** 
> "Use a modular backend with clear separation between: Authentication, Users/Roles, Shops, Customers, Tanks, Products, Orders, Bookings, AMC, Tasks, Staff/Attendance, Payments, Notifications, AI, Subscriptions/Entitlements, Administration" (Page 61-62)

**TECHNICAL RECOMMENDATION:**

```
/app/backend/
├── server.py              # FastAPI app, middleware, startup
├── database.py            # MongoDB/PostgreSQL connection
├── dependencies.py        # Auth, shop context, rate limiting
├── routers/
│   ├── auth_router.py
│   ├── users_router.py
│   ├── shops_router.py
│   ├── tanks_router.py
│   ├── products_router.py
│   ├── services_router.py
│   ├── bookings_router.py
│   ├── amc_router.py
│   ├── orders_router.py
│   ├── tasks_router.py
│   ├── attendance_router.py
│   ├── payments_router.py
│   ├── notifications_router.py
│   ├── ai_router.py
│   ├── subscriptions_router.py
│   ├── analytics_router.py
│   └── admin_router.py
├── models/
│   ├── user.py
│   ├── shop.py
│   ├── tank.py
│   ├── product.py
│   ├── booking.py
│   ├── order.py
│   ├── task.py
│   ├── attendance.py
│   └── ...
├── services/
│   ├── auth_service.py
│   ├── booking_service.py
│   ├── inventory_service.py
│   ├── payment_service.py
│   ├── notification_service.py
│   ├── ai_service.py
│   └── ...
├── jobs/
│   ├── auto_checkout.py
│   ├── reminders.py
│   ├── analytics_aggregation.py
│   └── ...
└── utils/
    ├── timezone.py
    ├── pagination.py
    ├── audit.py
    └── ...
```

---

### 6. Authentication and Authorization

**DOCUMENT REQUIREMENT:** 
- OTP verification for new device/login
- 4-digit PIN for subsequent logins
- Optional biometric
- Server controls session, timestamps
- Role + Shop access validated server-side
- Backend authorization on every request

**TECHNICAL RECOMMENDATION:**

```python
# Auth flow
1. POST /api/auth/send-otp (mobile)
2. POST /api/auth/verify-otp (mobile, otp) → temp_token
3. POST /api/auth/create-pin (temp_token, pin) → access_token, refresh_token
4. POST /api/auth/login (mobile, pin) → access_token, refresh_token
5. POST /api/auth/refresh (refresh_token) → new_access_token

# Middleware
async def get_current_user(token: str = Depends(oauth2_scheme)):
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
    if not user:
        raise HTTPException(401, "User not found")
    return user

async def require_role(allowed_roles: List[str]):
    async def checker(
        user: User = Depends(get_current_user),
        shop_ctx: ShopContext = Depends(get_current_shop_context)
    ):
        if shop_ctx.role_type not in allowed_roles:
            raise HTTPException(403, "Insufficient permissions")
        return user
    return checker
```

---

### 7. Subscription / Feature Entitlement Architecture

**DOCUMENT REQUIREMENT:** 
> "Do not hard-code subscription or feature availability into the Customer, Staff or Shop Owner modules. The application should always check: User → Shop → Subscription → Feature Entitlement → Usage Limit → Access" (Page 57)

**TECHNICAL RECOMMENDATION:**

```python
# Feature check dependency
async def check_feature(
    feature_id: str,
    shop_ctx: ShopContext = Depends(get_current_shop_context)
):
    # 1. Check global feature status
    feature = await db.features.find_one({"_id": feature_id, "active": True})
    if not feature:
        raise HTTPException(403, "Feature not available")
    
    # 2. Check shop subscription
    subscription = await db.shop_subscriptions.find_one({
        "shop_id": shop_ctx.shop_id,
        "status": "active"
    })
    if not subscription:
        raise HTTPException(403, "No active subscription")
    
    # 3. Check plan includes feature
    plan_feature = await db.plan_features.find_one({
        "plan_id": subscription["plan_id"],
        "feature_id": feature_id
    })
    
    # 4. Check override
    override = await db.shop_feature_overrides.find_one({
        "shop_id": shop_ctx.shop_id,
        "feature_id": feature_id
    })
    
    limit = override["limit_value"] if override else plan_feature["limit_value"]
    
    # 5. Check usage
    period = get_current_period(feature["limit_type"])
    usage = await db.feature_usage.find_one({
        "shop_id": shop_ctx.shop_id,
        "feature_id": feature_id,
        "period": period
    })
    
    if usage and usage["count"] >= limit and limit != -1:  # -1 = unlimited
        raise HTTPException(403, "Feature usage limit reached")
    
    return FeatureContext(feature_id=feature_id, remaining=limit - (usage["count"] if usage else 0))

# Usage in AI endpoint
@router.post("/ai/ask")
async def ask_ai(
    question: str,
    feature_ctx: FeatureContext = Depends(lambda: check_feature("ai_text"))
):
    # ... AI logic
    # Increment usage atomically
    await db.feature_usage.update_one(
        {"shop_id": shop_ctx.shop_id, "feature_id": "ai_text", "period": period},
        {"$inc": {"count": 1}},
        upsert=True
    )
```

---

### 8. AI Architecture and Usage Limits

**DOCUMENT REQUIREMENT:**
- Super Admin controls global on/off
- Per-shop enablement
- Per-feature limits (text, photo)
- Atomic usage counting

**TECHNICAL RECOMMENDATION:**

```python
# AI service with abstraction
class AIService:
    def __init__(self, provider: AIProvider):
        self.provider = provider
    
    async def ask_text(self, shop_id: str, question: str) -> str:
        # Check availability (global + shop)
        if not await self.is_available(shop_id, "ai_text"):
            raise AINotAvailableError("AI Text not available for this shop")
        
        # Check and increment usage atomically
        if not await self.check_and_increment_usage(shop_id, "ai_text"):
            raise AILimitReachedError("AI Text limit reached")
        
        try:
            return await self.provider.complete(question)
        except Exception as e:
            # Rollback usage on failure?
            await self.decrement_usage(shop_id, "ai_text")
            raise
```

---

### 9. Payment / Razorpay Architecture

**DOCUMENT REQUIREMENT:**
- Each shop has its own Razorpay account
- Server-side webhook verification
- Never trust client-side payment response
- Immutable payment history

**TECHNICAL RECOMMENDATION:**

```python
# Payment service
class PaymentService:
    async def create_order(self, shop_id: str, amount: int, order_id: str):
        # Get shop's Razorpay account
        razorpay_account = await db.razorpay_accounts.find_one({
            "shop_id": shop_id,
            "activation_status": "active"
        })
        if not razorpay_account:
            raise PaymentNotConfiguredError()
        
        # Create Razorpay order
        rz_order = razorpay.Order.create({
            "amount": amount * 100,  # paise
            "currency": "INR",
            "receipt": order_id
        }, account_id=razorpay_account["account_id"])
        
        # Store payment record
        await db.payments.insert_one({
            "shop_id": shop_id,
            "order_id": order_id,
            "razorpay_order_id": rz_order["id"],
            "amount": amount,
            "status": "created",
            "created_at": datetime.utcnow()
        })
        
        return rz_order

@router.post("/payments/webhook")
async def razorpay_webhook(request: Request):
    payload = await request.body()
    signature = request.headers.get("X-Razorpay-Signature")
    
    # Verify signature
    if not razorpay.Utility.verify_webhook_signature(payload, signature, WEBHOOK_SECRET):
        raise HTTPException(400, "Invalid signature")
    
    event = json.loads(payload)
    
    if event["event"] == "payment.captured":
        payment_id = event["payload"]["payment"]["entity"]["id"]
        order_id = event["payload"]["payment"]["entity"]["order_id"]
        
        # Update payment status
        await db.payments.update_one(
            {"razorpay_order_id": order_id},
            {
                "$set": {
                    "razorpay_payment_id": payment_id,
                    "status": "captured",
                    "verified_at": datetime.utcnow()
                }
            }
        )
        
        # Update order status
        await db.orders.update_one(
            {"_id": ObjectId(order_id)},
            {"$set": {"payment_status": "paid"}}
        )
```

---

### 10. Notifications

**DOCUMENT REQUIREMENT:**
- Event-driven generation
- User + Shop + Role aware
- Platform-level templates managed by Super Admin

**TECHNICAL RECOMMENDATION:**

```python
# Event-based notification system
class NotificationService:
    async def emit(self, event_type: str, shop_id: str, data: dict):
        # Get template
        template = NOTIFICATION_TEMPLATES.get(event_type)
        if not template:
            return
        
        # Determine recipients based on event type
        recipients = await self.get_recipients(event_type, shop_id, data)
        
        for recipient in recipients:
            notification = {
                "user_id": recipient["user_id"],
                "shop_id": shop_id,
                "type": event_type,
                "title": template["title"].format(**data),
                "body": template["body"].format(**data),
                "read": False,
                "created_at": datetime.utcnow()
            }
            await db.notifications.insert_one(notification)
            
            # Push notification (async)
            asyncio.create_task(self.send_push(recipient["user_id"], notification))

# Usage
await notification_service.emit(
    "booking_confirmed",
    shop_id,
    {"customer_name": "John", "service_name": "Tank Cleaning", "date": "Dec 15"}
)
```

---

### 11. Timezone / Attendance

**DOCUMENT REQUIREMENT:**
- One Shop = One Fixed Timezone (Super Admin sets)
- Store UTC, display in shop timezone
- Server time is source of truth
- Auto check-out at 11:59 PM shop local time

**TECHNICAL RECOMMENDATION:**

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

class TimezoneService:
    async def get_shop_timezone(self, shop_id: str) -> ZoneInfo:
        shop = await db.shops.find_one({"_id": ObjectId(shop_id)})
        return ZoneInfo(shop["timezone"])  # e.g., "Asia/Kolkata"
    
    def to_shop_local(self, utc_time: datetime, shop_tz: ZoneInfo) -> datetime:
        return utc_time.replace(tzinfo=timezone.utc).astimezone(shop_tz)
    
    def get_shop_local_date(self, shop_tz: ZoneInfo) -> date:
        return datetime.now(shop_tz).date()

# Attendance with timezone
async def check_in(staff_id: str, shop_id: str):
    shop_tz = await timezone_service.get_shop_timezone(shop_id)
    now_utc = datetime.now(timezone.utc)
    shop_local_date = timezone_service.get_shop_local_date(shop_tz)
    
    # Find or create today's attendance record
    attendance = await db.attendance.find_one({
        "staff_id": staff_id,
        "shop_id": shop_id,
        "date": shop_local_date.isoformat()
    })
    
    if attendance and attendance.get("first_check_in"):
        # Already checked in today
        raise HTTPException(400, "Already checked in")
    
    await db.attendance.update_one(
        {
            "staff_id": staff_id,
            "shop_id": shop_id,
            "date": shop_local_date.isoformat()
        },
        {
            "$set": {"first_check_in": now_utc},
            "$setOnInsert": {"created_at": now_utc}
        },
        upsert=True
    )

# Auto check-out background job (runs every minute)
async def auto_checkout_job():
    now_utc = datetime.now(timezone.utc)
    
    # Find all shops where it's approaching midnight
    shops = await db.shops.find({"active": True}).to_list(None)
    
    for shop in shops:
        shop_tz = ZoneInfo(shop["timezone"])
        shop_local = now_utc.astimezone(shop_tz)
        
        if shop_local.hour == 23 and shop_local.minute == 59:
            # Auto check-out all staff still checked in
            await db.attendance.update_many(
                {
                    "shop_id": str(shop["_id"]),
                    "date": shop_local.date().isoformat(),
                    "first_check_in": {"$exists": True},
                    "last_check_out": {"$exists": False}
                },
                {
                    "$set": {
                        "last_check_out": now_utc,
                        "auto_checkout": True
                    }
                }
            )
```

---

### 12. Inventory / Order Concurrency

**DOCUMENT REQUIREMENT:**
> "When multiple customers attempt to purchase the same limited-stock product simultaneously, the backend must prevent overselling and race conditions. Stock validation and stock deduction must happen server-side as one safe transaction/atomic operation." (Page 64)

**TECHNICAL RECOMMENDATION:**

```python
# MongoDB atomic inventory operation
async def reserve_stock(shop_id: str, product_id: str, quantity: int) -> bool:
    result = await db.products.update_one(
        {
            "_id": ObjectId(product_id),
            "shop_id": shop_id,
            "stock": {"$gte": quantity}  # Only if enough stock
        },
        {
            "$inc": {"stock": -quantity}
        }
    )
    return result.modified_count > 0

# Order creation with atomic stock reservation
async def create_order(shop_id: str, customer_id: str, items: List[dict]):
    # Start transaction (MongoDB 4.0+)
    async with await db.client.start_session() as session:
        async with session.start_transaction():
            order_items = []
            total = 0
            
            for item in items:
                # Atomic stock deduction
                result = await db.products.update_one(
                    {
                        "_id": ObjectId(item["product_id"]),
                        "shop_id": shop_id,
                        "stock": {"$gte": item["quantity"]}
                    },
                    {"$inc": {"stock": -item["quantity"]}},
                    session=session
                )
                
                if result.modified_count == 0:
                    # Rollback transaction
                    raise HTTPException(400, f"Insufficient stock for product {item['product_id']}")
                
                # Get product details for snapshot
                product = await db.products.find_one(
                    {"_id": ObjectId(item["product_id"])},
                    session=session
                )
                
                order_items.append({
                    "product_id": item["product_id"],
                    "quantity": item["quantity"],
                    "price_at_purchase": product["price"],
                    "product_name_snapshot": product["name"]
                })
                total += product["price"] * item["quantity"]
            
            # Create order
            order = {
                "shop_id": shop_id,
                "customer_id": customer_id,
                "items": order_items,
                "total": total,
                "status": "pending",
                "payment_status": "unpaid",
                "created_at": datetime.utcnow()
            }
            result = await db.orders.insert_one(order, session=session)
            
            return str(result.inserted_id)
```

---

### 13. Booking / Slot Concurrency

**DOCUMENT REQUIREMENT:**
> "All critical database operations must use appropriate database transactions/atomic operations and concurrency controls to prevent duplicate records, double booking, overselling and race conditions." (Page 3-4)

**TECHNICAL RECOMMENDATION:**

```python
# Atomic slot booking
async def book_slot(
    shop_id: str,
    customer_id: str,
    tank_id: str,
    service_id: str,
    date: date,
    slot_id: str
):
    async with await db.client.start_session() as session:
        async with session.start_transaction():
            # Check slot availability atomically
            existing = await db.bookings.find_one(
                {
                    "shop_id": shop_id,
                    "date": date.isoformat(),
                    "slot_id": slot_id,
                    "status": {"$nin": ["cancelled"]}
                },
                session=session
            )
            
            if existing:
                raise HTTPException(400, "Slot already booked")
            
            # Create booking
            booking = {
                "shop_id": shop_id,
                "customer_id": customer_id,
                "tank_id": tank_id,
                "service_id": service_id,
                "date": date.isoformat(),
                "slot_id": slot_id,
                "status": "requested",
                "created_at": datetime.utcnow()
            }
            
            result = await db.bookings.insert_one(booking, session=session)
            
            return str(result.inserted_id)
```

---

### 14. Caching

**DOCUMENT REQUIREMENT:**
> "Use a suitable caching layer for high-read/low-change data and frequently accessed dashboard/analytics information where required. Cache must never become the source of truth; the database remains authoritative." (Page 65)

**TECHNICAL RECOMMENDATION:**

```python
import aioredis
from functools import wraps

redis = aioredis.from_url("redis://localhost")

def cached(ttl: int, key_template: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Build cache key
            cache_key = key_template.format(**kwargs)
            
            # Try cache first
            cached_value = await redis.get(cache_key)
            if cached_value:
                return json.loads(cached_value)
            
            # Fetch from DB
            result = await func(*args, **kwargs)
            
            # Cache result
            await redis.setex(cache_key, ttl, json.dumps(result, default=str))
            
            return result
        return wrapper
    return decorator

# Invalidation on update
async def invalidate_shop_cache(shop_id: str):
    keys = await redis.keys(f"shop:{shop_id}:*")
    if keys:
        await redis.delete(*keys)

# Usage
@cached(ttl=300, key_template="shop:{shop_id}:config")
async def get_shop_config(shop_id: str):
    return await db.shop_config.find_one({"shop_id": shop_id})

@cached(ttl=60, key_template="shop:{shop_id}:features")
async def get_shop_features(shop_id: str):
    # ... feature check logic
```

---

### 15. Background Jobs

**DOCUMENT REQUIREMENT:**
- Auto check-out at 11:59 PM
- Booking/AMC reminders
- Analytics aggregation
- Failed job tracking

**TECHNICAL RECOMMENDATION:**

```python
# Using APScheduler or Celery
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = AsyncIOScheduler()

# Auto check-out: every minute to catch all timezones
@scheduler.scheduled_job(CronTrigger(minute="*"))
async def auto_checkout_job():
    # See implementation above
    pass

# Booking reminders: every 15 minutes
@scheduler.scheduled_job(CronTrigger(minute="*/15"))
async def booking_reminder_job():
    now_utc = datetime.now(timezone.utc)
    
    # Find bookings in next 24 hours that haven't been reminded
    bookings = await db.bookings.find({
        "status": "confirmed",
        "reminded": {"$ne": True},
        "scheduled_datetime": {
            "$gte": now_utc,
            "$lte": now_utc + timedelta(hours=24)
        }
    }).to_list(100)
    
    for booking in bookings:
        await notification_service.emit(
            "booking_reminder",
            booking["shop_id"],
            {"booking_id": str(booking["_id"]), ...}
        )
        await db.bookings.update_one(
            {"_id": booking["_id"]},
            {"$set": {"reminded": True}}
        )

# Daily analytics aggregation: 2 AM UTC
@scheduler.scheduled_job(CronTrigger(hour=2))
async def daily_analytics_job():
    yesterday = (datetime.utcnow() - timedelta(days=1)).date()
    
    # Aggregate per shop
    shops = await db.shops.find({"active": True}).to_list(None)
    
    for shop in shops:
        shop_id = str(shop["_id"])
        
        stats = {
            "shop_id": shop_id,
            "date": yesterday.isoformat(),
            "orders_count": await db.orders.count_documents({
                "shop_id": shop_id,
                "created_at": {"$gte": datetime.combine(yesterday, time.min)}
            }),
            # ... more aggregations
        }
        
        await db.daily_stats.update_one(
            {"shop_id": shop_id, "date": yesterday.isoformat()},
            {"$set": stats},
            upsert=True
        )
```

---

### 16. File / Image Storage

**DOCUMENT REQUIREMENT:**
> "File/image storage should use proper object/file storage rather than database blobs." (Page 3)
> "Gallery images should be optimized/compressed and loaded efficiently." (Page 3)
> "File/image storage must use portable object-storage architecture rather than storing important files only inside the application server." (Page 63)

**TECHNICAL RECOMMENDATION:**

```python
# S3-compatible storage abstraction
import boto3
from PIL import Image
import io

class StorageService:
    def __init__(self):
        self.s3 = boto3.client(
            's3',
            endpoint_url=os.getenv("S3_ENDPOINT"),  # For MinIO/local
            aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
            aws_secret_access_key=os.getenv("S3_SECRET_KEY")
        )
        self.bucket = os.getenv("S3_BUCKET")
    
    async def upload_image(
        self,
        file: UploadFile,
        folder: str,
        shop_id: str,
        optimize: bool = True
    ) -> dict:
        # Read file
        content = await file.read()
        
        # Optimize image
        if optimize:
            img = Image.open(io.BytesIO(content))
            
            # Create thumbnail
            thumb = img.copy()
            thumb.thumbnail((200, 200))
            thumb_buffer = io.BytesIO()
            thumb.save(thumb_buffer, format="WEBP", quality=80)
            thumb_content = thumb_buffer.getvalue()
            
            # Optimize original
            optimized = io.BytesIO()
            img.save(optimized, format="WEBP", quality=85)
            content = optimized.getvalue()
        
        # Generate unique key
        key = f"{shop_id}/{folder}/{uuid4()}.webp"
        thumb_key = f"{shop_id}/{folder}/thumbs/{uuid4()}.webp"
        
        # Upload
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=content)
        if optimize:
            self.s3.put_object(Bucket=self.bucket, Key=thumb_key, Body=thumb_content)
        
        return {
            "url": f"{os.getenv('CDN_URL')}/{key}",
            "thumbnail_url": f"{os.getenv('CDN_URL')}/{thumb_key}" if optimize else None
        }
```

---

### 17. Backup / Recovery

**DOCUMENT REQUIREMENT:**
> "Implement automatic database backups and define a recovery strategy. Backups must be protected from accidental deletion and periodically verified for recoverability." (Page 65)

**TECHNICAL RECOMMENDATION:**

```bash
# MongoDB backup script (cron job)
#!/bin/bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/mongodb"
MONGO_URI="mongodb://localhost:27017"
DB_NAME="aquaworld"

# Create backup
mongodump --uri="$MONGO_URI" --db="$DB_NAME" --out="$BACKUP_DIR/$TIMESTAMP"

# Compress
tar -czvf "$BACKUP_DIR/$TIMESTAMP.tar.gz" "$BACKUP_DIR/$TIMESTAMP"
rm -rf "$BACKUP_DIR/$TIMESTAMP"

# Upload to S3 (off-site backup)
aws s3 cp "$BACKUP_DIR/$TIMESTAMP.tar.gz" "s3://aquaworld-backups/mongodb/"

# Retain only last 30 days locally
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +30 -delete

# Log
echo "Backup completed: $TIMESTAMP" >> /var/log/backup.log
```

**PostgreSQL:**
```bash
pg_dump -Fc aquaworld > /backups/postgresql/$TIMESTAMP.dump
```

---

### 18. Security

**DOCUMENT REQUIREMENT:**
- Backend authorization on every request
- Rate limiting on sensitive APIs
- API abuse protection
- Audit logging
- No cross-shop data leakage

**TECHNICAL RECOMMENDATION:**

```python
# Rate limiting middleware
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/auth/send-otp")
@limiter.limit("5/minute")
async def send_otp(request: Request, mobile: str):
    # ...

@router.post("/auth/verify-otp")
@limiter.limit("10/minute")
async def verify_otp(request: Request, mobile: str, otp: str):
    # ...

@router.post("/ai/ask")
@limiter.limit("30/minute")
async def ask_ai(request: Request):
    # ...

# Input validation
from pydantic import BaseModel, validator

class OrderCreate(BaseModel):
    items: List[OrderItemCreate]
    
    @validator('items')
    def validate_items(cls, v):
        if not v:
            raise ValueError("Order must have at least one item")
        if len(v) > 50:
            raise ValueError("Order cannot have more than 50 items")
        return v

# SQL injection prevention (if using PostgreSQL)
# Always use parameterized queries - never string concatenation
```

---

### 19. Audit History

**DOCUMENT REQUIREMENT:**
> "Important transaction status changes must maintain an immutable event/history record. Store: Transaction/Order ID, Previous Status, New Status, Changed By, User/Role, Server Timestamp, Reason" (Page 64)

**TECHNICAL RECOMMENDATION:**

```python
# Audit service
class AuditService:
    async def log(
        self,
        user_id: str,
        role: str,
        shop_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        old_value: dict = None,
        new_value: dict = None,
        ip_address: str = None
    ):
        await db.audit_logs.insert_one({
            "user_id": user_id,
            "role": role,
            "shop_id": shop_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "old_value": old_value,
            "new_value": new_value,
            "ip_address": ip_address,
            "timestamp": datetime.utcnow()
        })

# Usage in status change
async def update_order_status(order_id: str, new_status: str, user: User, shop_ctx: ShopContext):
    order = await db.orders.find_one({"_id": ObjectId(order_id)})
    old_status = order["status"]
    
    await db.orders.update_one(
        {"_id": ObjectId(order_id)},
        {"$set": {"status": new_status, "updated_at": datetime.utcnow()}}
    )
    
    # Audit log
    await audit_service.log(
        user_id=str(user["_id"]),
        role=shop_ctx.role_type,
        shop_id=shop_ctx.shop_id,
        action="status_change",
        resource_type="order",
        resource_id=order_id,
        old_value={"status": old_status},
        new_value={"status": new_status}
    )
    
    # Transaction history
    await db.order_history.insert_one({
        "order_id": order_id,
        "status_from": old_status,
        "status_to": new_status,
        "changed_by": str(user["_id"]),
        "role": shop_ctx.role_type,
        "timestamp": datetime.utcnow()
    })
```

---

### 20. Mobile Performance / UI

**DOCUMENT REQUIREMENT:**
> "Use lazy loading/code splitting so users load only the modules required for their role and current workflow." (Page 65)

**TECHNICAL RECOMMENDATION:**

```jsx
// React lazy loading by role
const CustomerModule = React.lazy(() => import('./modules/CustomerModule'));
const StaffModule = React.lazy(() => import('./modules/StaffModule'));
const ShopOwnerModule = React.lazy(() => import('./modules/ShopOwnerModule'));
const SuperAdminModule = React.lazy(() => import('./modules/SuperAdminModule'));

function App() {
  const { user, activeRole } = useAuth();
  
  return (
    <Suspense fallback={<LoadingSpinner />}>
      {activeRole === 'customer' && <CustomerModule />}
      {activeRole === 'staff' && <StaffModule />}
      {activeRole === 'shop_owner' && <ShopOwnerModule />}
      {activeRole === 'super_admin' && <SuperAdminModule />}
    </Suspense>
  );
}

// Virtual scrolling for large lists
import { FixedSizeList } from 'react-window';

function ProductList({ products }) {
  return (
    <FixedSizeList
      height={600}
      itemCount={products.length}
      itemSize={80}
    >
      {({ index, style }) => (
        <ProductCard product={products[index]} style={style} />
      )}
    </FixedSizeList>
  );
}
```

---

### 21. Portability Outside Emergent

**DOCUMENT REQUIREMENT:**
> "The application must be developed as a portable, standards-based application and must not become technically dependent on Emergent." (Page 61)
> "The application must remain deployable independently if Emergent is no longer used." (Page 64)

**TECHNICAL RECOMMENDATION:**

1. **No Emergent-specific business logic:** All core logic in application code
2. **Standard database:** MongoDB or PostgreSQL (portable)
3. **Environment variables:** All config via `.env`, no hard-coded values
4. **Docker-ready:** Containerized deployment
5. **Documented APIs:** OpenAPI/Swagger specs
6. **Database migrations:** Alembic (PostgreSQL) or manual scripts (MongoDB)
7. **Standard file storage:** S3-compatible (works with AWS, MinIO, GCP, Azure)

```yaml
# docker-compose.yml for portable deployment
version: '3.8'
services:
  backend:
    build: ./backend
    environment:
      - MONGO_URL=${MONGO_URL}
      - DB_NAME=${DB_NAME}
      - JWT_SECRET=${JWT_SECRET}
      - RAZORPAY_KEY=${RAZORPAY_KEY}
      - S3_ENDPOINT=${S3_ENDPOINT}
    ports:
      - "8001:8001"
  
  frontend:
    build: ./frontend
    environment:
      - REACT_APP_BACKEND_URL=${BACKEND_URL}
    ports:
      - "3000:3000"
  
  mongodb:
    image: mongo:6
    volumes:
      - mongo_data:/data/db
  
  redis:
    image: redis:7
    volumes:
      - redis_data:/data

volumes:
  mongo_data:
  redis_data:
```

---

### 22. Future Feature Extensibility

**DOCUMENT REQUIREMENT:**
> "Architecture should allow new modules/features to be added without restructuring existing core data." (Page 4)
> "Do not build a new subscription architecture when adding a future feature. Add the feature to the Feature Registry and configure its entitlement." (Page 48)

**TECHNICAL RECOMMENDATION:**

**Feature Registry Pattern:**
```python
# Seed features
FEATURES = [
    {"id": "ai_text", "name": "AI Text Questions", "limit_type": "per_month", "active": True},
    {"id": "ai_photo", "name": "AI Photo Questions", "limit_type": "per_month", "active": False},
    {"id": "product_recommendation", "name": "Product Recommendation", "limit_type": "unlimited", "active": False},
    {"id": "business_analytics", "name": "Business Analytics AI", "limit_type": "per_month", "active": False},
    # Future features registered but disabled
    {"id": "before_after_photos", "name": "Before/After Service Photos", "limit_type": "unlimited", "active": False},
    {"id": "staff_gps", "name": "Staff GPS Tracking", "limit_type": "unlimited", "active": False},
]

# To enable a new feature:
# 1. Add to FEATURES array
# 2. Create PlanFeature records for applicable plans
# 3. Implement feature logic with check_feature() dependency
# NO core architecture changes needed
```

---

## SUMMARY OF USER DECISIONS REQUIRED

Before implementation can proceed, the following decisions are needed:

### CRITICAL

1. **Database Choice:**
   - [ ] Option A: Migrate to PostgreSQL (document preference)
   - [ ] Option B: Stay with MongoDB (document technical justification)

2. **Order Status Flow:**
   - Document says "Use the simple order flow" but doesn't specify
   - [ ] Recommend: Pending → Confirmed → Packed → Shipped → Delivered (+ Cancelled)

3. **Delivery Workflow:**
   - [ ] Is delivery handled by staff?
   - [ ] Is there a separate delivery status?
   - [ ] How is delivery marked complete?

### IMPORTANT

4. **Integration Providers:**
   - [ ] SMS/OTP Provider: (e.g., Twilio, MSG91)
   - [ ] Push Notification Provider: (e.g., Firebase Cloud Messaging)
   - [ ] File Storage: (e.g., AWS S3, GCP Cloud Storage, MinIO)

5. **Staff Multi-Shop:**
   - [ ] Can one staff belong to multiple shops? (Document unclear)

6. **Email Notifications:**
   - [ ] Is email notification required? (Document only mentions SMS/OTP)

---

## NEXT STEPS

Upon user architecture approval:

1. **Phase 0:** Finalize database choice, order flow, delivery workflow
2. **Phase 1:** Implement core foundation (auth, roles, shop isolation)
3. Continue with phases as outlined in Section T

**NO CODE CHANGES WILL BE MADE UNTIL USER CONFIRMS ARCHITECTURE.**
