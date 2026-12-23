import json, uuid
from decimal import Decimal
from pathlib import Path
import customtkinter as ctk
from tkinter import messagebox, filedialog, ttk
from database.database import SessionLocal
from database.models import *
from services.auth_service import AuthService
from services.barcode_service import BarcodeInputService
from services.billing_service import BillingService
from services.customer_service import CustomerService
from services.expense_service import ExpenseService
from services.inventory_service import InventoryService
from services.printer_service import PrinterService
from services.purchase_service import PurchaseService
from services.report_export_service import ReportExportService
from services.report_service import ReportService
from services.return_service import ReturnService
from services.settings_service import SettingsService
from services.shift_service import ShiftService
from config.settings import DEFAULT_SETTINGS

class App(ctk.CTk):
    def __init__(self):
        super().__init__(); self.title('Provision Billing — Offline Retail POS'); self.geometry('1450x850'); self.minsize(1180,720)
        self.db=SessionLocal(); self.current_user=None; self.cart=[]; self.customer_id=None; self.shift=None; self.payments=[]
        self.protocol('WM_DELETE_WINDOW',self.close); self.show_login()
    def clear(self):
        for w in self.winfo_children(): w.destroy()
    def show_login(self):
        self.clear(); f=ctk.CTkFrame(self); f.pack(expand=True,padx=30,pady=30)
        ctk.CTkLabel(f,text='PROVISION BILLING',font=ctk.CTkFont(size=30,weight='bold')).pack(pady=(35,8)); ctk.CTkLabel(f,text='Offline Indian Retail POS',text_color='gray').pack(pady=(0,25))
        self.user=ctk.CTkEntry(f,placeholder_text='Username',width=360); self.user.pack(pady=8); self.pw=ctk.CTkEntry(f,placeholder_text='Password',show='•',width=360); self.pw.pack(pady=8); self.pw.bind('<Return>',lambda e:self.login())
        ctk.CTkButton(f,text='Login',command=self.login,width=360,height=45).pack(pady=18); ctk.CTkLabel(f,text='Demo first-run account: admin / admin123',text_color='gray').pack(pady=8)
    def login(self):
        try: self.current_user=AuthService().login(self.db,self.user.get().strip(),self.pw.get()); self.build_shell()
        except Exception as e: messagebox.showerror('Login failed',str(e))
    def build_shell(self):
        self.clear(); self.sidebar=ctk.CTkFrame(self,width=220); self.sidebar.pack(side='left',fill='y'); ctk.CTkLabel(self.sidebar,text='PROVISION\nBILLING',font=ctk.CTkFont(size=22,weight='bold')).pack(pady=25)
        items=[('Dashboard',self.dashboard),('POS Billing',self.billing),('Products',self.products),('Purchases',self.purchases),('Purchase Returns',self.purchase_returns),('Customers',self.customers),('Suppliers',self.suppliers),('Inventory',self.inventory),('Batches / Expiry',self.batches),('Prices / Promotions',self.pricing),('Sales History',self.sales_history),('Returns / Refunds',self.returns),('Reports',self.reports),('Shifts / Z Report',self.shifts),('Expenses / Cash',self.expenses),('Backup / Restore',self.backup),('Settings',self.settings),('Users / Permissions',self.users),('Tax / GST Setup',self.tax_setup),('Scanner / UPI',self.scanner_setup),('Import / Export',self.import_export),('Audit Log',self.audit),('Logout',self.logout)]
        for name,fn in items: ctk.CTkButton(self.sidebar,text=name,command=fn,fg_color='transparent',anchor='w').pack(fill='x',padx=12,pady=2)
        self.main=ctk.CTkFrame(self); self.main.pack(side='left',fill='both',expand=True,padx=12,pady=12); self.dashboard()
        self.bind_all('<F2>',lambda e:self.products()); self.bind_all('<F4>',lambda e:self.barcode.focus_set() if hasattr(self,'barcode') else None); self.bind_all('<F6>',lambda e:self.pay()); self.bind_all('<F7>',lambda e:self.choose_customer()); self.bind_all('<F8>',lambda e:self.clear_cart()); self.bind_all('<F9>',lambda e:self.save_sale()); self.bind_all('<F10>',lambda e:self.hold_bill()); self.bind_all('<F11>',lambda e:self.resume_bill())
    def logout(self):
        try: AuthService().logout(self.db,self.current_user)
        except Exception: pass
        self.current_user=None; self.cart=[]; self.show_login()
    def titlebar(self,title,subtitle=''):
        for w in self.main.winfo_children(): w.destroy()
        ctk.CTkLabel(self.main,text=title,font=ctk.CTkFont(size=25,weight='bold')).pack(anchor='w',padx=18,pady=(14,2));
        if subtitle: ctk.CTkLabel(self.main,text=subtitle,text_color='gray').pack(anchor='w',padx=18,pady=(0,10))
    def dashboard(self):
        self.titlebar('Dashboard','Live local metrics — no internet required'); d=ReportService().dashboard(self.db); grid=ctk.CTkFrame(self.main); grid.pack(fill='x',padx=15,pady=15)
        cards=[("Today's Sales",f"₹{d['sales']:,.2f}"),("Bills",d['bills']),("Gross Discounts",f"₹{d['discounts']:,.2f}"),("Low Stock",d['low_stock']),("Out of Stock",d['out_of_stock']),("Credit Outstanding",f"₹{d['outstanding_credit']:,.2f}")]
        for i,(a,b) in enumerate(cards):
            card=ctk.CTkFrame(grid); card.grid(row=0,column=i,padx=5,sticky='nsew'); ctk.CTkLabel(card,text=a,text_color='gray').pack(padx=22,pady=(16,3)); ctk.CTkLabel(card,text=str(b),font=ctk.CTkFont(size=20,weight='bold')).pack(padx=22,pady=(0,16))
        methods=ctk.CTkFrame(self.main); methods.pack(fill='x',padx=15,pady=8); ctk.CTkLabel(methods,text='Payment method totals today',font=ctk.CTkFont(size=16,weight='bold')).pack(anchor='w',padx=15,pady=10)
        ctk.CTkLabel(methods,text='   '.join(f'{k.upper()}: ₹{v:,.2f}' for k,v in d['methods'].items())).pack(anchor='w',padx=15,pady=(0,15))
    def billing(self):
        self.titlebar('POS Billing','F4 barcode • F6 payment • F7 customer • F9 save • F10 hold • F11 resume')
        top=ctk.CTkFrame(self.main); top.pack(fill='x',padx=10,pady=5); self.barcode=ctk.CTkEntry(top,placeholder_text='Scan / type barcode or SKU and press Enter',height=44,font=ctk.CTkFont(size=17)); self.barcode.pack(side='left',fill='x',expand=True,padx=5); self.barcode.bind('<Return>',self.scan); ctk.CTkButton(top,text='Add',command=self.scan,width=80).pack(side='left',padx=5); ctk.CTkButton(top,text='Search',command=self.product_search_dialog,width=90).pack(side='left',padx=5)
        body=ctk.CTkFrame(self.main); body.pack(fill='both',expand=True,padx=10,pady=7); self.cartbox=ttk.Treeview(body,columns=('product','sku','qty','unit','rate','disc','tax','total'),show='headings');
        for col,w in [('product',250),('sku',120),('qty',70),('unit',70),('rate',90),('disc',90),('tax',90),('total',110)]: self.cartbox.heading(col,text=col.title()); self.cartbox.column(col,width=w)
        self.cartbox.pack(fill='both',expand=True,padx=5,pady=5); self.cartbox.bind('<Double-1>',self.edit_cart_line)
        foot=ctk.CTkFrame(self.main); foot.pack(fill='x',padx=10,pady=6); self.summary=ctk.CTkLabel(foot,text='Total: ₹0.00',font=ctk.CTkFont(size=24,weight='bold')); self.summary.pack(side='right',padx=15)
        for text,fn in [('Customer',self.choose_customer),('Discount',self.bill_discount_dialog),('Hold',self.hold_bill),('Resume',self.resume_bill),('Clear',self.clear_cart)]: ctk.CTkButton(foot,text=text,command=fn).pack(side='left',padx=4)
        ctk.CTkButton(foot,text='PAYMENT / SAVE',command=self.pay,height=40).pack(side='right',padx=5); self.refresh_cart(); self.barcode.focus_set()
    def scan(self,event=None):
        value=self.barcode.get().strip(); self.barcode.delete(0,'end')
        if not value:return
        result=BarcodeInputService().process_barcode(self.db,value)
        if not result.get('found'):
            bysku=self.db.query(Product).filter_by(sku=value,active=True).first()
            if bysku: p=bysku
            else:
                if messagebox.askyesno('Product not found',f'No product for {value}. Add product now?'): self.add_product_dialog(prefill=value)
                return
        else:p=self.db.get(Product,result['product_id'])
        for c in self.cart:
            if c['product'].id==p.id: c['quantity']+=Decimal('1'); break
        else:
            tc=self.db.get(TaxCategory,p.tax_category_id) if p.tax_category_id else None; unit=self.db.get(Unit,p.unit_id)
            self.cart.append({'product':p,'quantity':Decimal('1'),'price':Decimal(p.selling_price),'discount':Decimal('0'),'tax_rate':Decimal(tc.rate if tc else 0),'cess_rate':Decimal(tc.cess_rate if tc else 0),'unit':unit.symbol if unit else ''})
        self.refresh_cart()
    def refresh_cart(self):
        if not hasattr(self,'cartbox'):return
        for x in self.cartbox.get_children():self.cartbox.delete(x)
        total=Decimal('0')
        for i,c in enumerate(self.cart):
            p=c['product']; q=c['quantity']; line=q*c['price']-c['discount']; total+=line; self.cartbox.insert('', 'end', iid=str(i),values=(p.name,p.sku,str(q),c['unit'],f'{c["price"]:.2f}',f'{c["discount"]:.2f}',f'{c["tax_rate"]:.2f}%',f'{line:.2f}'))
        self.summary.configure(text=f'Total: ₹{total:.2f}')
    def edit_cart_line(self,event=None):
        sel=self.cartbox.selection();
        if not sel:return
        idx=int(sel[0]); c=self.cart[idx]; w=ctk.CTkToplevel(self);w.title('Edit line');w.geometry('400x330')
        q=ctk.CTkEntry(w,placeholder_text='Quantity');q.insert(0,str(c['quantity']));q.pack(pady=10); price=ctk.CTkEntry(w,placeholder_text='Unit price');price.insert(0,str(c['price']));price.pack(pady=10);disc=ctk.CTkEntry(w,placeholder_text='Discount amount');disc.insert(0,str(c['discount']));disc.pack(pady=10)
        def save():
            try:
                if not AuthService().has(self.db,self.current_user,'change_price') and Decimal(price.get())!=c['price']: raise PermissionError('Price change permission required')
                if Decimal(disc.get()) and not AuthService().has(self.db,self.current_user,'apply_discount'): raise PermissionError('Discount permission required')
                c['quantity']=Decimal(q.get()); c['price']=Decimal(price.get()); c['discount']=Decimal(disc.get()); self.refresh_cart(); w.destroy()
            except Exception as e:messagebox.showerror('Invalid line',str(e))
        ctk.CTkButton(w,text='Save',command=save).pack(pady=15)
    def bill_discount_dialog(self): messagebox.showinfo('Discounts','Item discounts are edited by double-clicking a cart line. Promotions and customer/category rules are handled by PromotionService.')
    def pay(self):
        if not self.cart:return
        settings=SettingsService().get_all(self.db); customer=self.db.get(Customer,self.customer_id) if self.customer_id else None; q=BillingService().quote(self.cart,settings.get('state',''),customer.state if customer else None)
        w=ctk.CTkToplevel(self);w.title('Payment');w.geometry('620x560');ctk.CTkLabel(w,text=f'Amount Due ₹{q["grand_total"]:.2f}',font=ctk.CTkFont(size=24,weight='bold')).pack(pady=18)
        rows=[]
        for method in ['cash','upi','card','bank_transfer','credit','other']:
            fr=ctk.CTkFrame(w);fr.pack(fill='x',padx=25,pady=4);ctk.CTkLabel(fr,text=method.upper(),width=130,anchor='w').pack(side='left'); e=ctk.CTkEntry(fr,placeholder_text='0.00'); e.pack(side='left',fill='x',expand=True); rows.append((method,e))
        cashref=ctk.CTkEntry(w,placeholder_text='Cash received (optional for change)');cashref.pack(fill='x',padx=25,pady=10)
        def confirm():
            try:
                pays=[]
                for method,e in rows:
                    a=Decimal(e.get() or '0')
                    if a: pays.append({'method':method,'amount':a,'confirmed':True})
                if not pays:raise ValueError('Enter at least one payment amount')
                self.payments=pays; self.save_sale(cash_received=Decimal(cashref.get() or '0')); w.destroy()
            except Exception as ex:messagebox.showerror('Payment error',str(ex))
        ctk.CTkButton(w,text='CONFIRM PAYMENT + SAVE',command=confirm,height=45).pack(pady=15)
    def save_sale(self,cash_received=None):
        if not self.cart:return
        if not self.shift:
            self.shift=self.db.query(Shift).filter_by(cashier_id=self.current_user.id,status='open').first()
        if not self.shift: messagebox.showwarning('Shift required','Open a shift before completing a sale.'); return
        try:
            settings=SettingsService().get_all(self.db); term=self.db.query(Terminal).filter_by(terminal_id=settings.get('terminal_id','TERM-01')).first(); sale,paid,due=BillingService().finalize(self.db,self.current_user.id,term.id,self.shift.id,self.cart,self.customer_id,self.payments,settings.get('state',''),settings.get('financial_year','2026-27'),settings.get('invoice_prefix','INV'))
            items=self.db.query(SaleItem).filter_by(sale_id=sale.id).all(); path=PrinterService().pdf_invoice(sale,items,settings,self.db.get(Customer,sale.customer_id) if sale.customer_id else None); change=BillingService().pay.change(sale.grand_total,cash_received) if cash_received else Decimal('0'); messagebox.showinfo('Sale completed',f'{sale.invoice_number}\nTotal ₹{sale.grand_total}\nPaid ₹{paid}\nDue ₹{due}\nChange ₹{max(Decimal(0),change)}\nPDF: {path}'); self.payments=[]; self.clear_cart()
        except Exception as e:self.db.rollback();messagebox.showerror('Sale failed',str(e))
    def clear_cart(self): self.cart=[];self.customer_id=None;self.payments=[];self.refresh_cart()
    def hold_bill(self):
        if not self.cart:return
        h=HeldBill(hold_number=f'H-{uuid.uuid4().hex[:8].upper()}',cashier_id=self.current_user.id,customer_id=self.customer_id,payload=json.dumps([{'product_id':c['product'].id,'quantity':str(c['quantity']),'price':str(c['price']),'discount':str(c['discount']),'tax_rate':str(c['tax_rate']),'cess_rate':str(c.get('cess_rate',0)),'unit':c['unit']} for c in self.cart])); self.db.add(h); self.db.commit(); self.clear_cart(); messagebox.showinfo('Bill held',h.hold_number)
    def resume_bill(self):
        h=self.db.query(HeldBill).filter_by(cashier_id=self.current_user.id).order_by(HeldBill.timestamp.desc()).first()
        if not h: messagebox.showinfo('Held bills','No held bills found.');return
        self.cart=[];self.customer_id=h.customer_id
        for x in json.loads(h.payload): self.cart.append({'product':self.db.get(Product,x['product_id']),'quantity':Decimal(x['quantity']),'price':Decimal(x['price']),'discount':Decimal(x['discount']),'tax_rate':Decimal(x['tax_rate']),'cess_rate':Decimal(x.get('cess_rate',0)),'unit':x['unit']})
        self.db.delete(h);self.db.commit();self.billing()
    def choose_customer(self):
        w=ctk.CTkToplevel(self);w.title('Customer');w.geometry('650x500'); q=ctk.CTkEntry(w,placeholder_text='Name / phone / GSTIN');q.pack(fill='x',padx=20,pady=12); out=ttk.Treeview(w,columns=('id','name','phone','balance'),show='headings');
        for c in ['id','name','phone','balance']:out.heading(c,text=c.title());out.column(c,width=130)
        out.pack(fill='both',expand=True,padx=20,pady=8)
        def search():
            for x in out.get_children():out.delete(x)
            term=q.get(); cs=self.db.query(Customer).filter((Customer.name.contains(term))|(Customer.phone.contains(term))|(Customer.gstin.contains(term))).limit(50).all()
            for c in cs:out.insert('', 'end',iid=str(c.id),values=(c.id,c.name,c.phone or '',f'{CustomerService().balance(self.db,c.id):.2f}'))
        def select():
            sel=out.selection();
            if sel:self.customer_id=int(sel[0]);w.destroy();self.billing()
        ctk.CTkButton(w,text='Search',command=search).pack(side='left',padx=20,pady=10);ctk.CTkButton(w,text='Select',command=select).pack(side='right',padx=20,pady=10); search()
    def product_search_dialog(self):
        w=ctk.CTkToplevel(self);w.title('Product Search');w.geometry('800x600');e=ctk.CTkEntry(w,placeholder_text='Name / SKU / barcode / HSN');e.pack(fill='x',padx=20,pady=12);out=ttk.Treeview(w,columns=('id','sku','name','stock','price'),show='headings');
        for c in ['id','sku','name','stock','price']:out.heading(c,text=c.title());out.column(c,width=130)
        out.pack(fill='both',expand=True,padx=20,pady=8)
        def load():
            for x in out.get_children():out.delete(x)
            from services.product_service import ProductService
            for p in ProductService().search(self.db,e.get()):out.insert('', 'end',iid=str(p.id),values=(p.id,p.sku,p.name,str(p.current_stock),str(p.selling_price)))
        def add():
            sel=out.selection();
            if not sel:return
            p=self.db.get(Product,int(sel[0])); tc=self.db.get(TaxCategory,p.tax_category_id) if p.tax_category_id else None; u=self.db.get(Unit,p.unit_id); self.cart.append({'product':p,'quantity':Decimal(1),'price':Decimal(p.selling_price),'discount':Decimal(0),'tax_rate':Decimal(tc.rate if tc else 0),'cess_rate':Decimal(tc.cess_rate if tc else 0),'unit':u.symbol if u else ''});w.destroy();self.billing()
        ctk.CTkButton(w,text='Search',command=load).pack(side='left',padx=20);ctk.CTkButton(w,text='Add Selected',command=add).pack(side='right',padx=20);e.bind('<KeyRelease>',lambda e:load());load()
    def products(self):
        self.titlebar('Product Master','Full product master: pricing, GST, units, stock controls, supplier, batch/expiry and alternate barcodes')
        bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=10)
        q=ctk.CTkEntry(bar,placeholder_text='SKU / barcode / name / HSN');q.pack(side='left',fill='x',expand=True,padx=5,pady=8)
        out=ttk.Treeview(self.main,columns=('id','sku','barcode','name','category','brand','stock','price','gst','unit','flags'),show='headings')
        for c,w in [('id',55),('sku',100),('barcode',120),('name',190),('category',110),('brand',100),('stock',80),('price',90),('gst',70),('unit',60),('flags',150)]:out.heading(c,text=c.title());out.column(c,width=w)
        out.pack(fill='both',expand=True,padx=10,pady=8)
        def load():
            for x in out.get_children():out.delete(x)
            from services.product_service import ProductService
            for p in ProductService().search(self.db,q.get()):
                cat=self.db.get(Category,p.category_id) if p.category_id else None; brand=self.db.get(Brand,p.brand_id) if p.brand_id else None; u=self.db.get(Unit,p.unit_id)
                tc=self.db.get(TaxCategory,p.tax_category_id) if p.tax_category_id else None
                flags=[]
                if p.batch_tracking:flags.append('BATCH')
                if p.expiry_tracking:flags.append('EXP')
                if p.variable_quantity:flags.append('WEIGHT')
                if p.tax_inclusive:flags.append('INCL')
                out.insert('', 'end',iid=str(p.id),values=(p.id,p.sku,p.primary_barcode or '',p.name,cat.name if cat else '',brand.name if brand else '',p.current_stock,p.selling_price,f'{tc.rate}%' if tc else '0%',u.symbol if u else '',','.join(flags)))
        def add(): self.product_dialog(prefill=q.get().strip())
        def edit():
            sel=out.selection()
            if sel:self.product_dialog(product=self.db.get(Product,int(sel[0])))
        ctk.CTkButton(bar,text='Search',command=load).pack(side='left');ctk.CTkButton(bar,text='Add Product',command=add).pack(side='left',padx=5);ctk.CTkButton(bar,text='Edit Selected',command=edit).pack(side='left',padx=5)
        out.bind('<Double-1>',lambda e:edit());q.bind('<KeyRelease>',lambda e:load());load()

    def add_product_dialog(self,prefill=''):
        self.product_dialog(prefill=prefill)

    def product_dialog(self,prefill='',product=None):
        cats=self.db.query(Category).filter_by(active=True).all(); brands=self.db.query(Brand).filter_by(active=True).all(); units=self.db.query(Unit).all(); taxes=self.db.query(TaxCategory).all(); suppliers=self.db.query(Supplier).filter_by(active=True).all()
        if not units or not taxes: messagebox.showwarning('Setup required','At least one unit and tax category are required.'); return
        w=ctk.CTkToplevel(self);w.title('Edit Product' if product else 'Add Product');w.geometry('720x860');w.grab_set(); fields={}
        keys=['sku','barcode','name','short_name','description','hsn_sac','purchase_price','average_cost','last_purchase_cost','selling_price','mrp','min_selling_price','reorder_level','reorder_quantity','opening_stock','conversion_factor','alternate_barcodes']
        for k in keys:
            fields[k]=ctk.CTkEntry(w,placeholder_text=k)
            fields[k].pack(fill='x',padx=20,pady=4)
        defaults={
            'sku':product.sku if product else '', 'barcode':product.primary_barcode if product else prefill, 'name':product.name if product else '',
            'short_name':product.short_name if product else '', 'description':product.description if product else '', 'hsn_sac':product.hsn_sac if product else '',
            'purchase_price':product.purchase_price if product else 0,'average_cost':product.average_cost if product else 0,'last_purchase_cost':product.last_purchase_cost if product else 0,
            'selling_price':product.selling_price if product else 0,'mrp':product.mrp if product else 0,'min_selling_price':product.min_selling_price if product else 0,
            'reorder_level':product.reorder_level if product else 0,'reorder_quantity':product.reorder_quantity if product else 0,'opening_stock':product.opening_stock if product else 0,
            'conversion_factor':product.conversion_factor if product else 1,'alternate_barcodes': ''}
        if product:
            aliases=self.db.query(ProductBarcode).filter(ProductBarcode.product_id==product.id,ProductBarcode.barcode_type!='primary').all(); defaults['alternate_barcodes']=','.join(a.barcode for a in aliases)
        for k,e in fields.items():e.insert(0,str(defaults[k]))
        row=ctk.CTkFrame(w);row.pack(fill='x',padx=20,pady=5)
        cv=ctk.StringVar(value=(self.db.get(Category,product.category_id).name if product and product.category_id and self.db.get(Category,product.category_id) else (cats[0].name if cats else '')))
        bv=ctk.StringVar(value=(self.db.get(Brand,product.brand_id).name if product and product.brand_id and self.db.get(Brand,product.brand_id) else (brands[0].name if brands else '')))
        uv=ctk.StringVar(value=(self.db.get(Unit,product.unit_id).name if product and product.unit_id else units[0].name)); tv=ctk.StringVar(value=(self.db.get(TaxCategory,product.tax_category_id).name if product and product.tax_category_id else taxes[0].name)); sv=ctk.StringVar(value=(self.db.get(Supplier,product.supplier_id).name if product and product.supplier_id and self.db.get(Supplier,product.supplier_id) else (suppliers[0].name if suppliers else '')))
        def menu(label,var,values):
            f=ctk.CTkFrame(row);f.pack(side='left',fill='x',expand=True,padx=3);ctk.CTkLabel(f,text=label).pack();ctk.CTkOptionMenu(f,values=values or [''],variable=var).pack(fill='x')
        menu('Category',cv,[x.name for x in cats]);menu('Brand',bv,[x.name for x in brands]);menu('Unit',uv,[x.name for x in units]);menu('Tax',tv,[x.name for x in taxes]);menu('Supplier',sv,[x.name for x in suppliers])
        flags=ctk.CTkFrame(w);flags.pack(fill='x',padx=20,pady=6)
        ti=ctk.BooleanVar(value=product.tax_inclusive if product else True);bt=ctk.BooleanVar(value=product.batch_tracking if product else False);et=ctk.BooleanVar(value=product.expiry_tracking if product else False);vq=ctk.BooleanVar(value=product.variable_quantity if product else False)
        for text,var in [('Tax inclusive',ti),('Batch tracking',bt),('Expiry tracking',et),('Variable quantity',vq)]:ctk.CTkCheckBox(flags,text=text,variable=var).pack(side='left',padx=8)
        def save():
            try:
                vals={k:fields[k].get().strip() for k in keys};
                if not vals['sku'] or not vals['name']:raise ValueError('SKU and product name are required')
                u=next(x for x in units if x.name==uv.get()); t=next(x for x in taxes if x.name==tv.get()); cat=next((x for x in cats if x.name==cv.get()),None); brand=next((x for x in brands if x.name==bv.get()),None); sup=next((x for x in suppliers if x.name==sv.get()),None)
                nums=lambda k: Decimal(vals[k] or 0)
                if product is None:
                    p=Product(sku=vals['sku'],primary_barcode=vals['barcode'] or None,name=vals['name'],short_name=vals['short_name'] or None,description=vals['description'] or None,hsn_sac=vals['hsn_sac'] or None,purchase_price=nums('purchase_price'),average_cost=nums('average_cost'),last_purchase_cost=nums('last_purchase_cost'),selling_price=nums('selling_price'),mrp=nums('mrp'),min_selling_price=nums('min_selling_price'),unit_id=u.id,tax_category_id=t.id,current_stock=nums('opening_stock'),opening_stock=nums('opening_stock'),reorder_level=nums('reorder_level'),reorder_quantity=nums('reorder_quantity'),conversion_factor=nums('conversion_factor'),category_id=cat.id if cat else None,brand_id=brand.id if brand else None,supplier_id=sup.id if sup else None,tax_inclusive=ti.get(),batch_tracking=bt.get(),expiry_tracking=et.get(),variable_quantity=vq.get());self.db.add(p);self.db.flush()
                else:
                    if self.db.query(Product).filter(Product.sku==vals['sku'],Product.id!=product.id).first():raise ValueError('SKU already exists')
                    for k in ['sku','name','short_name','description','hsn_sac','purchase_price','average_cost','last_purchase_cost','selling_price','mrp','min_selling_price','reorder_level','reorder_quantity','conversion_factor']: setattr(product,k,vals[k] if k in ['sku','name','short_name','description','hsn_sac'] else nums(k))
                    product.primary_barcode=vals['barcode'] or None;product.unit_id=u.id;product.tax_category_id=t.id;product.category_id=cat.id if cat else None;product.brand_id=brand.id if brand else None;product.supplier_id=sup.id if sup else None;product.tax_inclusive=ti.get();product.batch_tracking=bt.get();product.expiry_tracking=et.get();product.variable_quantity=vq.get()
                    p=product
                if p.primary_barcode:
                    existing=self.db.query(ProductBarcode).filter_by(product_id=p.id,barcode=p.primary_barcode).first()
                    if not existing:self.db.add(ProductBarcode(product_id=p.id,barcode=p.primary_barcode,barcode_type='primary'))
                wanted={x.strip() for x in vals['alternate_barcodes'].split(',') if x.strip()}
                for old in self.db.query(ProductBarcode).filter(ProductBarcode.product_id==p.id,ProductBarcode.barcode_type!='primary').all():
                    if old.barcode not in wanted:self.db.delete(old)
                for code in wanted:
                    if code==p.primary_barcode:continue
                    if not self.db.query(ProductBarcode).filter_by(barcode=code).first():self.db.add(ProductBarcode(product_id=p.id,barcode=code,barcode_type='alternate'))
                self.db.commit();w.destroy();self.products()
            except Exception as e:self.db.rollback();messagebox.showerror('Product save failed',str(e))
        ctk.CTkButton(w,text='Save Product',command=save,height=44).pack(pady=14)

    def purchases(self):
        self.titlebar('Purchases','Supplier invoices post inventory atomically; returns remain separate records')
        bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=10,pady=5);ctk.CTkButton(bar,text='New Purchase',command=self.purchase_dialog).pack(side='left',padx=5)
        out=ctk.CTkTextbox(self.main);out.pack(fill='both',expand=True,padx=15,pady=15)
        rows=self.db.query(Purchase).order_by(Purchase.id.desc()).limit(500).all();out.insert('1.0','\n'.join(f'{p.document_number} | Supplier {p.supplier_id} | Invoice {p.invoice_number or ""} | ₹{p.total} | {p.payment_status} | {p.purchase_date:%Y-%m-%d}' for p in rows) or 'No purchases.')
    def purchase_dialog(self):
        suppliers=self.db.query(Supplier).filter_by(active=True).all(); products=self.db.query(Product).filter_by(active=True).all()
        if not suppliers or not products: messagebox.showwarning('Setup required','Create at least one supplier and product first.');return
        w=ctk.CTkToplevel(self);w.title('New Purchase');w.geometry('650x650');
        sv=ctk.StringVar(value=suppliers[0].name); pv=ctk.StringVar(value=products[0].sku)
        ctk.CTkOptionMenu(w,values=[x.name for x in suppliers],variable=sv).pack(fill='x',padx=20,pady=8);ctk.CTkOptionMenu(w,values=[x.sku for x in products],variable=pv).pack(fill='x',padx=20,pady=8)
        qty=ctk.CTkEntry(w,placeholder_text='Quantity');qty.pack(fill='x',padx=20,pady=8);rate=ctk.CTkEntry(w,placeholder_text='Purchase rate');rate.pack(fill='x',padx=20,pady=8);gst=ctk.CTkEntry(w,placeholder_text='GST rate');gst.pack(fill='x',padx=20,pady=8);doc=ctk.CTkEntry(w,placeholder_text='Document number');doc.pack(fill='x',padx=20,pady=8);inv=ctk.CTkEntry(w,placeholder_text='Supplier invoice number');inv.pack(fill='x',padx=20,pady=8);batch=ctk.CTkEntry(w,placeholder_text='Batch (optional)');batch.pack(fill='x',padx=20,pady=8)
        def save():
            try:
                supplier=next(x for x in suppliers if x.name==sv.get()); product=next(x for x in products if x.sku==pv.get()); PurchaseService().create(self.db,self.current_user.id,supplier.id,[{'product_id':product.id,'quantity':Decimal(qty.get()),'rate':Decimal(rate.get()),'gst_rate':Decimal(gst.get() or 0),'batch':batch.get() or None}],doc.get().strip() or f'PUR-{uuid.uuid4().hex[:8]}',invoice_number=inv.get().strip() or None);w.destroy();self.purchases()
            except Exception as e:self.db.rollback();messagebox.showerror('Purchase failed',str(e))
        ctk.CTkButton(w,text='Post Purchase',command=save,height=42).pack(pady=18)
    def customers(self):
        self.titlebar('Customer Master','Optional customer accounts, GSTIN and transaction-backed credit ledger');bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=10);ctk.CTkButton(bar,text='Add Customer',command=self.customer_dialog).pack(side='left',padx=5)
        out=ctk.CTkTextbox(self.main);out.pack(fill='both',expand=True,padx=15,pady=15);rows=self.db.query(Customer).order_by(Customer.id.desc()).limit(500).all();out.insert('1.0','\n'.join(f'{c.id} | {c.name} | {c.phone or ""} | {c.state or ""} | GSTIN {c.gstin or ""} | Balance ₹{CustomerService().balance(self.db,c.id):.2f}' for c in rows) or 'No customers.')
    def customer_dialog(self):
        w=ctk.CTkToplevel(self);w.title('Add Customer');w.geometry('520x620');fields={}
        for k in ['name','phone','email','address','state','gstin','customer_type','credit_limit','opening_balance','notes']:
            fields[k]=ctk.CTkEntry(w,placeholder_text=k);fields[k].pack(fill='x',padx=20,pady=6)
        def save():
            try:
                c=Customer(name=fields['name'].get(),phone=fields['phone'].get() or None,email=fields['email'].get() or None,address=fields['address'].get() or None,state=fields['state'].get() or None,gstin=fields['gstin'].get() or None,customer_type=fields['customer_type'].get() or 'retail',credit_limit=Decimal(fields['credit_limit'].get() or 0),opening_balance=Decimal(fields['opening_balance'].get() or 0),notes=fields['notes'].get() or None);self.db.add(c);self.db.commit();w.destroy();self.customers()
            except Exception as e:self.db.rollback();messagebox.showerror('Customer failed',str(e))
        ctk.CTkButton(w,text='Save Customer',command=save,height=42).pack(pady=15)
    def suppliers(self):
        self.titlebar('Supplier Master','Supplier details and purchase-side ledger readiness');bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=10);ctk.CTkButton(bar,text='Add Supplier',command=self.supplier_dialog).pack(side='left',padx=5)
        out=ctk.CTkTextbox(self.main);out.pack(fill='both',expand=True,padx=15,pady=15);rows=self.db.query(Supplier).order_by(Supplier.id.desc()).limit(500).all();out.insert('1.0','\n'.join(f'{x.id} | {x.name} | {x.phone or ""} | {x.state or ""} | GSTIN {x.gstin or ""} | Opening ₹{x.opening_balance}' for x in rows) or 'No suppliers.')
    def supplier_dialog(self):
        w=ctk.CTkToplevel(self);w.title('Add Supplier');w.geometry('520x520');fields={}
        for k in ['name','phone','email','address','state','gstin','opening_balance']:
            fields[k]=ctk.CTkEntry(w,placeholder_text=k);fields[k].pack(fill='x',padx=20,pady=7)
        def save():
            try:s=Supplier(name=fields['name'].get(),phone=fields['phone'].get() or None,email=fields['email'].get() or None,address=fields['address'].get() or None,state=fields['state'].get() or None,gstin=fields['gstin'].get() or None,opening_balance=Decimal(fields['opening_balance'].get() or 0));self.db.add(s);self.db.commit();w.destroy();self.suppliers()
            except Exception as e:self.db.rollback();messagebox.showerror('Supplier failed',str(e))
        ctk.CTkButton(w,text='Save Supplier',command=save,height=42).pack(pady=15)
    def inventory(self):
        self.titlebar('Inventory','Stock ledger, low-stock control and auditable manual adjustments');bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=10);ctk.CTkButton(bar,text='Stock Adjustment',command=self.stock_adjustment).pack(side='left',padx=5)
        out=ctk.CTkTextbox(self.main);out.pack(fill='both',expand=True,padx=15,pady=15);rows=self.db.query(InventoryMovement).order_by(InventoryMovement.id.desc()).limit(1000).all();out.insert('1.0','\n'.join(f'{m.timestamp:%Y-%m-%d %H:%M} | Product {m.product_id} | {m.movement_type} | {m.quantity:+} | {m.before_quantity} → {m.after_quantity} | {m.reason or ""}' for m in rows) or 'No movements.')
    def stock_adjustment(self):
        products=self.db.query(Product).filter_by(active=True).all();
        if not products: return
        w=ctk.CTkToplevel(self);w.title('Stock Adjustment');w.geometry('520x380');pv=ctk.StringVar(value=products[0].sku);ctk.CTkOptionMenu(w,values=[p.sku for p in products],variable=pv).pack(fill='x',padx=20,pady=10);a=ctk.CTkEntry(w,placeholder_text='Quantity change (+ found / - damaged/lost)');a.pack(fill='x',padx=20,pady=10);r=ctk.CTkEntry(w,placeholder_text='Reason');r.pack(fill='x',padx=20,pady=10)
        def save():
            try:p=next(x for x in products if x.sku==pv.get());InventoryService().change(self.db,p,Decimal(a.get()),'stock_adjustment',self.current_user.id,'manual_adjustment',None,r.get());self.db.commit();w.destroy();self.inventory()
            except Exception as e:self.db.rollback();messagebox.showerror('Adjustment failed',str(e))
        ctk.CTkButton(w,text='Post Adjustment',command=save).pack(pady=15)
    def sales_history(self):
        self.titlebar('Sales History','Filter by invoice/status/customer/cashier and reprint the immutable stored transaction')
        bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=10,pady=6)
        inv=ctk.CTkEntry(bar,placeholder_text='Invoice contains');inv.pack(side='left',fill='x',expand=True,padx=4)
        status=ctk.StringVar(value='all');ctk.CTkOptionMenu(bar,values=['all','completed','partially paid','credit','refunded','partially refunded'],variable=status).pack(side='left',padx=4)
        out=ttk.Treeview(self.main,columns=('id','invoice','date','status','total','customer','cashier'),show='headings')
        for c in out['columns']:out.heading(c,text=c.title());out.column(c,width=145)
        out.pack(fill='both',expand=True,padx=10,pady=8)
        def load():
            for x in out.get_children():out.delete(x)
            q=self.db.query(Sale).order_by(Sale.id.desc())
            if inv.get().strip():q=q.filter(Sale.invoice_number.contains(inv.get().strip()))
            if status.get()!='all':q=q.filter(Sale.status==status.get())
            for s in q.limit(2000).all():
                u=self.db.get(User,s.cashier_id);out.insert('', 'end',iid=str(s.id),values=(s.id,s.invoice_number,s.sale_date.strftime('%Y-%m-%d %H:%M'),s.status,s.grand_total,s.customer_id or 'Walk-in',u.username if u else ''))
        def reprint():self.reprint_sale(out)
        def thermal():
            sel=out.selection();
            if not sel:return
            s=self.db.get(Sale,int(sel[0]));items=self.db.query(SaleItem).filter_by(sale_id=s.id).all();settings=SettingsService().get_all(self.db);path=PrinterService().thermal_text(s,items,settings,58);messagebox.showinfo('58mm receipt ready',str(path))
        def winprint():
            sel=out.selection();
            if not sel:return
            s=self.db.get(Sale,int(sel[0]));items=self.db.query(SaleItem).filter_by(sale_id=s.id).all();settings=SettingsService().get_all(self.db);path=PrinterService().thermal_text(s,items,settings,80);PrinterService().print_windows(path,settings.get('printer_name') or None)
        ctk.CTkButton(bar,text='Search',command=load).pack(side='left',padx=4);ctk.CTkButton(bar,text='A4 PDF',command=reprint).pack(side='right',padx=4);ctk.CTkButton(bar,text='58mm Receipt',command=thermal).pack(side='right',padx=4);ctk.CTkButton(bar,text='Windows Print',command=winprint).pack(side='right',padx=4);load()
    def reprint_sale(self,out):
        sel=out.selection()
        if not sel:return
        s=self.db.get(Sale,int(sel[0]));items=self.db.query(SaleItem).filter_by(sale_id=s.id).all();settings=SettingsService().get_all(self.db);path=PrinterService().pdf_invoice(s,items,settings,self.db.get(Customer,s.customer_id) if s.customer_id else None);messagebox.showinfo('Invoice ready',str(path))

    def returns(self):
        self.titlebar('Returns / Refunds','Original invoices are never deleted; returns create separate refund transactions')
        e=ctk.CTkEntry(self.main,placeholder_text='Invoice number');e.pack(fill='x',padx=20,pady=10);out=ttk.Treeview(self.main,columns=('id','sku','product','qty','amount'),show='headings');
        for c in out['columns']:out.heading(c,text=c.title());out.column(c,width=150)
        out.pack(fill='both',expand=True,padx=20,pady=10)
        def load():
            for x in out.get_children():out.delete(x)
            s=self.db.query(Sale).filter_by(invoice_number=e.get().strip()).first()
            if s:
                for i in self.db.query(SaleItem).filter_by(sale_id=s.id):out.insert('', 'end',iid=str(i.id),values=(i.id,i.sku,i.product_name,i.quantity,i.line_total))
        def refund():
            sel=out.selection();
            if not sel: return
            sid=int(sel[0]); qty=ctk.CTkInputDialog(text='Return quantity',title='Quantity').get_input(); reason=ctk.CTkInputDialog(text='Return reason',title='Reason').get_input() or 'Customer return'; method=ctk.CTkInputDialog(text='Refund method (cash/upi/card/credit_account)',title='Refund').get_input() or 'cash'
            s=self.db.query(Sale).filter_by(invoice_number=e.get().strip()).first()
            try:r=ReturnService().sale_return(self.db,self.current_user.id,s.id,[{'sale_item_id':sid,'quantity':Decimal(qty)}],method,reason);messagebox.showinfo('Return posted',f'{r.document_number} ₹{r.refund_amount}');load()
            except Exception as ex:messagebox.showerror('Return failed',str(ex))
        ctk.CTkButton(self.main,text='Load Invoice',command=load).pack(side='left',padx=20);ctk.CTkButton(self.main,text='Refund Selected',command=refund).pack(side='right',padx=20)
    def reports(self):
        self.titlebar('Reports','Operational summaries with CSV, Excel and PDF export')
        rs=ReportService(); d=rs.dashboard(self.db); p=rs.profit(self.db); t=rs.tax_summary(self.db)
        rows=[{'metric':'Sales','value':str(d['sales'])},{'metric':'Bills','value':str(d['bills'])},{'metric':'Low stock','value':str(d['low_stock'])},{'metric':'Out of stock','value':str(d['out_of_stock'])},{'metric':'Gross profit','value':str(p['gross_profit'])},{'metric':'Gross margin %','value':str(p['gross_margin'])},{'metric':'Taxable','value':str(t['taxable'])},{'metric':'CGST','value':str(t['cgst'])},{'metric':'SGST','value':str(t['sgst'])},{'metric':'IGST','value':str(t['igst'])},{'metric':'UTGST','value':str(t['utgst'])},{'metric':'Cess','value':str(t['cess'])}]
        text=f"TODAY\nSales: ₹{d['sales']}\nBills: {d['bills']}\nLow stock: {d['low_stock']}\nOut of stock: {d['out_of_stock']}\n\nPROFIT (weighted average cost)\nSales value: ₹{p['sales_value']}\nCost value: ₹{p['cost_value']}\nGross profit: ₹{p['gross_profit']}\nGross margin: {p['gross_margin']:.2f}%\n\nGST\nTaxable: ₹{t['taxable']}\nCGST: ₹{t['cgst']}\nSGST: ₹{t['sgst']}\nIGST: ₹{t['igst']}\nUTGST: ₹{t['utgst']}\nCess: ₹{t['cess']}"
        out=ctk.CTkTextbox(self.main);out.pack(fill='both',expand=True,padx=20,pady=10);out.insert('1.0',text)
        bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=20,pady=8)
        def export(kind):
            try:
                if kind=='csv':path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')]);
                elif kind=='xlsx':path=filedialog.asksaveasfilename(defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')])
                else:path=filedialog.asksaveasfilename(defaultextension='.pdf',filetypes=[('PDF','*.pdf')])
                if not path:return
                if kind in ('csv','xlsx'):
                    getattr(ReportExportService(),kind)(path,rows);messagebox.showinfo('Report exported',path)
                else:
                    from reportlab.pdfgen import canvas
                    from reportlab.lib.pagesizes import A4
                    c=canvas.Canvas(path,pagesize=A4);y=800;c.setFont('Helvetica-Bold',16);c.drawString(40,y,'Provision Billing — Report');y-=28;c.setFont('Helvetica',10)
                    for line in text.splitlines():c.drawString(40,y,line[:110]);y-=15
                    c.save();messagebox.showinfo('Report exported',path)
            except Exception as e:messagebox.showerror('Export failed',str(e))
        for label,kind in [('Export CSV','csv'),('Export Excel','xlsx'),('Export PDF','pdf')]:ctk.CTkButton(bar,text=label,command=lambda k=kind:export(k)).pack(side='left',padx=5)

    def shifts(self):
        self.titlebar('Cashier Shifts / Z Report','Opening cash, cash sales/refunds, payouts, expected vs counted cash'); self.shift=self.db.query(Shift).filter_by(cashier_id=self.current_user.id,status='open').first()
        if self.shift:
            ctk.CTkLabel(self.main,text=f'Open shift #{self.shift.id} since {self.shift.opened_at:%d-%m-%Y %H:%M} | Opening ₹{self.shift.opening_cash}',font=ctk.CTkFont(size=17)).pack(pady=20); e=ctk.CTkEntry(self.main,placeholder_text='Counted cash');e.pack(pady=8);ctk.CTkButton(self.main,text='Close Shift / Z Report',command=lambda:self.close_shift(e.get())).pack(pady=8);r=ctk.CTkEntry(self.main,placeholder_text='Payout/deposit amount');r.pack(pady=8);reason=ctk.CTkEntry(self.main,placeholder_text='Reason');reason.pack(pady=8);ctk.CTkButton(self.main,text='Record Cash Payout',command=lambda:self.cash_move(r.get(),reason.get(),'payout')).pack(pady=8)
        else:
            e=ctk.CTkEntry(self.main,placeholder_text='Opening cash');e.pack(pady=20);ctk.CTkButton(self.main,text='Open Shift',command=lambda:self.open_shift(e.get())).pack()
    def open_shift(self,v):
        try:
            settings=SettingsService().get_all(self.db);t=self.db.query(Terminal).filter_by(terminal_id=settings.get('terminal_id','TERM-01')).first();self.shift=ShiftService().open(self.db,self.current_user.id,t.id,Decimal(v));self.shifts()
        except Exception as e:messagebox.showerror('Open shift failed',str(e))
    def close_shift(self,v):
        try:self.shift=ShiftService().close(self.db,self.shift.id,Decimal(v));messagebox.showinfo('Z Report',f'Expected ₹{self.shift.expected_cash}\nCounted ₹{self.shift.counted_cash}\nVariance ₹{self.shift.variance}');self.shifts()
        except Exception as e:messagebox.showerror('Close shift failed',str(e))
    def cash_move(self,amount,reason,kind):
        try:ShiftService().cash_movement(self.db,self.shift.id,self.current_user.id,Decimal(amount),kind,reason,self.current_user.id);messagebox.showinfo('Recorded','Cash movement recorded');self.shifts()
        except Exception as e:messagebox.showerror('Cash movement failed',str(e))
    def expenses(self):
        self.titlebar('Expenses / Cash Payouts'); e=ctk.CTkEntry(self.main,placeholder_text='Category');e.pack(fill='x',padx=20,pady=5);a=ctk.CTkEntry(self.main,placeholder_text='Amount');a.pack(fill='x',padx=20,pady=5);m=ctk.CTkOptionMenu(self.main,values=['cash','upi','card','bank_transfer','other']);m.pack(pady=5);n=ctk.CTkEntry(self.main,placeholder_text='Notes');n.pack(fill='x',padx=20,pady=5);ctk.CTkButton(self.main,text='Record Expense',command=lambda:self.record_expense(e.get(),a.get(),m.get(),n.get())).pack(pady=10);self.simple_table_below('Recent expenses',Expense,lambda x:f'{x.date:%Y-%m-%d} | {x.category} | ₹{x.amount} | {x.payment_method} | {x.notes or ""}')
    def record_expense(self,c,a,m,n):
        try:ExpenseService().create(self.db,self.current_user.id,c,Decimal(a),m,n);self.expenses()
        except Exception as e:messagebox.showerror('Expense failed',str(e))
    def backup(self):
        self.titlebar('Backup / Restore','Safety backup is created before restore; selected backup is integrity-validated');ctk.CTkButton(self.main,text='Create Backup',command=self.create_backup,height=42).pack(pady=20);ctk.CTkButton(self.main,text='Restore Backup',command=self.restore,height=42).pack(pady=8)
    def create_backup(self):
        try:from services.backup_service import BackupService;p=BackupService().backup(retention=30);messagebox.showinfo('Backup created',str(p))
        except Exception as e:messagebox.showerror('Backup failed',str(e))
    def restore(self):
        p=filedialog.askopenfilename(filetypes=[('SQLite database','*.db')]);
        if p and messagebox.askyesno('Confirm restore','A safety backup will be created first. Continue?'):
            try:from services.backup_service import BackupService;BackupService().restore(p);messagebox.showinfo('Restored','Database restored and validated. Restart the application.')
            except Exception as e:messagebox.showerror('Restore failed',str(e))
    def settings(self):
        self.titlebar('Store Settings','Store, tax, printer, backup, scanner and offline policies'); settings=SettingsService().get_all(self.db);out=ttk.Treeview(self.main,columns=('key','value'),show='headings');out.heading('key',text='Setting');out.heading('value',text='Value');out.pack(fill='both',expand=True,padx=20,pady=10)
        for k,v in settings.items():out.insert('', 'end',values=(k,v))
        ctk.CTkButton(self.main,text='Edit Selected',command=lambda:self.edit_setting(out)).pack(pady=8)
    def edit_setting(self,out):
        sel=out.selection();
        if not sel:return
        key=out.item(sel[0],'values')[0]; val=ctk.CTkInputDialog(text=f'New value for {key}',title='Setting').get_input()
        if val is not None:
            try:SettingsService().set(self.db,key,val,self.current_user.id);self.settings()
            except Exception as e:messagebox.showerror('Setting failed',str(e))
    def audit(self):
        self.simple_table('Audit Log',AuditLog,lambda a:f'{a.timestamp:%Y-%m-%d %H:%M:%S} | User {a.user_id} | {a.action} | {a.entity} {a.entity_id} | {a.reason or ""}')
    def simple_table(self,title,model,fmt):
        self.titlebar(title);out=ctk.CTkTextbox(self.main);out.pack(fill='both',expand=True,padx=15,pady=15);rows=self.db.query(model).order_by(model.id.desc()).limit(500).all();out.insert('1.0','\n'.join(fmt(r) for r in rows) or 'No records.')
    def simple_table_below(self,title,model,fmt):
        out=ctk.CTkTextbox(self.main,height=260);out.pack(fill='both',expand=True,padx=15,pady=15);rows=self.db.query(model).order_by(model.id.desc()).limit(100).all();out.insert('1.0','\n'.join(fmt(r) for r in rows) or 'No records.')

    def users(self):
        self.titlebar('Users / Permissions','Manage cashier, manager and administrator accounts. Passwords are stored only as strong hashes.')
        bar=ctk.CTkFrame(self.main); bar.pack(fill='x',padx=10,pady=5)
        ctk.CTkButton(bar,text='Add User',command=self.user_dialog).pack(side='left',padx=5)
        out=ttk.Treeview(self.main,columns=('id','username','role','active','last_login'),show='headings')
        for c in out['columns']: out.heading(c,text=c.title()); out.column(c,width=160)
        out.pack(fill='both',expand=True,padx=15,pady=10)
        for u in self.db.query(User).order_by(User.id).all():
            role=self.db.get(Role,u.role_id); out.insert('', 'end',iid=str(u.id),values=(u.id,u.username,role.name if role else '',u.active,u.last_login or ''))
        def reset():
            sel=out.selection();
            if not sel:return
            target=self.db.get(User,int(sel[0])); pw=ctk.CTkInputDialog(text='New password (8+ characters)',title='Reset password').get_input()
            try:
                AuthService().admin_reset(self.db,self.current_user.id,target.id,pw); messagebox.showinfo('Password reset','Password changed.'); self.users()
            except Exception as e: messagebox.showerror('Reset failed',str(e))
        ctk.CTkButton(bar,text='Reset Password',command=reset).pack(side='left',padx=5)

    def user_dialog(self):
        if not AuthService().has(self.db,self.current_user,'manage_users'): messagebox.showerror('Permission denied','User-management permission required.'); return
        roles=self.db.query(Role).all(); w=ctk.CTkToplevel(self); w.title('Add User'); w.geometry('450x360')
        u=ctk.CTkEntry(w,placeholder_text='Username');u.pack(fill='x',padx=20,pady=10); pw=ctk.CTkEntry(w,placeholder_text='Password',show='•');pw.pack(fill='x',padx=20,pady=10)
        rv=ctk.StringVar(value=roles[0].name if roles else 'Cashier'); ctk.CTkOptionMenu(w,values=[r.name for r in roles],variable=rv).pack(pady=10)
        def save():
            try:
                role=next(r for r in roles if r.name==rv.get()); dbu=User(username=u.get().strip(),password_hash=__import__('services.auth_service',fromlist=['hash_password']).hash_password(pw.get()),role_id=role.id); self.db.add(dbu); self.db.commit(); w.destroy(); self.users()
            except Exception as e:self.db.rollback();messagebox.showerror('User creation failed',str(e))
        ctk.CTkButton(w,text='Create User',command=save).pack(pady=15)

    def tax_setup(self):
        self.titlebar('Tax / GST Setup','Configure tax categories; historical invoices retain the rates/components used when posted.')
        bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=10,pady=5);ctk.CTkButton(bar,text='Add Tax Category',command=self.tax_dialog).pack(side='left',padx=5)
        out=ttk.Treeview(self.main,columns=('id','name','rate','cess','exempt','zero'),show='headings')
        for c in out['columns']:out.heading(c,text=c.title());out.column(c,width=150)
        out.pack(fill='both',expand=True,padx=15,pady=10)
        for t in self.db.query(TaxCategory).order_by(TaxCategory.rate).all():out.insert('', 'end',values=(t.id,t.name,t.rate,t.cess_rate,t.exempt,t.zero_rated))
    def tax_dialog(self):
        w=ctk.CTkToplevel(self);w.title('Tax Category');w.geometry('420x350'); f={}
        for k in ['name','rate','cess_rate']:f[k]=ctk.CTkEntry(w,placeholder_text=k);f[k].pack(fill='x',padx=20,pady=8)
        ex=ctk.BooleanVar();zr=ctk.BooleanVar();ctk.CTkCheckBox(w,text='Exempt',variable=ex).pack(pady=4);ctk.CTkCheckBox(w,text='Zero rated',variable=zr).pack(pady=4)
        def save():
            try:self.db.add(TaxCategory(name=f['name'].get().strip(),rate=Decimal(f['rate'].get() or 0),cess_rate=Decimal(f['cess_rate'].get() or 0),exempt=ex.get(),zero_rated=zr.get()));self.db.commit();w.destroy();self.tax_setup()
            except Exception as e:self.db.rollback();messagebox.showerror('Tax setup failed',str(e))
        ctk.CTkButton(w,text='Save',command=save).pack(pady=15)

    def scanner_setup(self):
        self.titlebar('Scanner / UPI','Configure optional local phone scanning and static UPI presentation without making them dependencies.')
        settings=SettingsService().get_all(self.db); text=f"Phone scanner: local authenticated endpoint available\nUPI ID: {settings.get('upi_id','')}\nMerchant: {settings.get('merchant_name','')}\n"
        out=ctk.CTkTextbox(self.main,height=140);out.pack(fill='x',padx=20,pady=15);out.insert('1.0',text)
        for key in ['upi_id','merchant_name']:
            e=ctk.CTkEntry(self.main,placeholder_text=key);e.pack(fill='x',padx=20,pady=5);e.insert(0,settings.get(key,'')); ctk.CTkButton(self.main,text=f'Save {key}',command=lambda k=key,en=e: (SettingsService().set(self.db,k,en.get(),self.current_user.id),self.scanner_setup())).pack(pady=3)

    def import_export(self):
        self.titlebar('Import / Export','Validated CSV product import and operational exports. Imports are atomic and never partially applied.')
        ctk.CTkButton(self.main,text='Validate / Import Products CSV',command=self.import_products).pack(pady=10)
        ctk.CTkButton(self.main,text='Export Products CSV',command=self.export_products).pack(pady=10)
        ctk.CTkButton(self.main,text='Export Sales CSV',command=self.export_sales).pack(pady=10)
        ctk.CTkButton(self.main,text='Export Inventory CSV',command=self.export_inventory).pack(pady=10)
        ctk.CTkButton(self.main,text='Export Products Excel',command=lambda:self.export_dataset_xlsx('products')).pack(pady=6)
        ctk.CTkButton(self.main,text='Export Sales Excel',command=lambda:self.export_dataset_xlsx('sales')).pack(pady=6)
        ctk.CTkButton(self.main,text='Export Inventory Excel',command=lambda:self.export_dataset_xlsx('inventory')).pack(pady=6)
        ctk.CTkButton(self.main,text='Export Products Excel',command=lambda:self.export_dataset_xlsx('products')).pack(pady=6)
        ctk.CTkButton(self.main,text='Export Sales Excel',command=lambda:self.export_dataset_xlsx('sales')).pack(pady=6)
        ctk.CTkButton(self.main,text='Export Inventory Excel',command=lambda:self.export_dataset_xlsx('inventory')).pack(pady=6)
    def import_products(self):
        from services.csv_service import CSVService
        path=filedialog.askopenfilename(filetypes=[('CSV','*.csv')]);
        if not path:return
        try:
            rows,errors=CSVService().validate(path,self.db);
            if errors: messagebox.showerror('CSV validation failed','\n'.join(errors[:30])); return
            if not messagebox.askyesno('Confirm import',f'{len(rows)} valid rows will be imported. Continue?'):return
            r=CSVService().import_products(self.db,path);messagebox.showinfo('Import complete',f"Imported: {r['success']}\nFailed: {r['failed']}");self.products()
        except Exception as e:self.db.rollback();messagebox.showerror('Import failed',str(e))
    def export_products(self):
        import csv
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')]);
        if not path:return
        with open(path,'w',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f);w.writerow(['sku','barcode','name','stock','selling_price','mrp','purchase_price','gst_rate'])
            for p in self.db.query(Product).all():
                t=self.db.get(TaxCategory,p.tax_category_id) if p.tax_category_id else None;w.writerow([p.sku,p.primary_barcode or '',p.name,p.current_stock,p.selling_price,p.mrp,p.purchase_price,t.rate if t else 0])
        messagebox.showinfo('Export complete',path)
    def export_sales(self):
        import csv
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')]);
        if not path:return
        with open(path,'w',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f);w.writerow(['invoice','date','status','gross','discount','taxable','cgst','sgst','igst','cess','total'])
            for s in self.db.query(Sale).order_by(Sale.sale_date).all():w.writerow([s.invoice_number,s.sale_date,s.status,s.gross_amount,s.discount_amount,s.taxable_amount,s.cgst,s.sgst,s.igst,s.cess,s.grand_total])
        messagebox.showinfo('Export complete',path)
    def export_inventory(self):
        import csv
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')]);
        if not path:return
        with open(path,'w',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f);w.writerow(['timestamp','product_id','movement_type','quantity','before','after','reference','reason'])
            for m in self.db.query(InventoryMovement).order_by(InventoryMovement.timestamp).all():w.writerow([m.timestamp,m.product_id,m.movement_type,m.quantity,m.before_quantity,m.after_quantity,m.reference_id,m.reason or ''])
        messagebox.showinfo('Export complete',path)

    def export_dataset_xlsx(self,kind):
        path=filedialog.asksaveasfilename(defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')])
        if not path:return
        try:
            rows=[]
            if kind=='products':
                for p in self.db.query(Product).order_by(Product.sku).all():rows.append({'sku':p.sku,'barcode':p.primary_barcode or '','name':p.name,'stock':str(p.current_stock),'selling_price':str(p.selling_price),'mrp':str(p.mrp)})
            elif kind=='sales':
                for s in self.db.query(Sale).order_by(Sale.sale_date).all():rows.append({'invoice':s.invoice_number,'date':str(s.sale_date),'status':s.status,'total':str(s.grand_total),'taxable':str(s.taxable_amount)})
            else:
                for m in self.db.query(InventoryMovement).order_by(InventoryMovement.timestamp).all():rows.append({'timestamp':str(m.timestamp),'product_id':m.product_id,'movement_type':m.movement_type,'quantity':str(m.quantity),'before':str(m.before_quantity),'after':str(m.after_quantity),'reason':m.reason or ''})
            ReportExportService().xlsx(path,rows,sheet=kind.title());messagebox.showinfo('Export complete',path)
        except Exception as e:messagebox.showerror('Excel export failed',str(e))

    def export_dataset_xlsx(self,kind):
        path=filedialog.asksaveasfilename(defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')])
        if not path:return
        try:
            rows=[]
            if kind=='products':
                for p in self.db.query(Product).order_by(Product.sku).all():rows.append({'sku':p.sku,'barcode':p.primary_barcode or '','name':p.name,'stock':str(p.current_stock),'selling_price':str(p.selling_price),'mrp':str(p.mrp)})
            elif kind=='sales':
                for s in self.db.query(Sale).order_by(Sale.sale_date).all():rows.append({'invoice':s.invoice_number,'date':str(s.sale_date),'status':s.status,'total':str(s.grand_total),'taxable':str(s.taxable_amount)})
            else:
                for m in self.db.query(InventoryMovement).order_by(InventoryMovement.timestamp).all():rows.append({'timestamp':str(m.timestamp),'product_id':m.product_id,'movement_type':m.movement_type,'quantity':str(m.quantity),'before':str(m.before_quantity),'after':str(m.after_quantity),'reason':m.reason or ''})
            ReportExportService().xlsx(path,rows,sheet=kind.title());messagebox.showinfo('Export complete',path)
        except Exception as e:messagebox.showerror('Excel export failed',str(e))

    def purchase_returns(self):
        self.titlebar('Purchase Returns','Reduce stock and preserve the original purchase as an immutable record.')
        purchases=self.db.query(Purchase).order_by(Purchase.id.desc()).limit(200).all()
        if not purchases: ctk.CTkLabel(self.main,text='No purchases available.').pack(pady=30); return
        pv=ctk.StringVar(value=purchases[0].document_number); ctk.CTkOptionMenu(self.main,values=[p.document_number for p in purchases],variable=pv).pack(pady=10)
        qty=ctk.CTkEntry(self.main,placeholder_text='Quantity to return');qty.pack(pady=8);reason=ctk.CTkEntry(self.main,placeholder_text='Return reason');reason.pack(pady=8)
        def post():
            try:
                pur=next(x for x in purchases if x.document_number==pv.get()); item=self.db.query(PurchaseItem).filter_by(purchase_id=pur.id).first()
                if not item:raise ValueError('Purchase has no items')
                total=PurchaseService().purchase_return(self.db,self.current_user.id,pur.id,[{'product_id':item.product_id,'quantity':Decimal(qty.get()),'rate':item.purchase_rate}],reason.get().strip() or 'Supplier return')
                messagebox.showinfo('Purchase return posted',f'Amount basis ₹{total:.2f}');self.purchase_returns()
            except Exception as e:self.db.rollback();messagebox.showerror('Purchase return failed',str(e))
        ctk.CTkButton(self.main,text='Post Purchase Return',command=post).pack(pady=15)

    def batches(self):
        self.titlebar('Batches / Expiry','View batch stock, expiry dates and tracked-product inventory.')
        out=ttk.Treeview(self.main,columns=('id','product','batch','expiry','cost','stock'),show='headings')
        for c in out['columns']:out.heading(c,text=c.title());out.column(c,width=160)
        out.pack(fill='both',expand=True,padx=15,pady=10)
        for b in self.db.query(Batch).order_by(Batch.expiry_date).all():
            p=self.db.get(Product,b.product_id);out.insert('', 'end',values=(b.id,p.name if p else b.product_id,b.batch_number,b.expiry_date or '',b.cost,b.stock))

    def pricing(self):
        self.titlebar('Prices / Promotions','Retail/wholesale/customer-specific price levels and promotion rules.')
        bar=ctk.CTkFrame(self.main);bar.pack(fill='x',padx=10,pady=5);ctk.CTkButton(bar,text='Add Price',command=self.price_dialog).pack(side='left',padx=5);ctk.CTkButton(bar,text='Add Promotion',command=self.promotion_dialog).pack(side='left',padx=5)
        out=ctk.CTkTextbox(self.main);out.pack(fill='both',expand=True,padx=15,pady=10)
        prices=self.db.query(PriceList).order_by(PriceList.id.desc()).limit(200).all();promos=self.db.query(Promotion).order_by(Promotion.id.desc()).limit(200).all()
        text='PRICE LEVELS\n'+'\n'.join(f'{x.level} | product {x.product_id} | customer {x.customer_id or "all"} | ₹{x.price}' for x in prices) or 'None'
        text+='\n\nPROMOTIONS\n'+'\n'.join(f'{x.name} | {x.promotion_type} | value {x.value} | min qty {x.min_quantity} | active {x.active}' for x in promos) or 'None'
        out.insert('1.0',text)
    def price_dialog(self):
        products=self.db.query(Product).filter_by(active=True).all();
        if not products:return
        w=ctk.CTkToplevel(self);w.title('Price Level');w.geometry('420x360');pv=ctk.StringVar(value=products[0].sku);ctk.CTkOptionMenu(w,values=[p.sku for p in products],variable=pv).pack(pady=10)
        lv=ctk.CTkEntry(w,placeholder_text='Level: retail / wholesale / distributor');lv.pack(fill='x',padx=20,pady=8);pr=ctk.CTkEntry(w,placeholder_text='Price');pr.pack(fill='x',padx=20,pady=8)
        def save():
            try:p=next(x for x in products if x.sku==pv.get());self.db.add(PriceList(product_id=p.id,level=lv.get().strip() or 'retail',price=Decimal(pr.get())));self.db.commit();w.destroy();self.pricing()
            except Exception as e:self.db.rollback();messagebox.showerror('Price level failed',str(e))
        ctk.CTkButton(w,text='Save Price',command=save).pack(pady=15)
    def promotion_dialog(self):
        w=ctk.CTkToplevel(self);w.title('Promotion');w.geometry('420x400');f={}
        for k in ['name','value','min_quantity']:f[k]=ctk.CTkEntry(w,placeholder_text=k);f[k].pack(fill='x',padx=20,pady=8)
        typ=ctk.StringVar(value='percent');ctk.CTkOptionMenu(w,values=['percent','fixed','buy_x_get_y'],variable=typ).pack(pady=8)
        def save():
            try:self.db.add(Promotion(name=f['name'].get(),promotion_type=typ.get(),value=Decimal(f['value'].get()),min_quantity=Decimal(f['min_quantity'].get() or 1)));self.db.commit();w.destroy();self.pricing()
            except Exception as e:self.db.rollback();messagebox.showerror('Promotion failed',str(e))
        ctk.CTkButton(w,text='Save Promotion',command=save).pack(pady=15)
    def close(self):
        try:self.db.close()
        finally:self.destroy()

def run_app(): ctk.set_appearance_mode('dark'); ctk.set_default_color_theme('blue'); App().mainloop()
