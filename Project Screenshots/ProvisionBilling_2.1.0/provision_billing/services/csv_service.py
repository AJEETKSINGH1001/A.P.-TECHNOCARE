import csv
from decimal import Decimal, InvalidOperation
from database.models import Product,Unit,TaxCategory,ProductBarcode

class CSVService:
    REQUIRED={'sku','name','selling_price'}
    def validate(self,path,db):
        rows=list(csv.DictReader(open(path,encoding='utf-8-sig'))); errors=[]; seen_sku=set(); seen_barcode=set()
        if not rows or not self.REQUIRED.issubset(rows[0]): return rows,['Missing required columns: '+','.join(sorted(self.REQUIRED-set(rows[0] if rows else set())))]
        for i,r in enumerate(rows,2):
            try:
                if not r.get('sku'): raise ValueError('SKU required')
                if r['sku'] in seen_sku or db.query(Product).filter_by(sku=r['sku']).first(): raise ValueError('duplicate SKU')
                seen_sku.add(r['sku'])
                if r.get('barcode'):
                    if r['barcode'] in seen_barcode or db.query(ProductBarcode).filter_by(barcode=r['barcode']).first() or db.query(Product).filter_by(primary_barcode=r['barcode']).first(): raise ValueError('duplicate barcode')
                    seen_barcode.add(r['barcode'])
                for k in ('selling_price','purchase_price','mrp','opening_stock'):
                    if r.get(k): Decimal(r[k])
                if r.get('gst_rate'): 
                    if Decimal(r['gst_rate'])<0 or Decimal(r['gst_rate'])>100: raise ValueError('invalid GST rate')
            except (InvalidOperation,ValueError) as e: errors.append(f'row {i}: {e}')
        return rows,errors
    def import_products(self,db,path):
        rows,errors=self.validate(path,db)
        if errors: return {'success':0,'failed':len(rows),'errors':errors,'preview':rows}
        unit=db.query(Unit).first(); tax=db.query(TaxCategory).first();
        for r in rows:
            p=Product(sku=r['sku'],primary_barcode=r.get('barcode') or None,name=r['name'],selling_price=Decimal(r['selling_price']),mrp=Decimal(r.get('mrp') or r['selling_price']),purchase_price=Decimal(r.get('purchase_price') or 0),average_cost=Decimal(r.get('purchase_price') or 0),current_stock=Decimal(r.get('opening_stock') or 0),opening_stock=Decimal(r.get('opening_stock') or 0),unit_id=unit.id,tax_category_id=tax.id); db.add(p); db.flush()
            if p.primary_barcode: db.add(ProductBarcode(product_id=p.id,barcode=p.primary_barcode,barcode_type='primary'))
        db.commit(); return {'success':len(rows),'failed':0,'errors':[],'preview':rows}
