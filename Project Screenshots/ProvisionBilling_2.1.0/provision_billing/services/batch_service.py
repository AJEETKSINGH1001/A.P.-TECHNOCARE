from decimal import Decimal
from database.models import Batch

class BatchService:
    def available(self,db,product_id):
        return db.query(Batch).filter(Batch.product_id==product_id,Batch.stock>0).all()
    def allocate_for_sale(self,db,product_id,quantity,method='FEFO',batch_id=None):
        qty=Decimal(str(quantity)); rows=self.available(db,product_id)
        if batch_id:
            rows=[x for x in rows if x.id==batch_id]
        elif method.upper()=='FEFO':
            rows.sort(key=lambda x:(x.expiry_date is None,x.expiry_date or __import__('datetime').datetime.max,x.id))
        elif method.upper()=='FIFO': rows.sort(key=lambda x:x.id)
        else: rows.sort(key=lambda x:x.id)
        allocations=[]; remaining=qty
        for b in rows:
            take=min(remaining,Decimal(b.stock));
            if take>0: allocations.append((b,take));remaining-=take
            if remaining<=0:break
        if remaining>0:raise ValueError('Insufficient batch stock')
        for b,take in allocations:b.stock-=take
        return allocations
