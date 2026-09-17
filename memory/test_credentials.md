# Test / Live Credentials — Aquaworld Nature Gallery

Updated: 2026-06 (go-live reset)

## Super Admin (live owner account)
- Mobile: 9221802706
- PIN: 1234 (owner may change in-app)
- Roles: customer, shop_admin, super_admin
- Owns shop: "Aquaworld Nature Gallery" (id 6798f9f1-5e6e-45e3-865d-db6592b9e996)
- Recovery: one question (favourite colour OR mother's name) chosen by the owner — value not stored here

## Notes
- All previous demo/test users, shops, products, orders, bookings and attendance were deleted by
  `backend/scripts/golive_reset.py`. Backup dump: /app/mongodb_backup/pre_golive_202609171306
- Real users have started signing up on the live app. Do NOT create test orders/bookings in this database.
- New signups are customers; requesting "I run a shop" creates a shop request for Super Admin approval
  (/admin/shop-requests). Staff are added by the shop owner under his shop.
- Super Admin can reset any member's PIN from the Super Admin dashboard ("Reset a member's PIN").
