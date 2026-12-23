from decimal import Decimal
from database.models import Promotion,Product,Category
from domain.calculations import money
class PromotionService:
    def apply(self,db,product,quantity,base_price,customer_id=None):
        qty=Decimal(str(quantity)); price=Decimal(str(base_price)); best=Decimal('0'); reason=None
        promos=db.query(Promotion).filter_by(active=True).all()
        for p in promos:
            if qty < Decimal(p.min_quantity): continue
            if p.promotion_type=='percent': d=money(price*qty*Decimal(p.value)/100)
            elif p.promotion_type=='fixed': d=min(money(p.value),money(price*qty))
            elif p.promotion_type=='buy_x_get_y':
                x=max(1,int(p.min_quantity)); free=(int(qty)//(x+1)); d=money(free*price)
            else: continue
            if d>best: best=d; reason=p.name
        return {'discount':best,'reason':reason}
