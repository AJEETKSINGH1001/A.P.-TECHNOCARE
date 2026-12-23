"""GST integration interfaces. These intentionally do not fabricate government responses."""
class EInvoiceService:
    def submit(self, invoice_payload):
        raise RuntimeError("E-invoice integration is disabled until an approved provider/API is configured and verified.")
class EWayBillService:
    def submit(self, payload):
        raise RuntimeError("E-way bill integration is disabled until an approved provider/API is configured and verified.")
class GSTExportService:
    def export_rows(self, rows): return rows
