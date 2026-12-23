from sqlalchemy import text
from database.database import engine
SCHEMA_VERSION=3

def migrate():
    with engine.begin() as c:
        c.execute(text('CREATE TABLE IF NOT EXISTS schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)'))
        row=c.execute(text("SELECT value FROM schema_meta WHERE key='version'")).fetchone()
        if not row:c.execute(text("INSERT INTO schema_meta(key,value) VALUES ('version',:v)"),{'v':str(SCHEMA_VERSION)})
        elif int(row[0])<SCHEMA_VERSION:
            # v3 adds approval attribution to cash movements when upgrading existing databases.
            if int(row[0]) < 3:
                try: c.execute(text("ALTER TABLE cash_movements ADD COLUMN approved_by INTEGER REFERENCES users(id)"))
                except Exception: pass
            c.execute(text("UPDATE schema_meta SET value=:v WHERE key='version'"),{'v':str(SCHEMA_VERSION)})
