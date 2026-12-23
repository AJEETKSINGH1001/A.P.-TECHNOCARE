from decimal import Decimal
from domain.calculations import money

VALID_METHODS={'cash','upi','card','bank_transfer','credit','other'}
VALID_STATUSES={'initiated','pending','successful','failed','cancelled','reversed'}

class PaymentService:
    def validate(self,total,payments,allow_credit=True):
        total=money(total); seen=Decimal('0.00'); normalized=[]
        for p in payments or []:
            method=str(p.get('method','')).lower().strip()
            if method not in VALID_METHODS: raise ValueError(f'Unsupported payment method: {method}')
            amount=money(p.get('amount',0))
            if amount <= 0: raise ValueError('Payment amount must be positive')
            status=p.get('status','successful')
            if status not in VALID_STATUSES: raise ValueError('Invalid payment status')
            if method=='credit' and not allow_credit: raise ValueError('Credit payment is not permitted')
            if method in {'upi','card','bank_transfer'} and status=='successful' and not p.get('confirmed', True):
                raise ValueError(f'{method.upper()} payment is not confirmed')
            if method != 'credit': seen += amount
            normalized.append({**p,'method':method,'amount':amount,'status':status})
        if seen > total: raise ValueError('Payments exceed invoice total')
        return normalized, seen, total, money(total-seen)

    def change(self,total,cash_received):
        return money(Decimal(str(cash_received))-Decimal(str(total)))
