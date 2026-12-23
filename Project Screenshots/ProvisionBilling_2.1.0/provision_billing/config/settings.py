from pathlib import Path
import os

APP_NAME = "Provision Billing"
BASE_DIR = Path(__file__).resolve().parents[1]
if os.name == "nt":
    DATA_DIR = Path(os.environ.get("PROGRAMDATA", Path.home())) / APP_NAME
else:
    DATA_DIR = Path.home() / ".local" / "share" / APP_NAME
DB_DIR = DATA_DIR / "data"
LOG_DIR = DATA_DIR / "logs"
BACKUP_DIR = DATA_DIR / "backups"
RECEIPT_DIR = DATA_DIR / "receipts"
for d in (DB_DIR, LOG_DIR, BACKUP_DIR, RECEIPT_DIR): d.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "provision_billing.db"

DEFAULT_SETTINGS = {
    "store_name":"Demo Provision Store", "legal_name":"Demo Provision Store",
    "address":"Demo Address", "state":"Uttar Pradesh", "state_code":"09",
    "phone":"", "email":"", "gstin":"", "business_type":"Retail",
    "invoice_prefix":"INV", "financial_year":"2026-27", "currency":"INR",
    "tax_inclusive":"1", "receipt_footer":"Thank you for shopping!",
    "theme":"dark", "negative_stock_policy":"prevent", "scanner_increment":"1",
    "terminal_id":"TERM-01", "terminal_name":"Main Counter", "upi_id":"",
    "merchant_name":"", "backup_directory":str(BACKUP_DIR), "cost_method":"weighted_average"
}
