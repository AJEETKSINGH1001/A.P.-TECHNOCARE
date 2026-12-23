from decimal import Decimal
from database.models import InventoryMovement, Product

class InventoryService:
    def change(self, db, product: Product, delta, movement_type, user_id,
               reference_type=None, reference_id=None, reason='', allow_negative=False):
        delta=Decimal(str(delta)); before=Decimal(str(product.current_stock)); after=before+delta
        policy='prevent'
        from database.models import StoreSetting
        s=db.query(StoreSetting).filter_by(key='negative_stock_policy').first()
        if s: policy=s.value
        if after < 0 and not (allow_negative or policy=='allow'):
            raise ValueError(f'Insufficient stock for {product.name}. Available: {before}')
        product.current_stock=after
        db.add(InventoryMovement(product_id=product.id,quantity=delta,before_quantity=before,
            after_quantity=after,movement_type=movement_type,user_id=user_id,
            reference_type=reference_type,reference_id=str(reference_id) if reference_id is not None else None,reason=reason))
        return after
