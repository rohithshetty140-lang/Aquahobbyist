# Aquaworld Nature Gallery — Full Project Architecture

## What Is This?
A mobile-first web app for **Aquaworld Nature Gallery**, a professional aquarium service business in Hiranandani, Thane. Two roles: **Customer** and **Admin** (business owner).

---

## Tech Stack
| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Tailwind CSS + Shadcn/UI + Framer Motion |
| Backend | FastAPI (Python) — single `server.py` (2388 lines) |
| Database | MongoDB (via `motor` async driver) |
| Auth | JWT tokens (phone-based login, no password) |
| AI | OpenAI GPT-5.2 via `emergentintegrations` library |
| Real-time | WebSockets for booking updates |
| File uploads | Stored in `/app/backend/uploads/`, served via `/api/uploads/` |

---

## Auth System
- Login with **name + phone number** (no password)
- Admin is identified by phone `9221802706`
- JWT token stored in localStorage, sent as `Authorization: Bearer <token>`
- All `/admin/*` routes require admin role

---

## Database Collections (MongoDB)

| Collection | Purpose | Key Fields |
|-----------|---------|------------|
| `users` | All users | `id, name, phone, city, address_line1, address_line2, landmark, role, is_admin` |
| `bookings` | Service bookings | `id, user_id, user_phone, service_type, tank_size, date, time_slot, status, is_amc, amc_id, amc_visit_number, price_range, final_price, extra_charges` |
| `reviews` | Customer reviews | `id, user_id, booking_id, rating, feedback, status (pending/approved/rejected)` |
| `services` | Service types with pricing | `id, name, description, sizes: {small/medium/large: {min_price, max_price}}` |
| `extra_charges` | Add-on charges | `id, name, price, description` |
| `products` | Shop products | `id, name, price, description, image_url, stock, category` |
| `product_orders` | Shop orders | `id, user_id, user_phone, user_name, items[], total, status, payment_status, payment_method, delivery_address` |
| `amc_plans` | Annual Maintenance Contracts | `id, customer_id, customer_phone, plan_name, total_visits, completed_visits, service_type, tank_size, start_date, visit_interval_days, status` |
| `gallery` | Photo gallery | `id, image_url, notes, created_at` |
| `settings` | App config (single doc) | `type:"app_config", admin_phone, ai_enabled, ai_daily_limit, reschedule_restriction_hours, min_product_order_value` |
| `slot_locks` | Prevents double booking | `date, time_slot, booking_id` |
| `ai_usage` | Daily AI chat limits | `user_id, date, count` |
| `chat_history` | AI conversation logs | `user_id, session_id, messages[]` |

---

## API Endpoints (all prefixed with `/api`)

### Auth
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/login` | No | Login/register with name+phone |
| GET | `/auth/me` | User | Get current user profile |
| PUT | `/auth/address` | User | Update address |

### Bookings
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/bookings` | User | Create booking |
| POST | `/bookings/with-extras` | User | Create booking with extra charges |
| GET | `/bookings` | User | Get my bookings |
| PATCH | `/bookings/{id}/reschedule` | User | Reschedule my booking |
| PATCH | `/bookings/{id}/cancel` | User | Cancel my booking |
| GET | `/admin/bookings` | Admin | Get all bookings |
| PATCH | `/admin/bookings/{id}` | Admin | Update booking status (confirm/reschedule/cancel/complete) |
| PATCH | `/admin/bookings/{id}/final-price` | Admin | Set final price |
| GET | `/availability?date=YYYY-MM-DD` | User | Get available time slots |

### AMC (Annual Maintenance Contracts)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/admin/amc` | Admin | Create AMC plan (auto-generates visit bookings) |
| GET | `/admin/amc` | Admin | Get all AMC plans |
| PUT | `/admin/amc/{id}` | Admin | Edit plan (total/completed visits auto-adjusts bookings) |
| POST | `/admin/amc/{id}/complete-visit` | Admin | Mark next visit as completed |
| GET | `/my-amc` | User | Get my AMC plans with visits |

### Shop / Products
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/products` | No | List all products |
| GET | `/products/{id}` | No | Get product detail |
| POST | `/admin/products` | Admin | Create product |
| PUT | `/admin/products/{id}` | Admin | Update product |
| DELETE | `/admin/products/{id}` | Admin | Delete product |

### Orders
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/orders` | User | Create product order |
| GET | `/orders` | User | Get my orders |
| GET | `/admin/orders` | Admin | Get all orders |
| PATCH | `/admin/orders/{id}` | Admin | Update order status |

### Gallery
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/gallery` | No | Get all gallery photos |
| POST | `/admin/gallery` | Admin | Upload photo (multipart: file + notes) |
| PUT | `/admin/gallery/{id}` | Admin | Update photo notes |
| DELETE | `/admin/gallery/{id}` | Admin | Delete photo |

### Reviews
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/reviews/booking` | User | Submit review for a booking |
| GET | `/reviews/approved` | No | Get approved reviews |
| GET | `/reviews/mine` | User | Get my reviews |
| GET | `/admin/reviews` | Admin | Get all reviews |
| PATCH | `/admin/reviews/{id}` | Admin | Approve/reject review |

