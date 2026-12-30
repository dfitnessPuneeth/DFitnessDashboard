from collections.abc import Generator

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.connection import create_postgres_engine


# DATABASE_URL is the application runtime URL. On Neon, use the pooled endpoint.
engine = create_postgres_engine(
    settings.database_url,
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
