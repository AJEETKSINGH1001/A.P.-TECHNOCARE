from decimal import Decimal
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.database import Base
from database.models import *
from services.auth_service import AuthService, hash_password
from services.barcode_service import BarcodeInputService
from services.billing_service import BillingService
from services.inventory_service import InventoryService
from services.purchase_service import PurchaseService
from services.return_service import ReturnService
from services.shift_service import ShiftService
from services.promotion_service import PromotionService
from services.product_service import ProductService
from services.customer_service import CustomerService
from services.tax_service import TaxService


def make_db():
    e=create_engine('sqlite:///:memory:',future=True)
    Base.metadata.create_all(e)
    S=sessionmaker(bind=e,expire_on_commit=False)
    return S()

def seed_basic(db):
    role=Role(name='Admin'); unit=Unit(name='piece',symbol='pcs',allows_decimal=False); tax=TaxCategory(name='GST18',rate=18); db.add_all([role,unit,tax]); db.flush()
    user=User(username='admin',password_hash=hash_password('StrongPass123'),role_id=role.id); term=Terminal(terminal_id='TERM-01',name='Counter'); db.add_all([user,term]); db.flush()
    p=Product(sku='SKU-1',primary_barcode='DEMO-BC-1',name='Demo Item',unit_id=unit.id,tax_category_id=tax.id,selling_price=100,mrp=100,purchase_price=60,average_cost=60,current_stock=50,opening_stock=50,tax_inclusive=True); db.add(p); db.flush(); db.add(ProductBarcode(product_id=p.id,barcode='ALT-1',barcode_type='alternate')); db.add(StoreSetting(key='negative_stock_policy',value='prevent')); db.commit(); return user,term,p

def test_auth_barcode_alias_and_search():
    db=make_db(); user,term,p=seed_basic(db)
    assert AuthService().login(db,'admin','StrongPass123').id==user.id
    assert BarcodeInputService().process_barcode(db,'ALT-1')['product_id']==p.id
    assert ProductService().search(db,'SKU-1')[0].id==p.id

def test_atomic_sale_split_payment_and_idempotency():
    db=make_db(); user,term,p=seed_basic(db); shift=ShiftService().open(db,user.id,term.id,500)
    uid='TX-UNIQUE-1'; cart=[{'product':p,'quantity':Decimal('2'),'price':Decimal('100'),'discount':Decimal('10'),'tax_rate':Decimal('18'),'unit':'pcs'}]
    sale,paid,due=BillingService().finalize(db,user.id,term.id,shift.id,cart,None,[{'method':'cash','amount':100},{'method':'upi','amount':90,'confirmed':True}],'Uttar Pradesh','2026-27','INV',transaction_uid=uid)
    assert paid==Decimal('190.00') and due==Decimal('0.00') and p.current_stock==48
    sale2,paid2,due2=BillingService().finalize(db,user.id,term.id,shift.id,cart,None,[{'method':'cash','amount':190}], 'Uttar Pradesh','2026-27','INV',transaction_uid=uid)
    assert sale2.id==sale.id and paid2==paid and db.query(Sale).count()==1 and db.query(InventoryMovement).filter_by(movement_type='sale').count()==1

def test_credit_limit_and_customer_ledger():
    db=make_db(); user,term,p=seed_basic(db); c=Customer(name='Credit Customer',state='Uttar Pradesh',credit_limit=1000); db.add(c); db.commit(); shift=ShiftService().open(db,user.id,term.id,0)
    sale,paid,due=BillingService().finalize(db,user.id,term.id,shift.id,[{'product':p,'quantity':Decimal(1),'price':Decimal(100),'discount':0,'tax_rate':18,'unit':'pcs'}],c.id,[{'method':'credit','amount':Decimal('100'),'confirmed':True}],'Uttar Pradesh','2026-27','INV')
    assert paid==0 and due==sale.grand_total and CustomerService().balance(db,c.id)==sale.grand_total

def test_purchase_batch_return_and_inventory_ledger():
    db=make_db(); user,term,p=seed_basic(db); supplier=Supplier(name='Supplier',state='Uttar Pradesh');db.add(supplier);db.commit()
    purchase=PurchaseService().create(db,user.id,supplier.id,[{'product_id':p.id,'quantity':10,'rate':60,'gst_rate':5,'batch':'B1','expiry':datetime.now()+timedelta(days=100)}],'PUR-001')
    assert p.current_stock==60 and db.query(Batch).filter_by(batch_number='B1').one().stock==10
    shift=ShiftService().open(db,user.id,term.id,0); sale,_,_=BillingService().finalize(db,user.id,term.id,shift.id,[{'product':p,'quantity':2,'price':100,'discount':0,'tax_rate':18,'unit':'pcs'}],None,[{'method':'cash','amount':200}],'Uttar Pradesh','2026-27','INV')
    item=db.query(SaleItem).filter_by(sale_id=sale.id).one(); before=p.current_stock; r=ReturnService().sale_return(db,user.id,sale.id,[{'sale_item_id':item.id,'quantity':1}],'cash','Customer return')
    assert r.refund_amount>0 and p.current_stock==before+1 and db.query(InventoryMovement).filter_by(reference_type='refund').count()==1

def test_tax_modes_and_promotion():
    t=TaxService(); x=t.calculate(118,18,True,True); assert x['taxable']==Decimal('100.00') and x['cgst']==Decimal('9.00') and x['sgst']==Decimal('9.00')
    y=t.calculate(100,18,False,False); assert y['igst']==Decimal('18.00') and y['total']==Decimal('118.00')
    db=make_db(); user,term,p=seed_basic(db); db.add(Promotion(name='10% off',promotion_type='percent',value=10,min_quantity=2));db.commit(); d=PromotionService().apply(db,p,2,100); assert d['discount']==Decimal('20.00')

def test_phone_scanner_pairing_and_barcode_transport():
    from integrations.phone_scanner.local_server import ScannerEndpoint
    calls=[]; ep=ScannerEndpoint(lambda b: calls.append(b) or {'found':True},port=18765); ep.start()
    import urllib.request,json
    base='http://127.0.0.1:18765';
    req=urllib.request.Request(base+'/pair',data=b'{}',method='POST',headers={'X-Scanner-Token':ep.pair_token(),'Content-Type':'application/json'}); assert json.loads(urllib.request.urlopen(req).read())['paired']
    req=urllib.request.Request(base+'/scan',data=json.dumps({'barcode':'ABC'}).encode(),method='POST',headers={'X-Scanner-Token':ep.pair_token(),'Content-Type':'application/json'}); body=json.loads(urllib.request.urlopen(req).read()); assert body['accepted'] and calls==['ABC']; ep.stop()

def test_backup_integrity_validation(tmp_path):
    import sqlite3
    from services.backup_service import BackupService
    src=tmp_path/'live.db'; conn=sqlite3.connect(src); conn.execute('create table t(x integer)');conn.execute('insert into t values(1)');conn.commit();conn.close()
    svc=BackupService(); assert svc.validate(src)
    bad=tmp_path/'bad.db'; bad.write_bytes(b'not sqlite'); assert not svc.validate(bad)
