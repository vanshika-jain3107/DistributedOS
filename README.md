# DistributorOS — B2B Distributor & Retailer Management System

**DistributorOS** is a full-stack B2B distribution ERP and predictive analytics platform built with **Next.js (App Router, TypeScript, Tailwind CSS)**, **FastAPI**, **SQLAlchemy**, **MySQL 8.0+**, **Pandas & Scikit-learn**, and **Power BI Desktop**.

---

## Key Capabilities

- **Role-Based Access Control (JWT):** Strict separation between `ADMIN` (full CRUD, credit limits, product pricing, ML analytics) and `SALESPERSON` (assigned retailers only, order creation, visit logging, payment recording).
- **Order Processing & Credit Limit Engine:** Atomic multi-table transactions validating product stock (`stock_quantity`) and enforcing `(retailer.current_balance + order.total_amount) <= retailer.credit_limit`.
- **Invoicing, Partial Payments & Aging:** Auto-invoicing on order confirmation (Net 30 default, configurable Net terms), atomic partial/full payments (`UNPAID → PARTIAL → PAID`), print-friendly invoice layout, and overdue aging buckets (`0-30`, `31-60`, `61-90`, `90+` days).
- **Scikit-Learn Predictive Analytics:**
  - **Payment Delay Risk Classifier** (`RandomForestClassifier` saved to `analytics/models/payment_risk.joblib`).
  - **14-Day Product Demand & Stockout Forecaster** (Pandas rolling averages + `LinearRegression`).
- **Executive Dashboard & Power BI Integration:** Interactive `/admin/dashboard` plus 4 denormalized MySQL views in `database/powerbi_views.sql`.
👥 Team Contributions
Avya Pareek (Data Analyst & Machine Learning Engineer)
Bullet Predictive Analytics & ML: Designed and trained machine learning models (Random Forest classifier for Payment Delay Risk and Linear Regression for Product Demand Forecasting) using Python, Pandas, and Scikit-learn.
Bullet Data Engineering: Automated synthetic historical data generation to simulate real-world distributor transactions.
Bullet Business Intelligence: Created denormalized SQL views and built executive dashboards in Power BI Desktop for KPI tracking and aging reports.
---

## Project Structure

```text
distributedOS/
├── database/
│   ├── schema.sql                      # Master MySQL 8.0+ DDL (8 tables)
│   └── powerbi_views.sql               # Denormalized views for Power BI Desktop
├── backend/
│   ├── .env.example                    # Backend environment template
│   ├── requirements.txt                # Python dependencies
│   ├── app/
│   │   ├── main.py                     # FastAPI entry point & CORS
│   │   ├── config.py                   # Pydantic Settings (.env)
│   │   ├── database.py                 # SQLAlchemy MySQL engine & session
│   │   ├── dependencies.py             # get_current_user & get_current_admin
│   │   ├── models/                     # SQLAlchemy ORM models
│   │   ├── schemas/                    # Pydantic v2 request/response schemas
│   │   ├── services/                   # Business logic & atomic transactions
│   │   └── routers/                    # Modular API routers
│   └── tests/                          # Pytest suite (unit + E2E integration)
├── analytics/
│   ├── generate_synthetic_data.py      # 9-month B2B dataset seeder
│   ├── train_models.py                 # ML training script
│   └── models/                         # Saved .joblib artifacts
└── frontend/
    ├── .env.local.example              # Frontend environment template
    └── src/
        ├── app/                        # Next.js App Router pages (/admin, /salesperson, /login, /register)
        ├── components/                 # Reusable UI modules
        └── lib/                        # Typed API client & AuthContext
```

---

## 1. Environment Setup

### Backend (`backend/.env`)
Copy `backend/.env.example` to `backend/.env` and update with your MySQL credentials:
```env
DATABASE_URL=mysql+pymysql://root:YOUR_MYSQL_PASSWORD@localhost:3306/distributor_os
JWT_SECRET_KEY=change-this-to-a-secure-random-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
CORS_ORIGINS=http://localhost:3000
```
*(If your MySQL password contains `@`, URL-encode it as `%40`.)*

### Frontend (`frontend/.env.local`)
Copy `frontend/.env.local.example` to `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 2. Database Initialization (MySQL 8.0+)

Apply the master schema and Power BI views:

```powershell
Get-Content database\schema.sql -Raw | & "mysql.exe" -u root -p
Get-Content database\powerbi_views.sql -Raw | & "mysql.exe" -u root -p
```

---

## 3. Install Dependencies, Seed Data & Train ML Models

### Backend & Analytics
```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\pip install -r backend\requirements.txt

# Seed 65 retailers, 45 SKUs, and 900 historical orders/invoices/payments
.\backend\.venv\Scripts\python.exe analytics\generate_synthetic_data.py

# Train Scikit-learn models -> analytics/models/*.joblib
.\backend\.venv\Scripts\python.exe analytics\train_models.py
```

### Frontend
```powershell
npm --prefix frontend install
```

---

## 4. Running Locally

Start both servers in separate terminals:

- **Backend (FastAPI):**
  ```powershell
  cd backend
  .\.venv\Scripts\uvicorn app.main:app --reload --port 8000
  ```
  API Swagger Docs: `http://localhost:8000/docs`

- **Frontend (Next.js):**
  ```powershell
  cd frontend
  npm run dev
  ```
  Web App: `http://localhost:3000`

---

## 5. Demo Login Credentials (Viva / Presentation)

- **Seeded Salesperson Account:**
  - Email: `aarav.rep@distributor.com`
  - Password: `Sales@1234`
  *(Additional seeded salespersons: `priya.rep@distributor.com`, `rohan.rep@distributor.com`, `sneha.rep@distributor.com`, `vikram.rep@distributor.com` — all use `Sales@1234`.)*
- **Admin Account:**
  - Register your Admin demo user at `http://localhost:3000/register` (select role **`ADMIN`**) or via `POST /api/auth/register`.

---

## 6. Verification Commands

```powershell
# Backend unit & E2E integration tests
cd backend
.\.venv\Scripts\pytest -v

# Frontend lint & production build
cd ..\frontend
npm run lint
npm run build
```
