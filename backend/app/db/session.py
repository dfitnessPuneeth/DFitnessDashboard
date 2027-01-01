
from collections.abc import Generator

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.connection import create_postgres_engine


# MonsterASP PostgreSQL uses PgBouncer transaction pooling.
engine = create_postgres_engine(
    settings.database_url,
    pool_size=2,
    max_overflow=1,
    pool_timeout=30,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
