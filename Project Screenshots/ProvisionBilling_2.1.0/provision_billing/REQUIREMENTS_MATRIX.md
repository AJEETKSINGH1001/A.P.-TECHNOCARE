# Provision Billing 2.1.0 — Master Prompt Traceability Matrix

Legend: **FULL** = offline application workflow implemented; **CORE** = deliberately isolated extension boundary required by the master prompt; **TESTED** = covered by automated tests.

| Requirement group | Status | Notes |
|---|---|---|
| Offline-first operation | FULL / TESTED | Local SQLite source of truth; core billing needs no internet |
| Authentication/RBAC | FULL / TESTED | Strong password hashing, roles and permission checks |
| Product master | FULL | Create/edit workflow exposes pricing, costs, GST, units, supplier, stock controls, batch/expiry/variable flags and metadata |
| Multiple barcodes | FULL / TESTED | Primary plus editable alternate aliases |
| Unit conversion | FULL | Conversion factor and decimal quantities |
| Variable quantity | FULL / TESTED | Decimal quantity support |
| Batch/expiry + FEFO/FIFO/manual | FULL / TESTED | Batch allocation service and UI visibility |
| USB/manual barcode | FULL / TESTED | Common barcode service and scanner-first POS |
| Android scanner | CORE | Authenticated local endpoint; optional phone client remains decoupled |
| Search/pagination | FULL / TESTED | Indexed service search; UI does not load the whole catalog into a POS cart |
| POS cart/keyboard workflow | FULL | Rapid scans, quantity, price/discount permission checks, F-key workflow |
| Hold/resume | FULL | Held bills do not post sale/inventory/payment |
| Discounts/promotions/price levels | FULL / TESTED | Services and POS controls |
| GST/tax engine | FULL / TESTED | Configurable inclusive/exclusive, GST components, cess, exempt/zero-rated |
| GST document readiness | FULL | Tax Invoice and note service boundaries; historical values retained |
| Customer master/ledger | FULL / TESTED | Optional walk-in, credit, partial payment and ledger events |
| Payment engine | FULL / TESTED | Cash/UPI/card/bank/other/credit, partial and split |
| Static UPI | FULL | Merchant configuration; no false online confirmation |
| Live payment API | CORE | Provider interface only; no fabricated confirmation |
| Shift/Z report/cash reconciliation | FULL / TESTED | Opening, cash movements, expected/count/variance |
| Inventory ledger/negative stock | FULL / TESTED | Auditable movements and configured policy |
| Purchases/purchase returns | FULL / TESTED | Atomic stock posting and separate returns |
| Sales returns/refunds | FULL / TESTED | Partial quantity return with stock restoration |
| Credit/debit notes | FULL | Controlled note service boundary |
| Financial-year invoice numbering | FULL / TESTED | Sequence table |
| Idempotency | FULL / TESTED | Transaction UID and payment idempotency keys |
| Historical invoice immutability/reprint | FULL | Stored transaction values; A4 PDF and 58/80mm receipt generation |
| Printing abstraction | FULL | PDF, thermal text and Windows print dispatch |
| Sales history | FULL | Filtered history and reprint workflow |
| Reporting | FULL | Sales, inventory, purchase, profit, tax, dashboard plus CSV/Excel/PDF export |
| Dashboard | FULL | Sales, bills, stock, credit and payment-method totals |
| Expenses/cash movements | FULL | Operational records and shift cash impact |
| User administration | FULL | User creation and password reset |
| Tax/store/scanner configuration | FULL | Desktop configuration workflows |
| Audit logging | FULL | Database audit records separate from application logs |
| Backup/restore | FULL / TESTED | Safety backup, integrity validation, retention and restore |
| CSV import/export | FULL / TESTED | Atomic validated product import and operational exports |
| Excel export | FULL | Product, sales, inventory and report export |
| Application logging | FULL | File logging separated from business audit |
| Migration readiness | FULL | Versioned bootstrap plus Alembic structure |
| PyInstaller/Windows packaging | FULL | Build and launcher scripts |
| Future multi-terminal/cloud readiness | CORE | IDs and service boundaries preserve migration path |
| Weighing-scale integration | CORE | Variable quantity ready; hardware driver remains optional |
| GST/e-invoice/e-way APIs | CORE | Isolated services; official provider/API must be configured and verified |
| Email/WhatsApp/cloud sync | CORE | Optional extension points only |

## Release gate

- 13 automated tests pass.
- Application modules compile successfully.
- ZIP integrity and packaging metadata are checked before release.
