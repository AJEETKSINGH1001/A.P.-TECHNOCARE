from database.models import StoreSetting
class SettingsService:
    def get_all(self,db): return {x.key:x.value for x in db.query(StoreSetting).all()}
    def get(self,db,key,default=None):
        x=db.get(StoreSetting,key); return x.value if x else default
    def set(self,db,key,value,user_id=None,reason='settings change'):
        from services.audit_service import audit
        x=db.get(StoreSetting,key)
        old=x.value if x else None
        if x:x.value=str(value)
        else:db.add(StoreSetting(key=key,value=str(value)))
        if user_id:audit(db,user_id,'settings_change','StoreSetting',key,old={'value':old},new={'value':str(value)},reason=reason)
        db.commit()
