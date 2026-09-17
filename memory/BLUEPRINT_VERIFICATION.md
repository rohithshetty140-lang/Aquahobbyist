# Blueprint corrective pass — 2026-09-17

Governing request: "There is many issue ... service and pricing save ... Specifically check for shop and super admin. And customer and staff should be linked to this shop very properly ... mobile friendly ... test in all case with less credit ... check ... backend logic data base connection with blueprint". User approved the focused P0/P1 correction plus documented P2 gaps.

Source: uploaded **Notes 2 - shop.pdf** (1ggeh9a1). Full requirements extracted; matching duplicate-named attachment not independently interpreted. This is a functional comparison, not a claim of exhaustive security or scale certification.

## Confirmed causes and corrections (verification pending combined test)
- Pricing/dashboard: HTTP 400 without shop header, HTTP 200 with authorized shop. MongoDB ping succeeds. Owner had no stored customer-shop context; prior provider used customer shops for all roles.
- Unstable auth-header callback caused provider/dashboard repeat fetches. Memoized; role-specific owner/staff options and deliberate super-admin shop selector now gate scoped pages; customer connections remain separate.
- Settings: owner minimum-order/reschedule values were never submitted. Now saved/read through `/shop-config`. Social links now scoped, original global document preserved. Platform settings separated.
- Service form now supports category, text tank size, litre/gallon, exact decimal price, active/inactive; older size ranges still editable. Backend validates names, nonnegative prices, reversed ranges and duplicate shop keys.
- Work UI replaced: nine required columns, mobile stacked rows, manual primary assignment/reassignment, customer workspace only. Search includes shop filter (old search engine ignored it).
- Tank workspace previously called nonexistent endpoint and read `customer_note` instead of tank `notes`. Added central linked-tank access checks and correct endpoint; staff sees same tank/note fields; cannot edit.
- Staff status endpoint now enforces allowed staff transitions, mandatory not-completed reasons and concurrent update checks.
- Booking schemas previously discarded tank_id, UI never sent it, service lookup could use another shop. New booking path requires own tank, address, valid shop slot and own-shop service/extras; creates an unassigned task. Assignment/staff status synchronize linked booking status.
- MongoDB retained obsolete **global** unique date/time index, blocking same slot at two shops. Startup now keeps shop/date/time uniqueness and removes only the obsolete index, not documents.
- Super-admin previously loaded shop-only stats, hardcoded shop count, linked missing routes. Uses platform stats; registered shops page supports audited activation/suspension and timezone editing.
- Gallery uploaded into `gallery/` while reads always used `uploads/`. Reads now resolve canonical stored path, retain local legacy originals. Added size/content validation, visibility/order, soft deletion. Removed fabricated customer gallery offers.
- Removed invented 4-hour half-day threshold; attendance displays recorded presence/working/checkout instead. Existing calculation backend unchanged pending policy reconciliation.

## Point-by-point module coverage
Legend: **Corrected** = implemented in this pass, test report is final evidence. **Existing** = code present, not equivalent to complete blueprint coverage. **Gap** = not implemented/fully verified; not a working feature.

### Shop owner
| Blueprint section and subpoints | Status / evidence boundary |
|---|---|
| Dashboard: period cards (tasks,pending,completed,customers,orders,bookings,AMC,revenue), today tasks | Work table corrected. Comprehensive period dashboard/financial totals are a gap; misleading prior KPIs removed. |
| Work table: Assign,Task,Due,Customer,Tank,Service/AMC,Order,Status,Notes | Corrected. No merge/planner/recommendation UI; history retained in DB. |
| Manual one-primary assignment; reassign; staff progress and not-completed reasons | Corrected; focused cross-role regression required. |
| Workspace: customer, selected tank photo/name/size/type/livestock; read-only customer note; owner-editable shop note | Corrected. No history, analytics, timeline. |
| Services: Setup/Maintenance, name,description,tank-size text,unit,price,active; add/edit/no destructive delete | Corrected, preserves historical snapshots/ranges. |
| Extra charges: name,amount,active/inactive | Corrected save validation and UI. |
| AMC: create/edit/active,duration,frequency,visits,tank,price range | Existing customer-contract implementation; full plan catalogue/one-tank lifecycle needs a separate correction phase. |
| Products: name/photo/category/price/description,add/edit/active,stock | Existing management page; category CRUD and atomic checkout/reservation/restoration not certified. |
| Categories: add/edit/archive/enable | Gap (existing global categories are not a shop-specific master). |
| Gallery: upload/caption/delete/enable/order -> customer slide | Corrected. Older lost images cannot be recreated; check original availability separately. |
| Product requests: requested/confirmed/arrived/cancelled,photo,notes | Gap. |
| Staff: membership list/add/active/inactive; pending requests/edit | Existing foundation; legacy request approval consistency needs verification. |
| Attendance: records/events/check times/history/corrections | Existing backend + daily UI; removed unjustified half-day calculations. Full correction UI, weekly/monthly totals and productive task totals are gaps. |
| Shop info: name/logo/address/contact/GST/timings | Gap: Business Hub placeholder. |
| Working days,per-day slots,block dates | Existing controls; new booking enforces configuration. Impacted historical-booking resolution workflow remains a gap. |
| Reschedule 12/24/48; cancellation rules | Save corrected; complete timezone/window handling across AMC and cancellation policy remains a gap. |
| Payments: UPI/COD/on-off, services/AMC off, already paid, Razorpay per shop | UPI existing/scoped. Razorpay not integrated; webhook verified online payment not implemented. |
| Social WhatsApp/Instagram | Corrected shop scope; global original not copied without attribution. |
| Customer master export: name/join/orders/recent/services/AMC/billing | Gap; existing booking/order exports are not this requested export. |
| AI availability/usage/features (owner not limits) | Gap; old global AI controls do not constitute shop entitlements. |

