# PharmaCare REST API Specification

Base URL: `http://localhost:8000/api`

---

## 1. Authentication & Users
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/auth/register` | POST | Public | Register new customer account |
| `/auth/login` | POST | Public | Login with email & password, returns JWT token |
| `/auth/profile` | GET | Private | Get profile details of authenticated user |
| `/auth/users` | GET | Admin | List staff and customer users |

---

## 2. Categories
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/categories` | GET | Public | List all active categories |
| `/categories` | POST | Admin | Create a new category |
| `/categories/:id` | PUT | Admin | Update category details |

---

## 3. Medicines
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/medicines` | GET | Public | Search/filter medicines with real-time eligible stock |
| `/medicines/:id` | GET | Public | Get medicine details with its batch breakdown |
| `/medicines` | POST | Admin | Add new medicine to catalog |
| `/medicines/:id` | PUT | Admin/Staff | Edit medicine master details |
| `/medicines/:id` | DELETE | Admin | Archive (soft-delete) medicine |

---

## 4. Suppliers
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/suppliers` | GET | Admin/Staff | List verified pharmaceutical suppliers |
| `/suppliers` | POST | Admin | Register new supplier |
| `/suppliers/:id` | PUT | Admin | Update supplier contact info |
| `/suppliers/:id/purchases` | GET | Admin | View purchase order history for supplier |

---

## 5. Purchases
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/purchases` | GET | Admin | List all purchase orders |
| `/purchases/:id` | GET | Admin | Get purchase order details |
| `/purchases` | POST | Admin | Create purchase order & intake stock into batches |

---

## 6. Inventory & Alerts
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/inventory/batches` | GET | Admin/Staff | List batches with FEFO status & days until expiry |
| `/inventory/alerts` | GET | Admin/Staff | Get 3-tier expiry alerts and low-stock alerts |
| `/inventory/adjust` | POST | Admin/Staff | Adjust stock (requires mandatory reason) |

---

## 7. Sales & Invoicing
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/sales` | POST | Authenticated | Checkout sale via FEFO allocation (supports Idempotency-Key) |
| `/sales` | GET | Authenticated | List sales transactions (filtered by role) |
| `/sales/:id` | GET | Authenticated | Get sale details |
| `/sales/:id/invoice` | GET | Authenticated | Get printable tax invoice data |

---

## 8. Returns
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/returns` | POST | Admin/Staff | Process return with mandatory reason & inspection |
| `/returns` | GET | Admin/Staff | List customer returns history |

---

## 9. Reports & Auditing
| Endpoint | Method | Access | Description |
| :--- | :--- | :--- | :--- |
| `/reports/dashboard` | GET | Admin/Staff | Summary KPI cards and alerts counts |
| `/reports/sales` | GET | Admin | Time-series sales revenue & top products |
| `/reports/stock` | GET | Admin | Stock ledger reconciliation report |
| `/stock/movements` | GET | Admin/Staff | Immutable stock movement ledger |
| `/audit-logs` | GET | Admin | Regulatory compliance audit trail |
