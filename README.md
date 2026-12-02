# PharmaCare – Pharmacy Management System

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Render-brightgreen?style=for-the-badge&logo=render)](https://pharmacy-management-system-using-django.onrender.com/login)
[![Django](https://img.shields.io/badge/Backend-Django%205%20%7C%20DRF-092E20?style=for-the-badge&logo=django)](https://www.djangoproject.com/)
[![React](https://img.shields.io/badge/Frontend-React%2018%20%7C%20Tailwind-61DAFB?style=for-the-badge&logo=react)](https://react.dev/)

> 🌐 **Live Web Application**: [https://pharmacy-management-system-using-django.onrender.com/login](https://pharmacy-management-system-using-django.onrender.com/login)
>
> **Enterprise-grade, Indian-localized Pharmacy Management System** built with **React.js 18 (Vite)** + **Tailwind CSS** on the frontend, and **Python 3.12** + **Django 5.x** + **Django REST Framework (DRF)** on the backend.
> Enforces strict **First-Expiry, First-Out (FEFO)** batch allocation, multi-batch expiry tracking, atomic sales transactions, automated stock movement ledgers, GST tax compliance, and comprehensive role-based access control (RBAC).
>
> 📱💻🖥️📺 **Fully Responsive**: Optimized across Mobile Phones, Tablets, Laptops, and Smart TV / 4K Ultra-wide displays.

---

## 🌟 Key System Capabilities

- **Strict FEFO Inventory Engine**: Automatically prioritizes non-expired batches with the earliest expiry dates.
- **Expired Batch Shield**: Expired stock (`expiryDate <= today`) is locked and cannot be sold under any circumstances.
- **Non-Negative Invariant**: Guarantees physical and database stock balances never drop below zero.
- **Immutable Movement Ledger**: Automatically logs every purchase, sale, return, damage adjustment, and disposal to `StockMovement`.
- **Mandatory Reason Enforcement**: Every stock adjustment and customer return strictly requires a validated audit reason.
- **Idempotency Protection**: Supports `Idempotency-Key` headers on sales requests to prevent double billing or duplicate stock deductions on network retries.
- **3-Tier Expiry & Low-Stock Alerts**: Proactive alert windows (Critical &lt;30d, Warning &lt;60d, Upcoming &lt;90d) and automated low-stock reorder thresholds with click-to-stock batch redirection.
- **PharmaCare AI Chatbot (Hybrid Local + External API)**: Floating role-aware assistant across all pages that answers from live pharmacy inventory, sales/orders, alerts, and calendar data—and automatically falls back to configured LLM APIs (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY`) or public OpenFDA / Wikipedia APIs when native DB lookup cannot match a query.
- **Pharmacy Calendar & Reminders**: Interactive monthly calendar and day agenda combining personal/team reminders (including chat-created reminders) with auto-synced batch expiry dates, purchase orders, and sales/order timelines; clicking expiring stock redirects straight to the highlighted batch in **Batch Inventory**.
- **Indian Market Localization (₹ INR)**:
  - Indian Rupee (`₹`) currency formatting across all pages.
  - 30+ leading Indian pharmaceutical brand names (*Dolo 650mg*, *Augmentin 625 Duo*, *Crocin Advance*, *Pan-D*, *Telma 40mg*, *Glycomet 500mg SR*, *Limcee 500mg*, *Becosules*, *Shelcal 500mg*, *Zincovit*, *Revital H*, etc.).
  - Top Indian distributors (*Sun Pharma*, *Cipla Medpro*, *Dr. Reddy's*, *Mankind*).
  - Indian tax invoicing with **GSTIN** (`29AABCP1234M1Z8`) and Drug License (`DL: KA-BLR-98765`).
  - Indian payment modes: **UPI / QR (GPay, PhonePe, Paytm)**, **Cash on Delivery (COD)**, and **RuPay / Card**.
- **Role-Based Access Control (RBAC)**: Distinct interfaces and API authorization across **Admin**, **Pharmacist/Staff**, and **Customer**.

---

## 🚀 Quick Start Guide

### Step 1: Backend Setup (Django + DRF)

1. Open a terminal and navigate to the backend folder:
   ```bash
   cd backend
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run database migrations:
   ```bash
   python manage.py migrate
   ```

4. Seed the Indian pharmaceutical catalogue and demo users:
   ```bash
   python manage.py seed_pharma
   ```

5. Start the Django backend server:
   ```bash
   python manage.py runserver 8000
   # Server runs on http://127.0.0.1:8000
   ```

---

### Step 2: Frontend Setup (React 18 + Vite)

1. Open a second terminal and navigate to the client folder:
   ```bash
   cd client
   ```

2. Install client dependencies:
   ```bash
   npm install
   ```

3. Start the Vite development server:
   ```bash
   npm run dev
   # App will be accessible at http://localhost:3000
   ```

---

## 🔑 Demo Credentials (1-Click Login Enabled)

| Persona | Name | Email (India / Global / Individual) | Password | Access Rights |
| :--- | :--- | :--- | :--- | :--- |
| **Administrator** | **Harsh** | `admin@pharmacare.in` / `admin@pharmacare.com` / `harsh@pharmacare.in` | `Admin@123` | Full system control, purchases, suppliers, reports, audit logs |
| **Pharmacist / Staff** | **Dheeraj** | `staff@pharmacare.in` / `staff@pharmacare.com` / `dheeraj@pharmacare.in` | `Staff@123` | Point of Sale (POS), stock lookup, expiry & low-stock alerts, customer returns |
| **Customer** | **Ashmit** | `customer@pharmacare.in` / `customer@pharmacare.com` / `ashmit@pharmacare.in` | `Customer@123` | Medicine catalogue, shopping cart, UPI/COD checkout, order history & tax invoices |
| **Customer** | **Kirti** | `kirti@pharmacare.in` | `Customer@123` | Medicine catalogue, shopping cart, UPI/COD checkout, order history & tax invoices |

> **Pro Tip**: The application includes **1-click demo login buttons** on the login page and a **Quick Role Switcher** on the top navigation bar and mobile drawer for instant evaluation!

---

## 🧪 Automated Testing & System Audit

### 1. Acceptance Invariant Test Suite (10/10 PASS)
Run the automated Django test suite verifying all core business invariants:
```bash
cd backend
python manage.py test apps.common.tests
```

| ID | Test Scenario | Category | Result |
| :---: | :--- | :---: | :---: |
| **T01** | A sale deducts stock from the correct batch using FEFO (earliest expiry first) | Core | **PASSED** |
| **T02** | An expired batch cannot be sold under any circumstances | Negative | **PASSED** |
| **T03** | Low-stock alert appears correctly when available stock drops &le; reorder level | Core | **PASSED** |
| **T04** | Near-expiry alerts appear correctly across defined alert windows (&lt;30d, &lt;60d) | Core | **PASSED** |
| **T05** | Returns strictly require an explicit reason (negative validation) | Negative | **PASSED** |
| **T06** | Stock adjustments are recorded in both StockMovement ledger and AuditLog | Core | **PASSED** |
| **T07** | Stock quantity never becomes negative under excessive purchase or adjustment | Negative | **PASSED** |
| **T08** | Stock reconciliation report reconciles purchases, sales, and adjustments | Core | **PASSED** |
| **T09** | Customer or unauthenticated requests cannot access protected Admin APIs (RBAC) | Security | **PASSED** |
| **T10** | Duplicate sale requests with identical `Idempotency-Key` do not deduct stock twice | Reliability | **PASSED** |

### 2. AI Assistant & Calendar Test Suite (4/4 PASS)
Verify the AI Chatbot (native DB lookup, reminder creation, and external API fallback) and Calendar CRUD/RBAC:
```bash
cd backend
python manage.py test apps.assistant
```

### 3. Complete Integration System Audit
Run the end-to-end audit script verifying all modules:
```bash
cd backend
python manage.py test apps.common.system_audit
```

---

## 📁 Repository Structure

```
Pharmacy-Management-System/
├── client/                      # Modern React 18 + Vite + Tailwind CSS Frontend
│   ├── src/
│   │   ├── components/          # Reusable UI, StatCards, Layout, AiChatbot, and Tax Invoice Modals
│   │   ├── context/             # AuthContext (JWT + RBAC) and CartContext
│   │   ├── pages/
│   │   │   ├── admin/           # Admin Dashboard, Catalog, Suppliers, Batches, Reports
│   │   │   ├── staff/           # Staff Dashboard, Point of Sale (POS), Expiry Alerts
│   │   │   ├── customer/        # Customer Shop, Cart, Order History
│   │   │   └── common/          # Shared Pharmacy Calendar & Reminders
│   │   ├── services/            # Axios API client & interceptors
│   │   ├── App.jsx              # Protected route definitions
│   │   └── main.jsx
│   ├── tailwind.config.js       # Responsive breakpoints
│   └── vite.config.js           # Proxies /api to http://127.0.0.1:8000
│
├── backend/                     # Python / Django / DRF REST API
│   ├── pharmacare/              # Project settings & root routing
│   │   ├── settings.py          # PostgreSQL / SQLite dual DB, SimpleJWT, CORS
│   │   ├── urls.py              # Routes mounted under /api/
│   │   └── wsgi.py
│   ├── apps/                    # Domain-driven modular Django apps
│   │   ├── accounts/            # User model, SimpleJWT, RBAC
│   │   ├── catalog/             # Category & Medicine models & views
│   │   ├── suppliers/           # Supplier directory & purchase history
│   │   ├── inventory/           # Batch tracking, FEFO engine, Expiry alerts
│   │   ├── purchases/           # Purchase orders & stock intake
│   │   ├── sales/               # POS Billing, checkout, idempotency, GST invoice
│   │   ├── returns/             # Customer returns & conditional restock
│   │   ├── auditing/            # StockMovement ledger & AuditLog
│   │   ├── reports/             # KPI dashboard, profitability, reconciliation
│   │   ├── assistant/           # AI Chatbot (Local + External API) & Pharmacy Calendar
│   │   └── common/              # Base models, exception handler, tests, seed command
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
│
├── docs/                        # Complete technical documentation
│   ├── architecture.md          # System architecture & FEFO specifications
│   ├── database-schema.md       # Relational schema definitions
│   └── api-documentation.md     # REST API endpoint reference
│
├── .env.example                 # Environment configuration template
├── .gitignore
└── README.md
```

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite 5, Tailwind CSS, Lucide React, Recharts |
| **Backend** | Python 3.12, Django 5.x, Django REST Framework (DRF) |
| **Database** | PostgreSQL (Primary) / SQLite (Local Test Fallback) |
| **Authentication** | JWT via `djangorestframework-simplejwt`, RBAC permissions |
| **Testing** | Django Test Framework, APITestCase |
| **Invoicing** | Standardized GST pharmacy tax invoices with CSS print queries |

---

## 📄 License

This project is licensed under the ISC License.
