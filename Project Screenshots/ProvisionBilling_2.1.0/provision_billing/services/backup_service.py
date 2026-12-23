from pathlib import Path
from datetime import datetime
import sqlite3, shutil
from config.settings import DB_PATH,BACKUP_DIR

class BackupService:
    def backup(self,target=None,retention=None):
        dest=Path(target) if target else BACKUP_DIR/f'backup_{datetime.now():%Y%m%d_%H%M%S}.db'; dest.parent.mkdir(parents=True,exist_ok=True)
        src=sqlite3.connect(DB_PATH); dst=sqlite3.connect(dest)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        if not self.validate(dest): raise ValueError('Backup integrity check failed')
        if retention:
            files=sorted(BACKUP_DIR.glob('backup_*.db'),key=lambda p:p.stat().st_mtime,reverse=True)
            for old in files[retention:]:
                try: old.unlink()
                except OSError: pass
        return dest
    def validate(self,path):
        path=Path(path)
        if not path.exists(): return False
        try:
            c=sqlite3.connect(path)
            try: return c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            finally: c.close()
        except sqlite3.DatabaseError:
            return False
    def restore(self,path):
        path=Path(path)
        if not self.validate(path): raise ValueError('Backup failed integrity validation')
        safety=self.backup()
        tmp=DB_PATH.with_suffix('.restore.tmp')
        shutil.copy2(path,tmp)
        if not self.validate(tmp): tmp.unlink(missing_ok=True); raise ValueError('Restored database failed validation')
        shutil.move(tmp,DB_PATH); return safety
