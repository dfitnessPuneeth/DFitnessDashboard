from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool

from app.core.config import settings
from app.db.base import Base
from app.db.connection import create_postgres_engine, normalize_database_url
import app.models  # noqa: F401 - registers all model metadata

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Prefer the direct/unpooled URL for schema changes. If unset, fall back to
# DATABASE_URL so existing local development workflows remain unchanged.
migration_database_url = settings.migration_database_url or settings.database_url
normalized_url = normalize_database_url(migration_database_url)
url_string = normalized_url.render_as_string(hide_password=False)
config.set_main_option("sqlalchemy.url", url_string.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=url_string,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_postgres_engine(
        migration_database_url,
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
