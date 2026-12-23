# Provision Billing 2.0.0 — Offline Indian Retail POS

A Windows-first, offline-first provision/grocery/general retail POS designed from the supplied master specification.

## Release status

This release implements the offline retail core and its optional integration boundaries. `REQUIREMENTS_MATRIX.md` and `RELEASE_ACCEPTANCE.md` are the release traceability and acceptance documents. The application is **not** a legal/tax-compliance guarantee; current GST/e-invoice/e-way-bill rules and printer/payment requirements must be verified before production deployment.

## Windows 11 installation

```cmd
py -3.12 -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pytest -q
python app.py
```

First-run demo account: `admin` / `admin123`. Change the password immediately for a real store.

## Build Windows EXE

```cmd
build_windows.bat
```

Output:

```text
dist\ProvisionBilling\ProvisionBilling.exe
```

Mutable database, backups, logs and generated receipts are stored in the platform application-data directory rather than beside the executable.

## Main workflows

- Login/RBAC/password management
- Open cashier shift
- Scan/search products and build cart
- Decimal quantities and configurable unit conversion
- Item discounts and promotion service
- Cash/UPI/card/bank transfer/credit/other and split payments
- Customer credit ledger and credit limits
- GST-inclusive/exclusive pricing with CGST/SGST/IGST/UTGST/cess
- Finalize invoice atomically with stock movement/payment/audit
- Hold/resume bills
- Purchases and purchase returns
- Sales returns/refunds
- Credit/debit-note readiness
- Stock adjustments and immutable movement ledger
- Low/out-of-stock inventory reporting
- Sales/purchase/profit/tax reports
- Cash payouts/deposits and Z-report shift reconciliation
- PDF A4 invoices and thermal receipt generation
- Invoice reprint from historical transaction data
- CSV product validation/import and CSV/Excel report export
- Database backup, validation, retention and safe restore
- Optional authenticated local Android barcode scanner endpoint

## Keyboard workflow

- F2 — product search/master
- F4 — barcode focus
- F6 — payment
- F7 — customer
- F8 — clear cart
- F9 — save
- F10 — hold
- F11 — resume
- Esc — close dialogs

## Architecture

UI → application services → domain calculations → repositories/SQLAlchemy models → SQLite.

Business operations are transaction-first. Historical sale rows preserve the price, discount and tax values used at the time of sale.

## Application data

Windows uses a shared application-data directory under `PROGRAMDATA` when available; development on non-Windows uses the user's local application-data area. The database is not stored in the executable directory.

## Administration and data operations

The desktop shell includes user/password administration, GST/tax setup, scanner/UPI settings, validated product CSV import, and product/sales/inventory CSV export.

## Optional integrations

GST/e-invoice/e-way-bill, live payment providers, electronic weighing scales, email/messaging and future cloud synchronization are isolated integration boundaries. They are deliberately not required for offline billing and never generate fake external confirmations.

## Demo data

Seeded products and barcodes are synthetic demo data and are not claimed to be real manufacturer registrations.
