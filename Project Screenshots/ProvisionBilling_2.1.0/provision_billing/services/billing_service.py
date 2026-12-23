from decimal import Decimal
from uuid import uuid4
from sqlalchemy.exc import IntegrityError
from database.models import *
from services.inventory_service import InventoryService
from services.payment_service import PaymentService
from services.tax_service import TaxService
from services.customer_service import CustomerService
from services.batch_service import BatchService
from services.audit_service import audit
from domain.calculations import money, line_calc

class BillingService:
    """Atomic sale posting service. UI never writes sale/inventory tables directly."""
    def __init__(self):
        self.inv=InventoryService(); self.pay=PaymentService(); self.tax=TaxService(); self.customer=CustomerService(); self.batch=BatchService()

    def next_number(self,db,doc_type,fy,prefix):
        s=db.query(DocumentSequence).filter_by(document_type=doc_type,financial_year=fy).with_for_update().first()
        if not s:
            s=DocumentSequence(document_type=doc_type,financial_year=fy,prefix=prefix,next_number=1); db.add(s); db.flush()
        n=s.next_number; s.next_number += 1
        return f'{s.prefix}-{fy}-{n:06d}'

    def quote(self, cart, store_state='', customer_state=None, bill_discount=0):
        gross=discount=taxable=cgst=sgst=igst=utgst=cess=Decimal('0')
        intra = not customer_state or customer_state.strip().lower()==store_state.strip().lower()
        for c in cart:
            p=c['product']; q=Decimal(str(c['quantity'])); price=Decimal(str(c.get('price',p.selling_price)))
            disc=Decimal(str(c.get('discount',0))); rate=Decimal(str(c.get('tax_rate',getattr(getattr(p,'tax_category',None),'rate',0))))
            tc=None
            if getattr(p,'tax_category_id',None):
                tc = c.get('tax_category')
            if not rate and c.get('tax_rate') is None: rate=Decimal('0')
            calc=line_calc(q,price,disc,rate,p.tax_inclusive)
            tax=self.tax.calculate(calc['total'],rate,p.tax_inclusive,intra,Decimal(str(c.get('cess_rate',0))))
            gross += calc['gross']; discount += calc['discount']; taxable += tax['taxable']; cgst += tax['cgst']; sgst += tax['sgst']; igst += tax['igst']; utgst += tax['utgst']; cess += tax['cess']
        bill_discount=money(bill_discount)
        taxable=max(Decimal('0'),money(taxable-bill_discount))
        # Bill discount is applied before tax and allocated at invoice level.
        rate_tax = self.tax.calculate(taxable, Decimal('0'), False, intra)
        tax_total=money(cgst+sgst+igst+utgst+cess)
        grand=money(sum((line_calc(Decimal(str(c['quantity'])),Decimal(str(c.get('price',c['product'].selling_price))),Decimal(str(c.get('discount',0))),Decimal(str(c.get('tax_rate',0))),c['product'].tax_inclusive)['total'] for c in cart),Decimal('0'))-bill_discount+ (tax_total if any(not c['product'].tax_inclusive for c in cart) else Decimal('0')))
        return {'gross':money(gross),'discount':money(discount+bill_discount),'taxable':taxable,'cgst':money(cgst),'sgst':money(sgst),'igst':money(igst),'utgst':money(utgst),'cess':money(cess),'tax':tax_total,'grand_total':grand,'intra_state':intra}

    def finalize(self,db,user_id,terminal_id,shift_id,cart,customer_id,payments,store_state,fy,prefix,notes='',bill_discount=0,transaction_uid=None):
        if not cart: raise ValueError('Cart is empty')
        transaction_uid=transaction_uid or str(uuid4())
        existing=db.query(Sale).filter_by(transaction_uid=transaction_uid).first()
        if existing:
            paid=sum((Decimal(p.amount) for p in db.query(Payment).filter_by(sale_id=existing.id,status='successful').all()),Decimal('0'))
            return existing,paid,max(Decimal('0'),Decimal(existing.grand_total)-paid)
        customer=db.get(Customer,customer_id) if customer_id else None
        customer_state=customer.state if customer else None
        quote=self.quote(cart,store_state,customer_state,bill_discount)
        normalized,paid,_,due=self.pay.validate(quote['grand_total'],payments,allow_credit=True)
        if due>0 and not customer_id: raise ValueError('Customer is required for credit/outstanding amount')
        if customer and customer.credit_limit and self.customer.balance(db,customer.id)+due > Decimal(customer.credit_limit):
            raise ValueError('Customer credit limit exceeded')
        invoice=self.next_number(db,'invoice',fy,prefix)
        sale=Sale(transaction_uid=transaction_uid,invoice_number=invoice,customer_id=customer_id,cashier_id=user_id,shift_id=shift_id,terminal_id=terminal_id,status='completed',notes=notes,document_type='Tax Invoice',place_of_supply=customer_state or store_state)
        db.add(sale); db.flush()
        try:
            for c in cart:
                p=c['product']; q=Decimal(str(c['quantity'])); price=Decimal(str(c.get('price',p.selling_price))); disc=Decimal(str(c.get('discount',0))); rate=Decimal(str(c.get('tax_rate',0))); tc=db.get(TaxCategory,p.tax_category_id) if p.tax_category_id else None; cess_rate=Decimal(tc.cess_rate if tc else c.get('cess_rate',0) or 0)
                calc=line_calc(q,price,disc,rate,p.tax_inclusive); tax=self.tax.calculate(calc['total'],rate,p.tax_inclusive,quote['intra_state'],cess_rate)
                self.inv.change(db,p,-q,'sale',user_id,'sale',sale.id,'Sale')
                if p.batch_tracking or p.expiry_tracking:
                    self.batch.allocate_for_sale(db,p.id,q,c.get('batch_method','FEFO'),c.get('batch_id'))
                db.add(SaleItem(sale_id=sale.id,product_id=p.id,sku=p.sku,product_name=p.name,quantity=q,unit=c.get('unit',str(p.unit_id)),original_price=price,unit_price=price,discount_type=c.get('discount_type','fixed') if disc else None,discount_amount=disc,discount_reason=c.get('discount_reason'),tax_rate=rate,taxable_amount=tax['taxable'],cgst=tax['cgst'],sgst=tax['sgst'],igst=tax['igst'],cess=tax['cess'],line_total=calc['total']))
            for pp in normalized:
                db.add(Payment(sale_id=sale.id,method=pp['method'],amount=pp['amount'],cashier_id=user_id,reference_number=pp.get('reference'),external_transaction_id=pp.get('external_id'),notes=pp.get('notes'),status=pp.get('status','successful'),idempotency_key=pp.get('idempotency_key') or f'{transaction_uid}-{pp["method"]}-{pp["amount"]}'))
            if due>0:
                db.add(CustomerLedger(customer_id=customer_id,entry_type='credit_sale',debit=due,credit=0,reference_type='sale',reference_id=str(sale.id),notes=invoice))
                sale.status='credit' if paid==0 else 'partially paid'
            sale.gross_amount=quote['gross']; sale.discount_amount=quote['discount']; sale.taxable_amount=quote['taxable']; sale.cgst=quote['cgst']; sale.sgst=quote['sgst']; sale.igst=quote['igst']; sale.utgst=quote['utgst']; sale.cess=quote['cess']; sale.grand_total=quote['grand_total']
            audit(db,user_id,'sale_finalize','Sale',sale.id,new={'invoice':invoice,'total':str(sale.grand_total)},terminal=str(terminal_id))
            db.commit()
        except Exception:
            db.rollback(); raise
        return sale,paid,due
