# IMPLEMENTATION_PLAN.md — Phased Vibe Coding Blueprint

Execute one phase at a time in Antigravity. After each phase passes its Verification Gate, commit the clean state to Git (`git add . && git commit -m "Phase X complete"`) and start a fresh agent conversation for the next phase.

---

## Phase 1: Foundation, Database Schema & Role-Based Auth
**Goal:** Scaffold the monorepo, create the MySQL schema, and implement JWT authentication with Admin and Salesperson roles.
- **Tasks:**
  1. Generate `database/schema.sql` matching Section 4 of `GEMINI.md` and apply it to local MySQL.
  2. Scaffold `backend/` with FastAPI, SQLAlchemy models, Pydantic schemas, and `.env` configuration.
  3. Implement `/api/auth/register`, `/api/auth/login` (returning JWT with `role`), and `/api/auth/me`.
  4. Scaffold `frontend/` (Next.js + TypeScript + Tailwind) with a Login page, Auth context/storage, and protected layout shells for `/admin` and `/salesperson`.
- **Verification Gate:**
  - Start FastAPI (`uvicorn app.main:app --reload`) and verify `/docs` loads cleanly.
  - Create one `ADMIN` and one `SALESPERSON` user via API, log in through the Next.js UI, and verify role-based route redirection works.

---

## Phase 2: Master Data Management (Retailers, Products, Salespersons)
**Goal:** Build CRUD APIs and UI views for core business entities.
- **Tasks:**
  1. **Backend:** Build `/api/retailers`, `/api/products`, and `/api/salespersons` routers with RBAC filters (Salespersons only fetch retailers assigned to their `user_id`).
  2. **Backend:** Add low-stock filter logic (`stock_quantity <= reorder_threshold`) on `GET /api/products`.
  3. **Frontend:** Build searchable data tables and modal forms for Retailers (showing credit limit & balance) and Products (highlighting low-stock items with visual badges).
  4. **Frontend:** Build Salesperson Activity logger (`/api/activities`) so reps can log retailer visits and outcomes.
- **Verification Gate:**
  - Log in as Admin: add 3 products (1 below reorder threshold) and 2 retailers assigned to different salespersons.
  - Log in as Salesperson: confirm only the assigned retailer is visible and credit limits cannot be edited.

---

## Phase 3: Order Processing & Credit Limit Engine
**Goal:** Build the transactional order workflow with real-time stock and credit validation.
- **Tasks:**
  1. **Backend (`services/order_service.py`):** Implement `POST /api/orders`:
     - Validate requested item quantities against `products.stock_quantity`.
     - Check `(retailer.current_balance + order.total_amount) <= retailer.credit_limit`. Reject with HTTP 400 if exceeded.
     - On order confirmation (`CONFIRMED`), deduct `stock_quantity` and increment `retailer.current_balance` atomically.
  2. **Backend:** Implement `PATCH /api/orders/{id}/status` for status transitions (`PENDING -> CONFIRMED -> DISPATCHED -> DELIVERED`).
  3. **Frontend:** Build an interactive Order Creation builder with live line-item subtotal calculation, stock availability check, and credit limit warning indicator.
- **Verification Gate:**
  - Attempt to place an order exceeding a retailer's `credit_limit` -> verify API blocks it with a clear error message.
  - Place a valid order -> verify `products.stock_quantity` decreases and `retailers.current_balance` increases accurately.

---

## Phase 4: Invoicing, Payments & Collection Tracking
**Goal:** Connect confirmed orders to invoices and track full/partial payments and overdue aging.
- **Tasks:**
  1. **Backend (`services/billing_service.py`):**
     - Auto-generate or trigger `POST /api/invoices` upon order confirmation with a configurable `due_date` (e.g., Net 15 or Net 30 days).
     - Implement `POST /api/payments` supporting partial and full payments: update `invoices.paid_amount`, transition `payment_status` (`UNPAID -> PARTIAL -> PAID`), and decrement `retailer.current_balance`.
     - Build `GET /api/collections/overdue` to flag past-due invoices and group them into aging buckets (`0-30`, `31-60`, `61-90`, `90+` days).
  2. **Frontend:** Build Invoice Detail view (print-friendly layout), Payment Entry modal, and a Collections Follow-Up priority table sorted by overdue severity.
- **Verification Gate:**
  - Record a partial payment (e.g., 40% of invoice total) -> verify invoice status becomes `PARTIAL` and retailer `current_balance` decreases by the exact payment amount.
  - Backdate a test invoice's `due_date` in MySQL -> verify it appears in the Overdue Aging list.

---

## Phase 5: Synthetic Dataset & Scikit-Learn Predictive Analytics
**Goal:** Populate realistic historical data and train ML models for payment delay risk and product demand.
- **Tasks:**
  1. **Data Generation (`analytics/generate_synthetic_data.py`):** Generate 6–12 months of realistic historical data (60+ retailers, 40+ SKUs, 800+ orders, invoices, and varied payment delays) and seed MySQL.
  2. **ML Training (`analytics/train_models.py`):**
     - Train a **Payment Delay Risk Classifier** (Random Forest / Logistic Regression) using credit utilization ratio, average historical `days_past_due`, and order frequency. Save to `analytics/models/payment_risk.joblib`.
     - Build a **Product Demand & Reorder Forecaster** (Pandas rolling averages / Linear Regression) predicting 14-day stock depletion.
  3. **Backend (`routers/analytics.py`):** Expose `/api/analytics/summary`, `/api/analytics/payment-risk`, and `/api/analytics/demand-forecast` serving real-time model inferences.
- **Verification Gate:**
  - Run `python analytics/generate_synthetic_data.py` and `python analytics/train_models.py` without errors.
  - Hit `/api/analytics/payment-risk` and verify retailers with chronic late payments receive high-risk scores.

---

## Phase 6: Executive Web Dashboard & Power BI Integration
**Goal:** Build the web analytics UI and prepare clean views for Power BI Desktop.
- **Tasks:**
  1. **Frontend:** Build the `/admin/dashboard` page displaying KPI cards (Total Sales, Total Outstanding, Overdue Amount, Low-Stock Count), Sales Trend charts, Overdue Aging breakdown, and the ML High-Risk Retailer watchlist.
  2. **Database (`database/powerbi_views.sql`):** Create denormalized SQL views (`vw_sales_summary`, `vw_aging_report`, `vw_salesperson_kpi`) for direct import into Power BI Desktop.
  3. **Verification & Polish:** Run `npm run build` in `frontend/` and `pytest` in `backend/` to ensure zero TypeScript or runtime errors.
- **Verification Gate:**
  - Manually verify dashboard KPI numbers against raw SQL `SUM()` queries on MySQL.
  - Connect Power BI Desktop to the MySQL database (or exported CSVs) and confirm all visuals refresh cleanly.