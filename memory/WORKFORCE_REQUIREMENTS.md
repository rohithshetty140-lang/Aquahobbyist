# Latest navigation / workforce scope — 2026-09-17

## User-approved rules (supersede old work-center and multi-shop staffing rules)
- Remove global top-left "Staff shop" / "Managing shop" bar and its logout. Home-only Switch Role and Switch Shop; preserve right-side role switcher.
- Login opens Home of last active role, persisted server-side. Customer, Staff, Owner; preserve Super Admin.
- Customer shop change refreshes Gallery, Activities and Orders together using authorized shop context. No new persistent selectors on subordinate pages.
- One-time name + 4-digit PIN + favourite-colour/mother-name recovery; returning mobile+PIN retained from prior tested phase.
- Worker explicitly accepts Home invitation with green Accept. **User confirmed:** only old membership is archived; shops/history never archived/deleted. Unfinished assignments return to old owner's unassigned queue.
- One active staff shop; employment Joined/Left history retained. Older completed tasks remain historically linked, not moved into the new shop.
- Staff Home: large progress ring, today's total/done, manager's daily note, green drag L→R check-in and red drag R→L check-out using existing server UTC attendance.
- Tasks: Assigned/In Progress/Completed tabs, actual tank photo, customer/address/Google Maps link, side-by-side owner/customer notes. Start Work -> Finish -> Completed or Not Completed. Reasons Not Home/Fish Sick/No Material/No Entry.
- **Latest user correction:** Change Status any time, any day, with NO 30-minute/time/date cutoff. Only the currently assigned staff user may do so. Allowed status vocabulary, reason requirements, tenant authorization, concurrency protection and audit trail remain enforced; archived resources remain protected.
- Staff Profile: active shop/logo, employer history, monthly attendance calendar with event times/daily note, Sick/Personal/Holiday leave request and owner notification.
- Owner Daily table: all active staff plus actual historical day records, In/Out/hours/progress, daily-note editor. Period table: one staff member/date range/totals/tasks/notes. Leave review with approve/decline implemented as end-to-end support for the request.
- Multiple IN/OUT session summation is preserved; no half-day/late/salary thresholds invented.

## Implementation status before focused tests
- Added auth role preference and authorized owner/staff shop preference; removed persistent bar, retained invisible API context gating.
- Added staff invitations, per-worker DB leases, partial unique active membership index, resumable acceptance metadata, archived employment records and old-task returns. No global user shop_id added.
- Added workforce report/tasks/calendar/notes/leave APIs and modular staff Home/Tasks/Profile + new owner daily/period table and invitations UI.
- Staff status endpoint now allows assigned-user correction without time/date/transition-window restrictions; validates reason and CAS version.
- Existing PIN/recovery flow retained; owner/staff real credentials unchanged in this phase.
- Smoke pending; final report is source of verification, not this implementation list.

## Important testing requirements
- Never transfer real staff A/B to other shops. Use disposable QA worker; document credentials immediately.
- Verify wrong-person acceptance, repeated acceptance, simultaneous accept, transfer unfinished tasks but preserve completed/history, past notes and attendance access isolation.
- Test partial/short drag and click do NOT call attendance; complete drags both directions do. Duplicate attendance endpoints remain rejected; server timestamps must be asserted.
- Nonempty task cards/notes and long content at exact desktop1920x800/mobile390x844; verify role/shop controls absent on Tasks/Profile/Business subpages.
- No-30-minute correction: seed an OLD completed task (not today) assigned to QA worker and reopen it; other staff and previous assignee denied.
- Persisted role: switch -> logout -> PIN login; assert target Home. Super Admin unchanged.
- Observe real database changes and notes propagation/calendar/period totals; not just static screen existence.