### AI Chat
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/chat` | User | Send message to AI assistant |
| GET | `/chat/usage` | User | Get daily usage count |
| GET | `/chat/history` | User | Get chat history |
| GET | `/chat/faq` | No | Get FAQ list |

### Admin Config
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/admin/config` | Admin | Get app settings |
| PUT | `/admin/config` | Admin | Update app settings |
| GET | `/admin/upi-settings` | Admin | Get UPI payment settings |
| PUT | `/admin/upi-settings` | Admin | Update UPI settings |
| GET | `/admin/stats` | Admin | Dashboard stats |
| GET | `/admin/export/bookings` | Admin | Export bookings+orders CSV |
| GET | `/admin/customer-activity` | Admin | Bookings+orders grouped by customer |
| GET/PUT | `/admin/slots` | Admin | Day-wise time slot management |
| GET/PUT | `/admin/settings/social` | Admin | Social media links |

### Services & Pricing
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/services` | No | Get all services with pricing |
| POST | `/admin/services` | Admin | Create service |
| PUT | `/admin/services/{id}` | Admin | Update service pricing |
| GET/POST/PUT/DELETE | `/admin/extra-charges` | Admin | Manage extra charges |

### Uploads
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/upload/image` | Admin | Upload image file |
| GET | `/uploads/{filename}` | No | Serve uploaded file |

### WebSocket
| Path | Description |
|------|-------------|
| `/ws/bookings` | Real-time booking update notifications |

---

## Frontend Pages

| Route | Page File | Who | Purpose |
|-------|-----------|-----|---------|
| `/login` | LoginPage.jsx | Public | Phone+name login |
| `/` | HomePage.jsx | User | Main menu: Book Service, Shop, Ask AI, Set Address, Photos |
| `/book` | BookServicePage.jsx | User | 3 tabs: Book (wizard), My Bookings, AMC Plans |
| `/shop` | ShopPage.jsx | User | Browse products, cart, checkout, toggle to "My Orders" |
| `/ask-ai` | AskAIPage.jsx | User | AI chat assistant |
| `/address` | AddressPage.jsx | User | Set service address |
| `/gallery` | GalleryPage.jsx | User | Photo gallery with lightbox |
| `/admin` | AdminDashboard.jsx | Admin | 4 tabs: Bookings, Orders, Customers (grouped), Reviews |
| `/admin/pricing` | AdminPricingPage.jsx | Admin | Service pricing + extra charges |
| `/admin/slots` | AdminSlotPage.jsx | Admin | Day-wise time slot configuration |
| `/admin/settings` | AdminSettingsPage.jsx | Admin | App config + UPI payment settings |
| `/admin/products` | AdminProductsPage.jsx | Admin | Product CRUD with image upload |
| `/admin/amc` | AdminAmcPage.jsx | Admin | Create/edit/complete AMC plans |
| `/admin/gallery` | AdminGalleryPage.jsx | Admin | Upload/edit/delete gallery photos |

---

## Key Business Flows

### 1. Booking Flow
```
Customer selects service_type → tank_size → date → time_slot → submits
→ Status: "requested" → Admin confirms/reschedules/cancels
→ Slot is locked in `slot_locks` to prevent double booking
→ After booking: prompt to "Add products for this service" → Shop
```

### 2. AMC Flow
```
Admin creates AMC with customer_phone (works even if unregistered)
→ Auto-generates N visit bookings at interval
→ When customer logs in with that phone → auto-links AMC
→ Admin can: edit total/completed counts (auto-adjusts bookings), complete visits
→ Customer sees plan in Book Service → AMC tab
```

### 3. Shop Flow
```
Customer browses products → adds to cart → checkout
→ If UPI enabled: shows QR code, customer marks "I have paid"
→ Order status: pending → confirmed → shipped → delivered
→ Admin manages orders from dashboard Orders tab
```

### 4. Combined Export
```
Admin clicks "Export All" → downloads CSV with:
Section 1: All service bookings
Section 2: All product orders
→ Grouped with customer name, phone, dates, amounts, statuses
```

---

## File Structure
```
/app/
├── backend/
│   ├── server.py          # ALL backend logic (2388 lines)
│   ├── uploads/            # Uploaded images
│   ├── requirements.txt
│   └── .env               # MONGO_URL, DB_NAME, JWT_SECRET, ADMIN_PHONE
├── frontend/
│   ├── src/
│   │   ├── App.js          # Router + ProtectedRoute
│   │   ├── App.css         # Global styles
│   │   ├── context/
│   │   │   └── AuthContext.jsx  # Auth state + JWT management
│   │   ├── components/ui/  # Shadcn UI components
│   │   └── pages/          # All page components (listed above)
│   └── .env                # REACT_APP_BACKEND_URL
└── memory/
    └── PRD.md              # Product requirements document
```

---

## Important Patterns

1. **All MongoDB queries exclude `_id`**: `{"_id": 0}` in projections
2. **UUID for all IDs**: `str(uuid.uuid4())` — never MongoDB ObjectId
3. **Auth**: `get_current_user` dependency extracts user from JWT; `get_admin_user` additionally checks `is_admin`
4. **Slot locking**: Atomic check-and-lock via `slot_locks` collection with unique index on `(date, time_slot)`
5. **WebSocket**: `ConnectionManager` broadcasts booking changes; frontend silently refreshes (no loading flicker)
6. **Image URLs**: Stored as `/api/uploads/filename.ext`, served via `FileResponse`
7. **No hardcoded values**: All config from `.env` or `settings` collection
