import tempfile
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.database import Base

@pytest.fixture
def db():
    e=create_engine('sqlite:///:memory:',future=True); Base.metadata.create_all(e); S=sessionmaker(bind=e,expire_on_commit=False);s=S();yield s;s.close()
