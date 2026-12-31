import asyncio
from logging.config import fileConfig
from sqlalchemy import pool
from alembic import context

# 1. Import Settings and Database Base metadata
from app.core.config import settings
from app.models.domain import Base

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# 2. Overwrite SQLAlchemy URL config option dynamically (escape '%' for configparser)
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("%", "%%"))

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 3. Map target metadata for autogenerate support
target_metadata = Base.metadata

def _is_sqlite() -> bool:
    return settings.DATABASE_URL.startswith("sqlite")

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = settings.DATABASE_URL
    # Alembic offline needs synchronous scheme representation
    if "+asyncpg" in url:
        url = url.replace("+asyncpg", "")
    elif "+aiosqlite" in url:
        url = url.replace("+aiosqlite", "")
        
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=_is_sqlite(),
    )

    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection):
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=_is_sqlite(),
    )
    with context.begin_transaction():
        context.run_migrations()

async def run_migrations_online_async() -> None:
    """Run migrations asynchronously in 'online' mode using SQLAlchemy AsyncEngine."""
    import os
    from sqlalchemy.ext.asyncio import create_async_engine

    if _is_sqlite():
        db_path = settings.DATABASE_URL.split("///", 1)[-1] if "///" in settings.DATABASE_URL else ""
        if db_path and db_path != ":memory:":
            parent_dir = os.path.dirname(db_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
    
    connectable = create_async_engine(
        settings.DATABASE_URL,
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()

def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_migrations_online_async())

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
