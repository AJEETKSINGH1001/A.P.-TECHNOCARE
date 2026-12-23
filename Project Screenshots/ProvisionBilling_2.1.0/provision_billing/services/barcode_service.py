from database.models import Product,ProductBarcode
class BarcodeInputService:
    def process_barcode(self,db,barcode):
        barcode=str(barcode).strip()
        if not barcode: raise ValueError('Barcode is empty')
        p=db.query(Product).filter_by(primary_barcode=barcode,active=True).first()
        if not p: p=db.query(Product).join(ProductBarcode,ProductBarcode.product_id==Product.id).filter(ProductBarcode.barcode==barcode,Product.active.is_(True)).first()
        if not p: return {'found':False,'barcode':barcode}
        return {'found':True,'product_id':p.id,'sku':p.sku,'name':p.name,'selling_price':str(p.selling_price),'stock':str(p.current_stock),'unit_id':p.unit_id,'variable_quantity':p.variable_quantity}
    def add_alias(self,db,product_id,barcode,barcode_type='alternate'):
        if db.query(ProductBarcode).filter_by(barcode=barcode).first() or db.query(Product).filter_by(primary_barcode=barcode).first(): raise ValueError('Duplicate barcode')
        row=ProductBarcode(product_id=product_id,barcode=barcode,barcode_type=barcode_type); db.add(row); db.commit(); return row
