from decimal import Decimal
from database.models import Customer, CustomerLedger

class CustomerService:
    def balance(self,db,customer_id):
        c=db.get(Customer,customer_id)
        opening=Decimal(c.opening_balance if c else 0)
        rows=db.query(CustomerLedger).filter_by(customer_id=customer_id).all()
        return opening + sum((Decimal(r.debit)-Decimal(r.credit) for r in rows),Decimal('0'))
    def record_payment(self,db,customer_id,amount,reference_id=None,notes=''):
        amount=Decimal(str(amount));
        if amount<=0: raise ValueError('Payment must be positive')
        entry=CustomerLedger(customer_id=customer_id,entry_type='payment_received',debit=0,credit=amount,reference_type='payment',reference_id=str(reference_id) if reference_id else None,notes=notes)
        db.add(entry); return entry
    def record_advance(self,db,customer_id,amount,reference_id=None,notes=''):
        return self.record_payment(db,customer_id,amount,reference_id,notes)
    def statement(self,db,customer_id):
        c=db.get(Customer,customer_id)
        rows=db.query(CustomerLedger).filter_by(customer_id=customer_id).order_by(CustomerLedger.timestamp,CustomerLedger.id).all()
        bal=Decimal(c.opening_balance if c else 0); out=[]
        for r in rows:
            bal += Decimal(r.debit)-Decimal(r.credit); out.append({'timestamp':r.timestamp,'type':r.entry_type,'debit':Decimal(r.debit),'credit':Decimal(r.credit),'balance':bal,'reference':r.reference_id,'notes':r.notes})
        return out
