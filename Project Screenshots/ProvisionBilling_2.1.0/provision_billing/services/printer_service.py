from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from config.settings import RECEIPT_DIR

class PrinterService:
    def pdf_invoice(self,sale,items,store,customer=None):
        path=RECEIPT_DIR/f'{sale.invoice_number}.pdf'; c=canvas.Canvas(str(path),pagesize=A4); w,h=A4; y=h-40
        c.setFont('Helvetica-Bold',14); c.drawString(40,y,store.get('store_name','Store')); y-=22; c.setFont('Helvetica',9)
        for k in ['address','phone','gstin']:
            if store.get(k): c.drawString(40,y,store[k]); y-=13
        c.drawString(40,y,f'Invoice: {sale.invoice_number}   {sale.sale_date:%d-%m-%Y %H:%M}'); y-=22
        if customer: c.drawString(40,y,f'Customer: {customer.name}'); y-=14
        for it in items:
            c.drawString(40,y,f'{it.product_name[:30]}  {it.quantity} x {it.unit_price}  Disc {it.discount_amount} = {it.line_total}'); y-=14
            if y<60: c.showPage(); y=h-40
        y-=8; c.drawString(40,y,f'Gross: {sale.gross_amount}  Discount: {sale.discount_amount}'); y-=14
        c.drawString(40,y,f'Taxable: {sale.taxable_amount} CGST: {sale.cgst} SGST: {sale.sgst} IGST: {sale.igst} Cess: {sale.cess}'); y-=14
        c.drawString(40,y,f'Total: INR {sale.grand_total}'); y-=24; c.drawString(40,y,store.get('receipt_footer','Thank you'))
        c.save(); return path
    def thermal_text(self,sale,items,store,width=42):
        path=RECEIPT_DIR/f'{sale.invoice_number}_{width}mm.txt'
        lines=[store.get('store_name','Store')[:width],'-'*width,f'Invoice: {sale.invoice_number}',f'Date: {sale.sale_date:%d-%m-%Y %H:%M}','-'*width]
        for i in items: lines.append(f'{i.product_name[:20]:20} {i.quantity:>6} {i.line_total:>10}')
        lines += ['-'*width,f'Total: INR {sale.grand_total}','Thank you!']; path.write_text('\n'.join(lines),encoding='utf-8'); return path
    def print_windows(self,path,printer=None):
        import os
        if os.name!='nt': raise RuntimeError('Direct Windows printing is only available on Windows')
        if printer: os.startfile(str(path),'printto',printer)
        else: os.startfile(str(path),'print')
