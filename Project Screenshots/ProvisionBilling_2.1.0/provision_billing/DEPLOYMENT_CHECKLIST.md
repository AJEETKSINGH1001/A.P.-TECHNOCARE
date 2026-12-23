# Windows deployment checklist

1. Windows 11 + Python 3.12+ on the development/installation machine.
2. Create `.venv`, install `requirements.txt`, run `pytest`.
3. Run `python app.py`; complete first-run configuration and replace demo credentials.
4. Configure store identity, financial year, GST settings, invoice prefix, terminal and printer.
5. Import/enter real products and verify units, tax categories and prices.
6. Run a test sale, split payment, credit sale, return, shift close and backup/restore using non-production data.
7. Have GST document rules reviewed by the responsible tax professional before production use.
8. Build with `build_windows.bat`; keep the generated executable separate from mutable application data.
9. Back up the production database on a schedule and periodically verify restores.
