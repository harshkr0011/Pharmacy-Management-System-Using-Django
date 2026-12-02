# PharmaCare Django REST Backend

Enterprise-grade, Indian-localized Pharmacy Management System backend built with **Python 3.12**, **Django 5.x**, and **Django REST Framework (DRF)**.

Enforces strict **First-Expiry, First-Out (FEFO)** batch allocation, multi-batch expiry tracking, atomic sales transactions, automated stock movement ledgers, GST tax compliance, and comprehensive role-based access control (RBAC).

---

## 🌟 Architecture & Apps Organization

The backend is organized into domain-driven modular Django apps in `backend/apps/`:

- **`apps.accounts`**: Custom User model (`accounts_user`), SimpleJWT authentication, token generation with custom claims, RBAC permissions (`IsAdminUserRole`, `IsStaffOrAdmin`, `IsAuthenticatedAnyRole`).
- **`apps.catalog`**: Medicine and Category master data, search filtering, soft-deletion (`status='archived'`), real-time `eligibleStock` aggregation.
- **`apps.suppliers`**: Verified pharmaceutical suppliers directory and supplier purchase history.
- **`apps.inventory`**: Multi-batch inventory tracking, FEFO stock allocation engine, 3-tier expiry alerts (Critical, Warning, Upcoming) and low-stock threshold alerts, auditable stock adjustments with mandatory reasons.
- **`apps.purchases`**: Purchase orders, batch stock intake, PO generation (`PO-YYYYMMDD-XXXX`), immutable ledger logging.
- **`apps.sales`**: POS and customer checkout, FEFO auto-allocation, `Idempotency-Key` duplicate protection, printable GST tax invoices (`INV-YYYYMMDD-XXXX`), sales history.
- **`apps.returns`**: Customer returns processing, item-level condition inspection, conditional restocking, strictly mandatory return reasons.
- **`apps.auditing`**: Immutable `StockMovement` ledger (tracking every stock inflow, sale outflow, restock, damage adjustment) and regulatory compliance `AuditLog`.
- **`apps.reports`**: Live KPI dashboard, daily sales time-series analytics, profitability and gross profit margin calculation, stock reconciliation report.
- **`apps.assistant`**: Role-aware AI Chatbot (native database-grounded AI + external LLM/OpenFDA/Wikipedia fallback) and `CalendarEvent` scheduling combined with batch expiry, purchase, and sales timelines.
- **`apps.common`**: Base models (`TimeStampedModel`), custom DRF exception handler, utility helpers.

---

## 🚀 Setup & Execution Guide

### 1. Prerequisites
- **Python**: 3.10+ (tested on Python 3.12)
- **Database**: PostgreSQL (Production) or SQLite (Default local development)

### 2. Environment Setup
```bash
cd backend

# Create and activate virtual environment (optional but recommended)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Database Migrations & Seeding
```bash
# Apply migrations (creates tables in SQLite or PostgreSQL)
python manage.py migrate

