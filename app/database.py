import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Jeśli w .env pojawi się DATABASE_URL, użyje go.
# W przeciwnym razie utworzy lokalny plik bazy SQLite 'test.db'.
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")

# connect_args jest potrzebne tylko dla SQLite w FastAPI
connect_args = {"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Zależność (Dependency) wstrzykująca sesję bazy do endpointów
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()