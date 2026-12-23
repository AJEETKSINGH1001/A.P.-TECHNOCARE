import json, logging
from database.models import AuditLog
log=logging.getLogger(__name__)
def audit(db,user_id,action,entity,entity_id=None,old=None,new=None,reason=None,terminal=None):
    db.add(AuditLog(user_id=user_id,action=action,entity=entity,entity_id=str(entity_id) if entity_id is not None else None,old_value=json.dumps(old,default=str) if old is not None else None,new_value=json.dumps(new,default=str) if new is not None else None,reason=reason,terminal_device=terminal)); log.info("AUDIT %s %s %s",action,entity,entity_id)
