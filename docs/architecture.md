# PharmaCare System Architecture & Technical Specifications (Django + DRF)

## 1. High-Level Architecture Overview
PharmaCare is designed as a **Domain-Driven Modular Backend** using **Python 3.12**, **Django 5.x**, **Django REST Framework (DRF)**, and **PostgreSQL** (with dual-engine SQLite support for local testing). It connects seamlessly to the **React 18 + Vite + Tailwind CSS** client frontend.

```mermaid
graph TD
    Client["React 18 + Vite (Client)\nTailwind CSS + Lucide React"]
    Gateway["Django REST Framework API Gateway\n(SimpleJWT Auth + Custom RBAC Guards)"]
    Services["Business Service Layer\nFEFO Engine | Alert Engine | Audit Service"]
    Apps["Modular Django Apps\naccounts | catalog | suppliers | inventory\npurchases | sales | returns | auditing | reports"]
    DB[("PostgreSQL / SQLite Database\nTables: accounts_user, catalog_category, catalog_medicine,\ninventory_batch, purchases_purchase, sales_sale, etc.")]

    Client -->|REST JSON / Bearer Token| Gateway
    Gateway --> Apps
    Apps --> Services
    Apps --> DB
```

---

## 2. FEFO (First Expiry, First Out) Inventory Engine

The central business rule of the system is First Expiry, First Out.

### Core Guarantees
1. **Multi-Batch Tracking**: Every medicine has one or more independent batches, each with its own `batch_number`, `quantity`, `purchase_price`, `selling_price`, and `expiry_date`.
2. **Expired Batch Shield**: Batches with `expiry_date <= now` are strictly excluded from allocation. Expired stock cannot be sold under any circumstances.
3. **Earliest Expiry Priority**: The system queries active batches with `quantity > 0` and `expiry_date > now`, sorted ascending by `expiry_date`.
4. **Split Allocation**: When requested quantity exceeds a single batch, the system allocates the maximum available units from the earliest batch and fulfills the remaining requirement from subsequent eligible batches.
5. **Non-Negative Invariant**: Batch balances are validated against `< 0` before any deduction is saved.
6. **Stock Movement Ledger**: Every batch deduction creates an immutable record in `StockMovement` with type `SALE`.

---

## 3. Atomic Transactions & Idempotency Key

### Transaction Handling
Sales operations and stock deductions are executed atomically using `transaction.atomic()`. If any batch validation, stock deduction, or invoice creation fails, the entire transaction is rolled back.

### Idempotency Protection
Clients submit an `Idempotency-Key` header with each checkout request. The system stores the key on the `Sale` model. If a network retry occurs with the same key, the existing invoice is returned immediately without deducting stock twice.

---

## 4. Role-Based Access Control (RBAC)

The system enforces three primary roles:
- **Admin**: Full access across all collections, purchasing, reporting, user management, and audit logs.
- **Staff / Pharmacist**: Operational access to POS billing, stock lookup, expiry/low-stock alerts, customer returns, and sales history.
- **Customer**: Access to catalog browsing, shopping cart, customer checkout, order history, and invoice downloads.
