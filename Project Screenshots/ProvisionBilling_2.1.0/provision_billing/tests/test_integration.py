from decimal import Decimal
from database.models import Product,Unit,TaxCategory,Role,User,Terminal,Shift
from services.inventory_service import InventoryService
from services.billing_service import BillingService
def setup(db):
    u=Unit(name='piece',symbol='pcs',allows_decimal=False);t=TaxCategory(name='GST',rate=0);r=Role(name='Admin');db.add_all([u,t,r]);db.flush();p=Product(sku='T',name='Test',unit_id=u.id,tax_category_id=t.id,selling_price=100,mrp=100,current_stock=10,opening_stock=10,average_cost=50);db.add(p);user=User(username='u',password_hash='x',role_id=r.id);term=Terminal(terminal_id='T1',name='T1');db.add_all([user,term]);db.flush();return p,user,term
def test_sale_deducts_stock(db):
    p,u,t=setup(db); s=Shift(cashier_id=u.id,terminal_id=t.id,opening_cash=0);db.add(s);db.commit();sale,paid,due=BillingService().finalize(db,u.id,t.id,s.id,[{'product':p,'quantity':Decimal(2),'price':Decimal(100),'discount':Decimal(0),'tax_rate':Decimal(0),'unit':'pcs'}],None,[{'method':'cash','amount':200}], '', '2026-27','INV'); assert p.current_stock==8; assert sale.grand_total==200
