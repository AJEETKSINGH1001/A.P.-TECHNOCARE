from decimal import Decimal
from datetime import datetime
from database.models import Shift,Terminal,Sale,Payment,Refund,CashMovement

class ShiftService:
    def open(self,db,user_id,terminal_id,opening_cash):
        if db.query(Shift).filter_by(cashier_id=user_id,status='open').first(): raise ValueError('Cashier already has an open shift')
        if not db.get(Terminal,terminal_id): raise ValueError('Terminal not found')
        s=Shift(cashier_id=user_id,terminal_id=terminal_id,opening_cash=Decimal(str(opening_cash))); db.add(s); db.commit(); return s
    def close(self,db,shift_id,counted):
        s=db.get(Shift,shift_id)
        if not s or s.status!='open': raise ValueError('Shift is not open')
        cash=Decimal(s.opening_cash)
        sales=db.query(Sale).filter(Sale.shift_id==shift_id).all(); ids=[x.id for x in sales]
        cash += sum((Decimal(p.amount) for p in db.query(Payment).filter(Payment.sale_id.in_(ids) if ids else False,Payment.method=='cash',Payment.status=='successful').all()),Decimal('0'))
        cash -= sum((Decimal(r.refund_amount) for r in db.query(Refund).filter(Refund.sale_id.in_(ids) if ids else False,Refund.method=='cash').all()),Decimal('0'))
        payouts=sum((Decimal(m.amount) for m in db.query(CashMovement).filter_by(shift_id=shift_id,movement_type='payout').all()),Decimal('0'))
        deposits=sum((Decimal(m.amount) for m in db.query(CashMovement).filter_by(shift_id=shift_id,movement_type='deposit').all()),Decimal('0'))
        cash += deposits-payouts
        s.expected_cash=cash; s.counted_cash=Decimal(str(counted)); s.variance=s.counted_cash-cash; s.closed_at=datetime.now(); s.status='closed'; db.commit(); return s
    def cash_movement(self,db,shift_id,user_id,amount,movement_type,reason,approved_by=None):
        if movement_type not in {'payout','deposit','adjustment'}: raise ValueError('Invalid cash movement type')
        if not reason: raise ValueError('Reason is required')
        m=CashMovement(shift_id=shift_id,amount=Decimal(str(amount)),movement_type=movement_type,reason=reason,user_id=user_id,approved_by=approved_by); db.add(m); db.commit(); return m
