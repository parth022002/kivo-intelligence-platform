import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

import kivo_api.models  # noqa: F401 — ensure all models are registered on Base.metadata
from kivo_api.core.config import settings
from kivo_api.core.database import Base, normalize_asyncpg_url

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Always prefer direct (non-pooled) URL for schema migrations (Neon best practice)
raw_migration_url = (
    os.environ.get("DATABASE_URL_UNPOOLED")
    or settings.database_url_unpooled
    or os.environ.get("DATABASE_MIGRATION_URL")
    or settings.database_migration_url
)
clean_url, connect_args = normalize_asyncpg_url(raw_migration_url)
# Escape '%' for configparser interpolation safety
config.set_main_option("sqlalchemy.url", clean_url.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=clean_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = create_async_engine(
        clean_url,
        poolclass=pool.NullPool,
        connect_args=connect_args,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
