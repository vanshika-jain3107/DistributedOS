# GEMINI.md — DistributorOS Workspace Rules & Architecture

## 1. Project Identity & Stack Mandates
- **Project Name:** DistributorOS (B2B Distributor & Retailer Management System)
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS
- **Backend API:** Python 3.11+, FastAPI, SQLAlchemy (or SQLModel), Pydantic v2
- **Database:** MySQL 8.0+
- **Analytics & ML:** Python, Pandas, Scikit-learn
- **BI Reporting:** Power BI Desktop (connected to MySQL / exported CSV views)

## 2. Directory Structure (Strict Enforcement)
Maintain strict separation between frontend, backend, database scripts, and analytics:

```text
distributor-os/
├── GEMINI.md
├── IMPLEMENTATION_PLAN.md
├── frontend/                 # Next.js + TypeScript app
│   ├── src/app/              # App Router pages (admin, salesperson, auth)
│   ├── src/components/       # Reusable UI components
│   └── src/lib/              # Typed API client & auth helpers
├── backend/                  # FastAPI application
│   ├── app/
│   │   ├── main.py           # FastAPI entry point & CORS
│   │   ├── database.py       # MySQL connection & session
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── routers/          # Modular route handlers
│   │   └── services/         # Business logic (credit checks, invoicing)
│   └── requirements.txt
├── analytics/                # Offline & API-served Data Science scripts
│   ├── generate_synthetic_data.py
│   ├── train_models.py       # Scikit-learn payment risk & demand models
│   └── models/               # Saved .joblib model artifacts
└── database/
    └── schema.sql            # Master MySQL DDL script
```

## 3. Core Mandates & Negative Constraints
- **DO** validate every API payload with Pydantic schemas on the backend and TypeScript interfaces on the frontend.
- **DO** enforce Role-Based Access Control (RBAC) via JWT dependencies (`get_current_admin`, `get_current_user`) on every protected route.
- **DO** wrap multi-table mutations (e.g., Order Creation + Stock Deduction + Balance Update) inside atomic database transactions.
- **DO NOT** hardcode database credentials, JWT secrets, or API URLs. Always read from `.env` files.
- **DO NOT** bypass credit-limit validation when creating or confirming an order.
- **DO NOT** introduce unrequested ORMs, state libraries, or alternative databases (e.g., do not swap MySQL for SQLite or Prisma).
- **DO NOT** generate monolithic files. Keep routers, business logic services, and database models in separate files.

## 4. Single Source of Truth: MySQL Database Schema
All ORM models and migrations must match these exact tables and columns:
- `users`: `user_id` (PK, AI), `name`, `email` (UNIQUE), `password_hash`, `role` ENUM('ADMIN', 'SALESPERSON'), `is_active` BOOLEAN, `created_at`
- `retailers`: `retailer_id` (PK, AI), `business_name`, `contact_person`, `phone`, `address`, `assigned_salesperson_id` (FK -> users.user_id), `credit_limit` DECIMAL(12,2), `current_balance` DECIMAL(12,2) DEFAULT 0.00
- `products`: `product_id` (PK, AI), `sku` (UNIQUE), `name`, `category`, `unit_price` DECIMAL(10,2), `stock_quantity` INT, `reorder_threshold` INT
- `orders`: `order_id` (PK, AI), `retailer_id` (FK), `salesperson_id` (FK), `order_date` DATETIME, `status` ENUM('PENDING', 'CONFIRMED', 'DISPATCHED', 'DELIVERED', 'CANCELLED'), `total_amount` DECIMAL(12,2)
- `order_items`: `item_id` (PK, AI), `order_id` (FK), `product_id` (FK), `quantity` INT, `unit_price` DECIMAL(10,2), `subtotal` DECIMAL(12,2)
- `invoices`: `invoice_id` (PK, AI), `order_id` (FK, UNIQUE), `retailer_id` (FK), `invoice_date` DATE, `due_date` DATE, `total_amount` DECIMAL(12,2), `paid_amount` DECIMAL(12,2) DEFAULT 0.00, `payment_status` ENUM('UNPAID', 'PARTIAL', 'PAID', 'OVERDUE')
- `payments`: `payment_id` (PK, AI), `invoice_id` (FK), `retailer_id` (FK), `payment_date` DATETIME, `amount_paid` DECIMAL(10,2), `payment_mode` ENUM('CASH', 'UPI', 'BANK_TRANSFER', 'CHEQUE'), `recorded_by` (FK -> users.user_id)
- `sales_activities`: `activity_id` (PK, AI), `salesperson_id` (FK), `retailer_id` (FK), `visit_date` DATETIME, `notes` TEXT, `outcome` VARCHAR(100)

## 5. Role & Permission Matrix
- **ADMIN:** Full CRUD on users, retailers, products, orders, invoices, payments, and full access to ML analytics & aging reports.
- **SALESPERSON:** Can view assigned retailers only, create orders for assigned retailers, log `sales_activities`, and record payments. Cannot edit `credit_limit`, delete invoices, or alter product prices.

## 6. Antigravity Execution Protocol
- Before modifying multi-file architecture, generate an **Implementation Plan artifact** for review.
- After completing any phase, run backend tests (`pytest`) or type checks (`npm run build`) in the terminal to verify zero errors before marking the task complete.