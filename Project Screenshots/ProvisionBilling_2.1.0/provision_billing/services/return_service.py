from decimal import Decimal
import time
from database.models import *
from services.inventory_service import InventoryService
from services.customer_service import CustomerService
from services.audit_service import audit

class ReturnService:
    def sale_return(self,db,user_id,sale_id,items,method,reason,document_type='Refund'):
        sale=db.get(Sale,sale_id)
        if not sale: raise ValueError('Sale not found')
        if not reason: raise ValueError('Return reason is required')
        inv=InventoryService(); total=Decimal('0'); number=f'RET-{sale.id}-{int(time.time()*1000)}'
        r=Refund(sale_id=sale.id,document_number=number,refund_amount=0,method=method,reason=reason,user_id=user_id); db.add(r); db.flush()
        try:
            for x in items:
                si=db.get(SaleItem,x['sale_item_id']);
                if not si or si.sale_id!=sale.id: raise ValueError('Invalid sale item')
                q=Decimal(str(x['quantity']))
                already=sum((Decimal(ri.quantity) for rr in db.query(Refund).filter_by(sale_id=sale.id).all() for ri in db.query(RefundItem).filter_by(refund_id=rr.id,sale_item_id=si.id).all()),Decimal('0'))
                if q<=0 or already+q>Decimal(si.quantity): raise ValueError('Return quantity exceeds sold quantity')
                amt=(Decimal(si.line_total)/Decimal(si.quantity))*q; total += amt
                inv.change(db,db.get(Product,si.product_id),q,'sales_return',user_id,'refund',r.id,reason)
                db.add(RefundItem(refund_id=r.id,sale_item_id=si.id,quantity=q,amount=amt))
            r.refund_amount=total
            if method=='credit_account' and sale.customer_id: CustomerService().record_payment(db,sale.customer_id,total,r.id,'Sales return credit')
            sale.status='refunded' if total>=Decimal(sale.grand_total) else 'partially refunded'
            audit(db,user_id,'refund','Sale',sale.id,new={'refund':str(total),'document':number},reason=reason); db.commit(); return r
        except Exception: db.rollback(); raise

    def credit_note(self,db,user_id,sale_id,amount,reason):
        sale=db.get(Sale,sale_id)
        if not sale: raise ValueError('Sale not found')
        number=f'CN-{sale.id}-{int(time.time()*1000)}'; audit(db,user_id,'credit_note','Sale',sale.id,new={'amount':str(amount),'document':number},reason=reason); db.commit(); return number

    def debit_note(self,db,user_id,sale_id,amount,reason):
        sale=db.get(Sale,sale_id)
        if not sale: raise ValueError('Sale not found')
        number=f'DN-{sale.id}-{int(time.time()*1000)}'; audit(db,user_id,'debit_note','Sale',sale.id,new={'amount':str(amount),'document':number},reason=reason); db.commit(); return number
