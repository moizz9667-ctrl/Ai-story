"""Database connection and session management."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from database.models import Base
from utils.config import DB_PATH
from utils.logging import get_logger

log = get_logger("database")

_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(
            f"sqlite:///{DB_PATH}",
            connect_args={"check_same_thread": False},
            echo=False,
        )
    return _engine


def init_db():
    engine = get_engine()
    Base.metadata.create_all(engine)
    global _SessionLocal
    _SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    log.info("Database initialized at %s", DB_PATH)


def get_session() -> Session:
    if _SessionLocal is None:
        init_db()
    return _SessionLocal()
