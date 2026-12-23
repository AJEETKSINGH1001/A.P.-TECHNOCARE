from decimal import Decimal
from database.models import Product,ProductBarcode,PriceList
class ProductService:
    def search(self,db,query='',page=1,page_size=50):
        query=query.strip(); q=db.query(Product).filter(Product.active.is_(True))
        if query:
            term=f'%{query}%'; q=q.filter((Product.name.ilike(term))|(Product.sku.ilike(term))|(Product.primary_barcode.ilike(term))|(Product.hsn_sac.ilike(term)))
        return q.order_by(Product.name).offset(max(0,page-1)*page_size).limit(page_size).all()
    def price(self,db,product,level='Retail',customer_id=None):
        q=db.query(PriceList).filter_by(product_id=product.id,level=level,active=True)
        if customer_id:
            specific=q.filter_by(customer_id=customer_id).first()
            if specific:return Decimal(specific.price)
        row=q.filter(PriceList.customer_id.is_(None)).first(); return Decimal(row.price) if row else Decimal(product.selling_price)
    def create(self,db,**data):
        p=Product(**data); db.add(p); db.flush(); db.commit(); return p
    def update(self,db,product_id,**changes):
        p=db.get(Product,product_id)
        if not p: raise ValueError('Product not found')
        for k,v in changes.items(): setattr(p,k,v)
        db.commit(); return p
