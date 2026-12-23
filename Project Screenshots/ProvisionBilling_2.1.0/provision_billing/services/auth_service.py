import hashlib,hmac,os,base64
from datetime import datetime
from database.models import User,Permission,Role,RolePermission
from services.audit_service import audit

def hash_password(password:str)->str:
    if len(password)<8: raise ValueError('Password must be at least 8 characters')
    salt=os.urandom(16); dk=hashlib.scrypt(password.encode(),salt=salt,n=2**14,r=8,p=1,dklen=32)
    return 'scrypt$16384$8$1$'+base64.b64encode(salt).decode()+'$'+base64.b64encode(dk).decode()

def verify_password(password,encoded):
    try:
        _,n,r,p,salt_b,dk_b=encoded.split('$'); salt=base64.b64decode(salt_b); expected=base64.b64decode(dk_b); actual=hashlib.scrypt(password.encode(),salt=salt,n=int(n),r=int(r),p=int(p),dklen=len(expected)); return hmac.compare_digest(actual,expected)
    except Exception:return False

class AuthService:
    def login(self,db,username,password):
        u=db.query(User).filter_by(username=username,active=True).first()
        if not u or not verify_password(password,u.password_hash):
            if u:audit(db,u.id,'login_failed','User',u.id,reason='Invalid credentials'); db.commit()
            raise ValueError('Invalid username or password')
        u.last_login=datetime.now(); audit(db,u.id,'login','User',u.id); db.commit(); return u
    def logout(self,db,user): audit(db,user.id,'logout','User',user.id); db.commit()
    def has(self,db,user,permission): return db.query(Permission).join(RolePermission,Permission.id==RolePermission.permission_id).filter(RolePermission.role_id==user.role_id,Permission.code==permission).first() is not None
    def change_password(self,db,user_id,old_password,new_password):
        u=db.get(User,user_id)
        if not u or not verify_password(old_password,u.password_hash): raise ValueError('Current password is incorrect')
        u.password_hash=hash_password(new_password); audit(db,user_id,'password_change','User',user_id); db.commit()
    def admin_reset(self,db,admin_user_id,target_user_id,new_password):
        admin=db.get(User,admin_user_id); target=db.get(User,target_user_id)
        if not admin or not target or not self.has(db,admin,'manage_users'): raise PermissionError('Admin permission required')
        target.password_hash=hash_password(new_password); audit(db,admin_user_id,'password_reset','User',target_user_id,reason='Admin reset'); db.commit()
