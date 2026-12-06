"""Banco de dados: SQLAlchemy. SQLite por padrão (teste local), Postgres via DATABASE_URL."""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./partitura.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Cria o usuário admin de teste, se não existir."""
    from app.auth import hash_password
    from app.models import User
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == "admin@partitura.app").first()
        if not admin:
            db.add(User(email="admin@partitura.app",
                        hashed_password=hash_password("change-me-on-first-login"),
                        is_admin=True))
            db.commit()
    finally:
        db.close()
