# Matsya change log

## 2026-09-17 — verified earlier corrections
- Role-specific authorized shop context fixed service/pricing saves, owner settings persistence, tenant-scoped social links and gallery storage path. New service pricing supports exact/range prices and validation; historical records preserved.
- Added one-tank validated bookings -> unassigned task, manual primary assignment/reassignment and shop notes access controls. Slot uniqueness is shop/date/time, not global.
- First-time name+PIN+hashed recovery answers, four-attempt lock, verified answer reset and JWT invalidation; freshwater mobile login. Existing real users must configure recovery with their own answers after valid PIN.
- Enabled shop information, customer CSV export and product category management. Prior verification: 46 distinct backend checks passed across final reruns; UI signup/logout/reset/returning login passed. See test_reports.
- Corrected mismatched preview Super Admin PIN only using user-confirmed value; no blanket resets.

## 2026-09-17 — owner link repair (verified)
- User approved ABC Test Shop 1 ownership by8369748043. CAS updated owner_id, atomic ownership history and audit eventc979fc26-045a-596c-99bf-06a00d83667b. Backup and SHA256/counts prove nine scoped collections unchanged. Ten targeted checks passed; no PIN guessed/reset for this user.
- Removed legacy association-only staff authorization; strict active membership remains required.

## 2026-09-17 — workforce (implemented, deep tests pending)
- Home-only switching and persisted roles; consent invitations and one-active-shop membership lease/index, archival/history/unfinished task return.
- Modular staff Home/progress/sliders/tasks/status correction/profile/calendar/leave and owner daily/period note/report UI.
- Smoke desktop1920x800/mobile390x844 passed. Iteration18 found legacy staff API fallback and cramped mobile old Work table; code corrected. Deep end-to-end staff tests still pending.

## 2026-09-17 — final architecture consolidation (in progress)
- User superseded prior table/workspace design: final eight columns; full related customer details; four owner tabs; More secondary Business; one Settings and payment record; persistent cart; COD and verified Razorpay.
- Razorpay test merchant explicitly approved only for ABC Test Shop 1. Secrets must not be copied into this file.