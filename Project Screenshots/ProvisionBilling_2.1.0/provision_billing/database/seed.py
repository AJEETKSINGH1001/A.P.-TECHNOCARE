from decimal import Decimal
from database.database import SessionLocal, init_db
from database.models import *
from services.auth_service import hash_password
from config.settings import DEFAULT_SETTINGS

def seed():
    init_db(); db=SessionLocal()
    try:
        if db.query(Role).count(): return
        perms=["sell","refund","apply_discount","change_price","view_cost","create_customer","create_product","modify_stock","close_shift","view_reports","restore_database","configure_gst","configure_store","manage_users","manage_purchases","manage_suppliers"]
        pmap={}
        for p in perms: pmap[p]=Permission(code=p,description=p.replace('_',' ').title()); db.add(pmap[p])
        admin=Role(name="Admin",description="Full access"); manager=Role(name="Manager"); cashier=Role(name="Cashier"); db.add_all([admin,manager,cashier]); db.flush()
        for p in pmap.values(): db.add(RolePermission(role_id=admin.id,permission_id=p.id))
        for p in ["sell","refund","apply_discount","create_customer","view_reports","manage_purchases","manage_suppliers"]: db.add(RolePermission(role_id=manager.id,permission_id=pmap[p].id))
        for p in ["sell","create_customer"]: db.add(RolePermission(role_id=cashier.id,permission_id=pmap[p].id))
        pw=hash_password("admin123"); db.add(User(username="admin",password_hash=pw,role_id=admin.id))
        units=[("piece","pcs",False),("kg","kg",True),("litre","L",True),("pack","pack",False),("box","box",False),("dozen","doz",True),("gram","g",True),("ml","ml",True)]
        for n,s,d in units: db.add(Unit(name=n,symbol=s,allows_decimal=d))
        for n in ["Grocery","Beverages","Snacks","Personal Care","Household"]: db.add(Category(name=n))
        for n in ["Demo Brand A","Demo Brand B","Demo Brand C"]: db.add(Brand(name=n))
        for n,r,e,z in [("Exempt",0,True,False),("GST 5%",5,False,False),("GST 12%",12,False,False),("GST 18%",18,False,False),("GST 28%",28,False,False),("Zero Rated",0,False,True)]: db.add(TaxCategory(name=n,rate=r,exempt=e,zero_rated=z))
        db.flush(); cats=db.query(Category).all(); brands=db.query(Brand).all(); units_db={u.name:u for u in db.query(Unit).all()}; taxes=db.query(TaxCategory).all(); supp=Supplier(name="Demo Supplier",phone="",state="Uttar Pradesh"); db.add(supp); db.flush()
        samples=[("DEMO-001","890000000001","Tata Salt Demo","kg",28,18), ("DEMO-002","890000000002","Demo Rice 5kg","pack",120,5),("DEMO-003","890000000003","Demo Sugar","kg",50,5),("DEMO-004","890000000004","Demo Tea","pack",180,12),("DEMO-005","890000000005","Demo Biscuit","pack",30,18),("DEMO-006","890000000006","Demo Soap","piece",35,18),("DEMO-007","890000000007","Demo Shampoo","piece",90,18),("DEMO-008","890000000008","Demo Oil","litre",150,5),("DEMO-009","890000000009","Demo Flour","kg",55,5),("DEMO-010","890000000010","Demo Lentil","kg",110,5),("DEMO-011","890000000011","Demo Noodles","pack",40,12),("DEMO-012","890000000012","Demo Juice","litre",80,12),("DEMO-013","890000000013","Demo Detergent","kg",120,18),("DEMO-014","890000000014","Demo Toothpaste","piece",65,18),("DEMO-015","890000000015","Demo Spices","pack",45,5),("DEMO-016","890000000016","Demo Bottle","piece",25,18),("DEMO-017","890000000017","Demo Pouch","pouch",20,5),("DEMO-018","890000000018","Demo Carton","carton",500,12),("DEMO-019","890000000019","Demo Weight Product","kg",200,5),("DEMO-020","DEMO-NOBAR-020","Demo Non Barcode","piece",15,0)]
        for i,(sku,bc,name,unit,price,rate) in enumerate(samples):
            u=units_db[unit] if unit in units_db else units_db["piece"]; tc=next(t for t in taxes if t.rate==Decimal(str(rate)))
            p=Product(sku=sku,primary_barcode=bc if not bc.startswith("DEMO-NOBAR") else None,name=name,short_name=name[:40],category_id=cats[i%len(cats)].id,brand_id=brands[i%len(brands)].id,hsn_sac="DEMO-HSN",unit_id=u.id,purchase_price=Decimal(str(price*.75)),average_cost=Decimal(str(price*.75)),last_purchase_cost=Decimal(str(price*.75)),selling_price=Decimal(str(price)),mrp=Decimal(str(price)),tax_category_id=tc.id,tax_inclusive=True,reorder_level=5,reorder_quantity=20,current_stock=50,opening_stock=50,supplier_id=supp.id,variable_quantity=(unit in ["kg","litre","gram","ml"])); db.add(p); db.flush();
            if bc and not bc.startswith("DEMO-NOBAR"): db.add(ProductBarcode(product_id=p.id,barcode=bc,barcode_type="primary"))
            db.add(InventoryMovement(product_id=p.id,quantity=Decimal(50),before_quantity=Decimal(0),after_quantity=Decimal(50),movement_type="opening_stock",reason="Demo seed"))
        term=Terminal(terminal_id="TERM-01",name="Main Counter"); db.add(term)
        for k,v in DEFAULT_SETTINGS.items(): db.add(StoreSetting(key=k,value=v))
        for dt in ["invoice","credit_note","debit_note","purchase","return"]: db.add(DocumentSequence(document_type=dt,financial_year=DEFAULT_SETTINGS["financial_year"],prefix=DEFAULT_SETTINGS["invoice_prefix"] if dt=="invoice" else dt.upper(),next_number=1))
        db.commit()
    finally: db.close()
