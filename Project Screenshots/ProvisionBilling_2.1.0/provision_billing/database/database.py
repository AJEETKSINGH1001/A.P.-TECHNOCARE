from sqlalchemy import create_engine,event
from sqlalchemy.orm import DeclarativeBase,sessionmaker
from config.settings import DB_PATH
class Base(DeclarativeBase): pass
engine=create_engine(f'sqlite:///{DB_PATH}',future=True,connect_args={'check_same_thread':False,'timeout':5})
@event.listens_for(engine,'connect')
def _fk(conn,record):
    cur=conn.cursor(); cur.execute('PRAGMA foreign_keys=ON'); cur.execute('PRAGMA journal_mode=WAL'); cur.execute('PRAGMA busy_timeout=5000'); cur.close()
SessionLocal=sessionmaker(bind=engine,expire_on_commit=False,autoflush=False)
def init_db():
    import database.models
    Base.metadata.create_all(engine)
    from database.migrations import migrate
    migrate()