# Seed database with Indian pharma catalogue, 30+ medicines, demo users, and test batches
python manage.py seed_pharma
```

### 4. Run Development Server
```bash
python manage.py runserver 8000
# Backend will be live at http://127.0.0.1:8000
```

---

## 🔑 Demo Credentials (1-Click Login Enabled)

| Persona | Name | Email (India / Global / Individual) | Password | Access Rights |
| :--- | :--- | :--- | :--- | :--- |
| **Administrator** | **Harsh** | `admin@pharmacare.in` / `admin@pharmacare.com` / `harsh@pharmacare.in` | `Admin@123` | Full system control, purchases, suppliers, reports, audit logs |
| **Pharmacist / Staff** | **Dheeraj** | `staff@pharmacare.in` / `staff@pharmacare.com` / `dheeraj@pharmacare.in` | `Staff@123` | Point of Sale (POS), stock lookup, expiry & low-stock alerts, customer returns |
| **Customer** | **Ashmit** | `customer@pharmacare.in` / `customer@pharmacare.com` / `ashmit@pharmacare.in` | `Customer@123` | Medicine catalogue, shopping cart, UPI/COD checkout, order history & tax invoices |
| **Customer** | **Kirti** | `kirti@pharmacare.in` | `Customer@123` | Medicine catalogue, shopping cart, UPI/COD checkout, order history & tax invoices |

---

## 🧪 Automated Testing

### 1. Acceptance Invariant Test Suite (10/10 PASS)
Verifies core business rules, FEFO allocation, expired batch shield, mandatory reasons, non-negative stock, RBAC, and idempotency:
```bash
python manage.py test apps.common.tests
```

### 2. AI Chatbot & Calendar Test Suite (4/4 PASS)
```bash
python manage.py test apps.assistant
```

### 3. 11-Module End-to-End System Audit
Validates business modules and API contracts:
```bash
python manage.py test apps.common.system_audit
```

---

## 📡 REST API Reference

All endpoints are mounted under `/api/` with 100% frontend contract compatibility:

| Endpoint | Method | Permission | Description |
| :--- | :--- | :--- | :--- |
| `/api/auth/register` | `POST` | Public | Register new user account |
| `/api/auth/login` | `POST` | Public | Login with email & password, returns JWT token & user |
| `/api/auth/profile` | `GET` | Authenticated | Current authenticated user profile |
| `/api/auth/users` | `GET` | Admin | List staff and customer users |
| `/api/categories` | `GET` | Public | List all active product categories |
| `/api/categories` | `POST` | Admin | Create category (unique name validation) |
| `/api/categories/:id` | `PUT` | Admin | Update category details |
| `/api/medicines` | `GET` | Public | Search/filter medicines with real-time `eligibleStock` |
| `/api/medicines/:id` | `GET` | Public | Medicine details with active batch breakdown |
| `/api/medicines` | `POST` | Admin | Create medicine record |
| `/api/medicines/:id` | `PUT` | Admin/Staff | Update medicine master details |
| `/api/medicines/:id` | `DELETE` | Admin | Soft-delete medicine (`status='archived'`) |
| `/api/suppliers` | `GET` | Admin/Staff | List verified pharmaceutical suppliers |
| `/api/suppliers` | `POST` | Admin | Register new supplier |
| `/api/suppliers/:id` | `PUT` | Admin | Update supplier contact info |
| `/api/suppliers/:id/purchases` | `GET` | Admin | Purchase order history for supplier |
| `/api/purchases` | `GET` | Admin | List all purchase orders |
| `/api/purchases` | `POST` | Admin | Create purchase order & intake stock into batches |
| `/api/purchases/:id` | `GET` | Admin | Get purchase order details |
| `/api/inventory` / `/api/inventory/batches` | `GET` | Admin/Staff | List batches with FEFO status & days until expiry |
| `/api/inventory/alerts` | `GET` | Admin/Staff | 3-tier expiry alerts (<30d, 31-60d, 61-90d) & low-stock alerts |
| `/api/inventory/adjust` | `POST` | Admin/Staff | Adjust stock (requires mandatory reason) |
| `/api/sales` | `POST` | Authenticated | Checkout sale via FEFO allocation (supports `Idempotency-Key`) |
| `/api/sales` | `GET` | Authenticated | List sales transactions (filtered by role / customer) |
| `/api/sales/:id` | `GET` | Authenticated | Get sale details |
| `/api/sales/:id/invoice` | `GET` | Authenticated | Get printable GST tax invoice data |
| `/api/returns` | `POST` | Admin/Staff | Process return with mandatory reason & inspection |
| `/api/returns` | `GET` | Admin/Staff | List customer returns history |
| `/api/stock/movements` | `GET` | Admin/Staff | Immutable stock movement ledger |
| `/api/reports/dashboard` | `GET` | Admin/Staff | Summary KPI cards and alerts counts |
| `/api/reports/sales` | `GET` | Admin | Time-series sales revenue, top products, profitability |
| `/api/reports/stock` | `GET` | Admin | Stock ledger reconciliation report |
| `/api/reports/expiry` | `GET` | Admin/Staff | Expiry alerts summary |
| `/api/audit-logs` | `GET` | Admin | Regulatory compliance audit trail |
| `/api/assistant/chat` | `POST` | Authenticated | AI Chatbot (local DB answers + external API fallback & chat reminders) |
| `/api/calendar/events` | `GET` / `POST` | Authenticated | List monthly custom + system calendar events, or create a custom event |
| `/api/calendar/events/:id` | `PUT` / `PATCH` / `DELETE` | Authenticated | Update or delete a custom calendar event |