### Customer
| Requirement | Status |
|---|---|
| Multiple shops, switch active shop, home uses selected shop | Existing connections + corrected context propagation/remounting. |
| Global tanks, photo/name,optional size/type/livestock; customer notes editable | Existing tank management; field normalization corrected for workspace. Required-photo validation/soft tank deletion remain gaps. |
| Address + exactly one owned tank before service booking | Corrected new booking path. |
| Same tank may be serviced by two shops; no permanent user/tank shop_id | Preserved. |
| Service/AMC requested→confirmed→assigned→in-progress→done + reschedule/cancel | Service task-to-booking synchronization corrected. Existing internal `completed` retained; full lifecycle/AMC mapping needs verification. |
| Products/cart/order history/requests | Existing orders/cart; product requests gap. Inventory concurrency not certified. |
| Read-only shop note visibility in customer profile | API guarded and available; customer profile presentation is a gap. |
| Auto gallery, activities,recent orders,social | Gallery/social corrected; activities/orders existing. |
| Verified online/COD payments and AI entitlement checks | External payment + entitlement gaps; not mocked as working. |

### Staff
| Requirement | Status |
|---|---|
| Home/Tasks/Profile,shop,attendance/history,help/logout | Existing UI + corrected staff context. |
| Assigned tasks only,linked tank/notes read only | Corrected resource checks and field mapping. |
| Assigned→in progress→completed/not completed with mandatory reason | Corrected server validation; cross-role tests pending. |
| Cannot manage business/pricing/notes/attendance correction | Existing central authorization plus strengthened tank access. |
| Server time,UTC,IANA day,multiple events,auto-checkout | Existing backend. PDF says first-in→last-out duration; prior phase specified sum-of-pairs. Policy conflict is **unresolved**, not silently changed. Scheduler not implemented. |
| Productivity/activity history,weekly/monthly summary | Partial/gap. |

### Super admin
| Requirement | Status |
|---|---|
| Live platform overview,total/active shops/users/orders/bookings | Corrected real endpoints/counts; period/geographic/revenue rankings and full analytics remain gaps. |
| Shops view/activate/suspend; preserve history; timezone only SA | Corrected management route, status audit and existing timezone API wired. |
| Shop requests verification documents/status review/corrections | Existing pending/approve/reject; full document review/correction workflow gap. |
| Global users/roles | Existing management. |
| Plans/feature registry/entitlements/limits/trial-expired etc | Gap. |
| Global/per-shop AI,text/photo limits,kill switch | Global legacy settings only; entitlement system gap. |
| Razorpay connection/KYC monitoring | Gap. |
| FAQs/help CRUD,global geography/units/timezone masters,notification templates | Full management gaps. |
| Platform API/payment/jobs health,failed integrations | Full monitoring UI/scheduler gaps. |
| Immutable admin audit/security/platform settings | Status updates audited; comprehensive audit coverage pending. |

### Backend/database/architecture
- MongoDB from MONGO_URL + unchanged DB_NAME is current source of truth; connection verified. PostgreSQL preference in PDF remains **explicitly paused** by prior governing instruction; no migration/restart attempted.
- Central role+shop+resource checks preserved; targeted query/tank fixes do not certify all old endpoints.
- Shop-scoped transactional IDs; global users/tanks maintained. Historical records not relabelled/deleted.
- UTC/IANA timestamps, safe document projections, task pagination and audit events supported in corrected flows.
- Object storage used for new uploads; legacy local read fallback only, no database image blobs.
- Inventory reservations/atomic multi-item ordering, payment idempotency/webhooks, global rate limiting, queued exports, caching/invalidation, background jobs, backup recovery verification, API versioning, code splitting, portable storage adapters and 5,000-shop load certification: **gaps/not certified**.
- UPI discrepancy reconciled by direct DB inspection: **3 docs = 2 shop-specific + 1 preserved global**, not three configured shops.

## Verification evidence
- Before correction: owner `/admin/services` and `/work-items` 400 without context; 200 with own-shop header.
- Mongo ping 1.0; 3 shops,38 users,2 staff memberships at inspection. No credentials reset.
- Smoke: actual service creation via UI succeeded with decimal 750.50. Desktop overflow none; mobile toast overflow detected and CSS corrected before combined tests.
- Latest combined report: pending. Do not call the entire blueprint complete.