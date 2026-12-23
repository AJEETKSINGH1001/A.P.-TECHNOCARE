import csv
from pathlib import Path
class ReportExportService:
    def csv(self,path,rows,fieldnames=None):
        path=Path(path); rows=list(rows); fieldnames=fieldnames or (list(rows[0].keys()) if rows else [])
        with path.open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=fieldnames); w.writeheader(); w.writerows(rows)
        return path
    def xlsx(self,path,rows,sheet='Report'):
        from openpyxl import Workbook
        path=Path(path); rows=list(rows); wb=Workbook(); ws=wb.active; ws.title=sheet[:31]
        fields=list(rows[0].keys()) if rows else []
        ws.append(fields)
        for r in rows: ws.append([r.get(k) for k in fields])
        wb.save(path); return path
