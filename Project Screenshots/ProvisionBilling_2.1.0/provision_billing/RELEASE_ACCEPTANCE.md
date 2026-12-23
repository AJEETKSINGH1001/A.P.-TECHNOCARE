# Provision Billing 2.1.0 — Release Acceptance

This release closes the remaining offline-core workflow gaps identified during the master-prompt audit.

## Added in 2.1.0

- Full product-master edit workflow with category, brand, HSN, pricing, minimum price, costs, reorder controls, conversion factor, supplier, tax mode, batch/expiry/variable-quantity flags and alternate barcode management.
- Sales-history filtering by invoice/status plus stored-transaction A4 PDF reprint, 58mm receipt generation and Windows print dispatch.
- Operational report exports from the desktop UI in CSV, Excel and PDF.
- Product, sales and inventory Excel exports.
- Existing service-level extension points remain isolated for government GST/e-invoice/e-way integrations, live payment providers, weighing hardware and optional cloud/messaging delivery; these are intentionally not fabricated or made internet-dependent.

## Automated release gate

- `pytest -q` => 13 passed.
- Python compilation of application modules succeeds.
- SQLite foreign keys/WAL and versioned migration bootstrap remain enabled.
- Windows launcher/build scripts remain present.

## Offline acceptance scope

Core login, shift, barcode/SKU search, rapid cart scanning, quantity/price/discount controls, customer selection, cash/UPI/card/split/credit payment, invoice posting, inventory movement, audit, reprint, return/refund, customer balance, shift close/reconciliation, reports, backup/restore and CSV/Excel export operate from the local application/database.

## External integrations

The master prompt explicitly requires GST government APIs, live payment confirmation, physical weighing-scale drivers and cloud/email/WhatsApp synchronization to remain optional boundaries unless approved credentials/providers are configured. The release therefore provides extension interfaces and never fabricates external responses.
