from decimal import Decimal
from database.models import *
from services.inventory_service import InventoryService
from services.audit_service import audit

class PurchaseService:
    def create(self,db,user_id,supplier_id,items,document_number,invoice_number=None,invoice_date=None,payment_status='unpaid',notes=''):
        if not items: raise ValueError('Purchase requires items')
        supplier=db.get(Supplier,supplier_id)
        if not supplier: raise ValueError('Supplier not found')
        p=Purchase(document_number=document_number,supplier_id=supplier_id,user_id=user_id,invoice_number=invoice_number,invoice_date=invoice_date,payment_status=payment_status,notes=notes)
        db.add(p); db.flush(); total=taxable=gst=Decimal('0'); inv=InventoryService()
        try:
            for x in items:
                prod=db.get(Product,x['product_id']);
                if not prod: raise ValueError('Product not found')
                q=Decimal(str(x['quantity'])); rate=Decimal(str(x['rate'])); disc=Decimal(str(x.get('discount',0))); val=q*rate-disc; tax=val*Decimal(str(x.get('gst_rate',0)))/100; total+=val+tax; taxable+=val; gst+=tax
                db.add(PurchaseItem(purchase_id=p.id,product_id=prod.id,quantity=q,unit=x.get('unit','pcs'),purchase_rate=rate,discount_amount=disc,taxable_value=val,gst=tax,total=val+tax,batch=x.get('batch'),expiry=x.get('expiry')))
                factor=Decimal(prod.conversion_factor or 1); inv.change(db,prod,q*factor,'purchase',user_id,'purchase',p.id,'Purchase')
                prod.last_purchase_cost=rate; before=Decimal(prod.current_stock)-q*factor; old_avg=Decimal(prod.average_cost or 0); prod.average_cost=((old_avg*before)+(rate*q))/(before+q) if before+q else rate
                if x.get('batch'):
                    b=db.query(Batch).filter_by(product_id=prod.id,batch_number=x['batch']).first()
                    if not b: b=Batch(product_id=prod.id,batch_number=x['batch'],cost=rate,stock=q*factor,expiry_date=x.get('expiry')); db.add(b)
                    else: b.stock += q*factor
            p.total=total; p.taxable_amount=taxable; p.gst=gst; audit(db,user_id,'purchase_create','Purchase',p.id,new={'document':document_number,'total':str(total)}); db.commit(); return p
        except Exception: db.rollback(); raise
    def purchase_return(self,db,user_id,purchase_id,items,reason):
        purchase=db.get(Purchase,purchase_id)
        if not purchase: raise ValueError('Purchase not found')
        inv=InventoryService(); total=Decimal('0')
        for x in items:
            prod=db.get(Product,x['product_id']); q=Decimal(str(x['quantity'])); inv.change(db,prod,-q*Decimal(prod.conversion_factor or 1),'purchase_return',user_id,'purchase_return',purchase.id,reason); total += q*Decimal(str(x.get('rate',prod.last_purchase_cost)))
        audit(db,user_id,'purchase_return','Purchase',purchase.id,reason=reason); db.commit(); return total
