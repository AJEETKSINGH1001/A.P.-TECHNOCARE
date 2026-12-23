# Architecture and business decisions

## Contradictions resolved
1. The prompt asks Phase 1 only but the user requested the final end-to-end application. This deliverable integrates the specified phases while keeping extension points explicit.
2. GST/legal requirements are configurable, not guaranteed. No IRN/QR/government response is fabricated.
3. UPI selection is not treated as proof of payment; future provider integrations must supply confirmation.
4. SQLite is v1 source of truth; no fake distributed synchronization is introduced.
5. Negative stock defaults to prevention in the service layer.

## Transaction lifecycle
Barcode → ProductBarcode/SKU lookup → cart → historical price snapshot → discount → tax service/calculation → payment validation → one database transaction → sale + items + payment + ledger if credit + inventory movement + audit + sequence update → PDF receipt.

## Payment lifecycle
Cash/UPI/card/credit are payment records with status and optional reference IDs. Split payments are multiple rows. If paid < total, a customer is required and the difference becomes a customer-ledger debit. Online integrations must change payment status only after confirmation.

## Inventory lifecycle
Every change goes through InventoryService and writes before/after quantities and movement type. Sales decrement stock, purchases increment it, returns increment it, and adjustments should use explicit movement types/reasons.

## Return lifecycle
Original sale is retained. Refund references original sale and sale item quantities, validates that cumulative returned quantity does not exceed sold quantity, increases stock and records refund method/reason. GST credit/debit notes remain distinct document concepts.

## Customer credit
Customer ledger stores financial events. Balance is derived from opening balance plus debit minus credit. This preserves history and enables statements.

## Tax architecture
TaxService accepts rate, inclusive/exclusive pricing, intra/inter-state treatment and cess. Calculated components are stored on sale/sale item rows so historical invoices do not depend on current tax configuration.

## USB scanner
Keyboard-style scanners feed the dedicated barcode entry; Enter calls BarcodeInputService.process_barcode. The billing engine is source-agnostic.

## Android scanner
Reserved integration boundary: local Wi-Fi, pairing token, trusted device, authenticated barcode request, rate limit and process_barcode. It is intentionally not a mandatory dependency of the desktop app.

## Crash recovery
SQLite WAL + foreign keys + transaction-first service methods. A failed finalize rolls back the invoice, payment and inventory together. Online SQLite backup API is used for safe backups.

## Invoice numbering
DocumentSequence stores a next number per document type and financial year. Allocation is transaction-scoped and invoice_number has a unique constraint.

## Data integrity
Money uses Decimal/Numeric and deterministic half-up rounding. Sale items snapshot price/name/SKU/tax/discount. Business audit records are stored in the database, while technical logs are stored separately.
