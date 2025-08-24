from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from models import Base


TURSO_DB_URL = "libsql://dementia-app-ashish1.aws-ap-south-1.turso.io"

# Create engine with check_same_thread=False for concurrency
engine = create_engine(TURSO_DB_URL, connect_args={"check_same_thread": False})

# Use scoped_session for thread safety
SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))

def init_db():
    Base.metadata.create_all(bind=engine)
