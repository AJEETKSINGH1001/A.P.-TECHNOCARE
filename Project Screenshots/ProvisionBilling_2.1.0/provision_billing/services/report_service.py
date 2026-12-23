from datetime import datetime, time, timedelta
from decimal import Decimal
from sqlalchemy import func
from database.models import *

class ReportService:
    def _range(self,start=None,end=None):
        start=start or datetime.combine(datetime.now().date(),time.min); end=end or datetime.now(); return start,end
    def sales(self,db,start=None,end=None,**filters):
        start,end=self._range(start,end); q=db.query(Sale).filter(Sale.sale_date>=start,Sale.sale_date<=end)
        if filters.get('customer_id'): q=q.filter(Sale.customer_id==filters['customer_id'])
        if filters.get('cashier_id'): q=q.filter(Sale.cashier_id==filters['cashier_id'])
        if filters.get('shift_id'): q=q.filter(Sale.shift_id==filters['shift_id'])
        if filters.get('terminal_id'): q=q.filter(Sale.terminal_id==filters['terminal_id'])
        if filters.get('status'): q=q.filter(Sale.status==filters['status'])
        if filters.get('invoice_number'): q=q.filter(Sale.invoice_number.contains(filters['invoice_number']))
        rows=q.order_by(Sale.sale_date.desc()).all(); return rows
    def dashboard(self,db):
        sales=self.sales(db); ids=[s.id for s in sales]; total=sum((Decimal(s.grand_total) for s in sales),Decimal('0')); discounts=sum((Decimal(s.discount_amount) for s in sales),Decimal('0'))
        low=db.query(Product).filter(Product.current_stock<=Product.reorder_level,Product.active.is_(True)).count(); out=db.query(Product).filter(Product.current_stock<=0,Product.active.is_(True)).count()
        methods={m:sum((Decimal(p.amount) for p in db.query(Payment).filter(Payment.method==m,Payment.sale_id.in_(ids) if ids else False,Payment.status=='successful').all()),Decimal('0')) for m in ['cash','upi','card','bank_transfer','credit','other']}
        outstanding=sum((Decimal(db.get(Customer,c.id).opening_balance if db.get(Customer,c.id) else 0) for c in []),Decimal('0'))
        if db.query(Customer).count(): outstanding=sum((self.customer_balance(db,c.id) for c in db.query(Customer).all()),Decimal('0'))
        return {'sales':total,'bills':len(sales),'discounts':discounts,'low_stock':low,'out_of_stock':out,'methods':methods,'outstanding_credit':outstanding}
    def customer_balance(self,db,cid):
        c=db.get(Customer,cid); opening=Decimal(c.opening_balance or 0); rows=db.query(CustomerLedger).filter_by(customer_id=cid).all(); return opening+sum((Decimal(r.debit)-Decimal(r.credit) for r in rows),Decimal('0'))
    def inventory(self,db,low_only=False,out_only=False):
        q=db.query(Product).filter(Product.active.is_(True));
        if low_only:q=q.filter(Product.current_stock<=Product.reorder_level)
        if out_only:q=q.filter(Product.current_stock<=0)
        return q.order_by(Product.name).all()
    def stock_movements(self,db,start=None,end=None,product_id=None):
        start,end=self._range(start,end); q=db.query(InventoryMovement).filter(InventoryMovement.timestamp>=start,InventoryMovement.timestamp<=end)
        if product_id:q=q.filter(InventoryMovement.product_id==product_id)
        return q.order_by(InventoryMovement.timestamp.desc()).all()
    def purchases(self,db,start=None,end=None,supplier_id=None):
        start,end=self._range(start,end); q=db.query(Purchase).filter(Purchase.purchase_date>=start,Purchase.purchase_date<=end)
        if supplier_id:q=q.filter(Purchase.supplier_id==supplier_id)
        return q.order_by(Purchase.purchase_date.desc()).all()
    def profit(self,db,start=None,end=None):
        sales=self.sales(db,start,end); revenue=sum((Decimal(s.grand_total) for s in sales),Decimal('0')); cost=Decimal('0')
        for s in sales:
            for i in db.query(SaleItem).filter_by(sale_id=s.id): cost += Decimal(i.quantity)*Decimal(db.get(Product,i.product_id).average_cost or 0)
        profit=revenue-cost; return {'sales_value':revenue,'cost_value':cost,'gross_profit':profit,'gross_margin':(profit/revenue*100 if revenue else Decimal('0')),'cost_method':'weighted_average'}
    def tax_summary(self,db,start=None,end=None):
        rows=self.sales(db,start,end); return {'taxable':sum((Decimal(s.taxable_amount) for s in rows),Decimal('0')),'cgst':sum((Decimal(s.cgst) for s in rows),Decimal('0')),'sgst':sum((Decimal(s.sgst) for s in rows),Decimal('0')),'igst':sum((Decimal(s.igst) for s in rows),Decimal('0')),'utgst':sum((Decimal(s.utgst) for s in rows),Decimal('0')),'cess':sum((Decimal(s.cess) for s in rows),Decimal('0'))}
