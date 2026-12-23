from decimal import Decimal
from database.models import Expense
class ExpenseService:
    def create(self,db,user_id,category,amount,payment_method,notes=''):
        if Decimal(str(amount))<=0: raise ValueError('Expense amount must be positive')
        e=Expense(user_id=user_id,category=category,amount=Decimal(str(amount)),payment_method=payment_method,notes=notes); db.add(e); db.commit(); return e
    def list(self,db,start=None,end=None):
        q=db.query(Expense)
        if start:q=q.filter(Expense.date>=start)
        if end:q=q.filter(Expense.date<=end)
        return q.order_by(Expense.date.desc()).all()
