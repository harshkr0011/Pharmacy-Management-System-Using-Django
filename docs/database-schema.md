# PharmaCare Database Schema & Data Models (Django Relational Models)

## Relational Schema Overview

```mermaid
erDiagram
    User ||--o{ Sale : records
    User ||--o{ Purchase : orders
    User ||--o{ ReturnRecord : processes
    User ||--o{ AuditLog : generates
    User ||--o{ StockMovement : performs
    Category ||--o{ Medicine : classifies
    Medicine ||--o{ Batch : contains
    Medicine ||--o{ StockMovement : tracks
    Supplier ||--o{ Purchase : supplies
    Supplier ||--o{ Batch : provides
    Purchase ||--o{ PurchaseItem : contains
    Sale ||--o{ SaleItem : contains
    SaleItem ||--o{ SaleItemAllocation : allocates
    Sale ||--o{ ReturnRecord : references
    ReturnRecord ||--o{ ReturnItem : contains
```

---

## Model Definitions & Database Tables

### 1. User (`accounts_user`)
- `id`: BigAutoField (Primary Key)
- `name`: CharField(255)
- `email`: EmailField (unique, indexed)
- `password`: CharField(128) (PBKDF2 SHA-256 hashed)
- `role`: CharField(20) [admin, staff, customer]
- `phone`: CharField(50)
- `is_active`: BooleanField (default: True)
- `is_staff`: BooleanField (default: False)
- `created_at`: DateTimeField (auto_now_add=True)
- `updated_at`: DateTimeField (auto_now=True)

### 2. Category (`catalog_category`)
- `id`: BigAutoField (Primary Key)
- `name`: CharField(255, unique=True)
- `description`: TextField
- `is_active`: BooleanField (default: True)
- `created_at`, `updated_at`: DateTimeField

### 3. Medicine (`catalog_medicine`)
- `id`: BigAutoField (Primary Key)
- `name`: CharField(255, unique=True)
- `generic_name`: CharField(255)
- `manufacturer`: CharField(255)
- `category`: ForeignKey -> Category (null=True, SET_NULL)
- `category_name`: CharField(255)
- `sku`: CharField(100, unique=True, null=True)
- `barcode`: CharField(100)
- `description`: TextField
- `reorder_level`: IntegerField (default: 10)
- `tax_rate`: FloatField (default: 5.0)
- `price`: FloatField
- `picture`: CharField(500)
- `quantity`: IntegerField (default: 0)
- `quantity_sold`: IntegerField (default: 0)
- `medical_use`: CharField(255)
- `status`: CharField(20) [unarchived, archived]
- `is_active`: BooleanField (default: True)

### 4. Batch (`inventory_batch`)
- `id`: BigAutoField (Primary Key)
- `medicine`: ForeignKey -> Medicine (CASCADE)
- `supplier`: ForeignKey -> Supplier (null=True, SET_NULL)
- `batch_number`: CharField(100)
- `quantity`: IntegerField (min: 0)
- `initial_quantity`: IntegerField
- `purchase_price`: FloatField
- `selling_price`: FloatField
- `expiry_date`: DateTimeField (indexed)
- `status`: CharField(20) [active, expired, depleted]
- `received_at`: DateTimeField
- `unique_together`: `("medicine", "batch_number")`

### 5. Supplier (`suppliers_supplier`)
- `id`: BigAutoField (Primary Key)
- `name`: CharField(255)
- `contact_person`: CharField(255)
- `email`: CharField(255)
- `phone`: CharField(50)
- `address`: TextField
- `is_active`: BooleanField (default: True)

### 6. Purchase & PurchaseItem (`purchases_purchase`, `purchases_purchaseitem`)
- `Purchase`: `purchase_number` (unique, PO-YYYYMMDD-XXXX), `supplier` (FK), `subtotal`, `tax_amount`, `total_amount`, `status`, `created_by` (FK), `purchase_date`, `notes`
- `PurchaseItem`: `purchase` (FK), `medicine` (FK), `batch_number`, `quantity`, `purchase_price`, `selling_price`, `expiry_date`, `subtotal`

### 7. Sale, SaleItem & Allocation (`sales_sale`, `sales_saleitem`, `sales_saleitemallocation`)
- `Sale`: `invoice_number` (unique, INV-YYYYMMDD-XXXX), `customer` (FK, optional), `customer_name`, `customer_email`, `customer_phone`, `subtotal`, `tax_amount`, `discount`, `total_amount`, `payment_method`, `status`, `idempotency_key` (unique, sparse), `created_by` (FK)
- `SaleItem`: `sale` (FK), `medicine` (FK), `medicine_name`, `quantity`, `unit_price`, `tax_rate`, `subtotal`
- `SaleItemAllocation`: `sale_item` (FK), `batch` (FK), `batch_number`, `quantity`, `expiry_date`, `purchase_price`, `selling_price`

### 8. ReturnRecord & ReturnItem (`returns_returnrecord`, `returns_returnitem`)
- `ReturnRecord`: `sale` (FK), `invoice_number`, `customer` (FK, optional), `total_refund`, `reason` (**strictly mandatory**), `status`, `processed_by` (FK)
- `ReturnItem`: `return_record` (FK), `medicine` (FK), `batch` (FK), `quantity`, `unit_refund`, `subtotal`, `reason` (**mandatory**), `condition`, `restocked`

### 9. StockMovement (`auditing_stockmovement`)
- `id`: BigAutoField (Primary Key)
- `medicine`: ForeignKey -> Medicine
- `batch`: ForeignKey -> Batch
- `movement_type`: CharField(30) [PURCHASE, SALE, RETURN_RESTOCK, ADJUSTMENT_DAMAGE, ADJUSTMENT_EXPIRED, ADJUSTMENT_MANUAL]
- `quantity`: IntegerField (positive for inflow, negative for outflow)
- `balance_after`: IntegerField
- `reference_type`: CharField(20) [Purchase, Sale, Return, Adjustment]
- `reference_id`: CharField(50)
- `reason`: TextField
- `performed_by`: ForeignKey -> User

### 10. AuditLog (`auditing_auditlog`)
- `id`: BigAutoField (Primary Key)
- `user`: ForeignKey -> User (null=True, SET_NULL)
- `user_name`: CharField(255)
- `user_role`: CharField(50)
- `action`: CharField(100)
- `resource_type`: CharField(100)
- `resource_id`: CharField(50)
- `details`: JSONField
- `ip_address`: CharField(100)
- `created_at`: DateTimeField
