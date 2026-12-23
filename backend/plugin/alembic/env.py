from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text

from app.core.config import get_settings
from app.core.db import Base
from app import models  # noqa: F401
from app.models.act import Act  # noqa: F401
from app.core.alembic_guards import APP_SCHEMA, assert_not_prisma_public, ensure_app_schema

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_url_sync)

target_metadata = Base.metadata


def _is_prisma_live_connection(connection) -> bool:
    try:
        row = connection.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_name = '_prisma_migrations'
                ) OR EXISTS (
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_name = 'organisations'
                )
            """)
        ).scalar()
        return bool(row)
    except Exception:
        # Fail closed only for guard evaluation errors on connections we can inspect.
        return False


def _install_guards(connection):
    """Install SQLAlchemy event guards preventing destructive ops on Prisma public tables."""
    from sqlalchemy import event

    prisma_live = _is_prisma_live_connection(connection)

    @event.listens_for(connection, "before_execute", retval=False)
    def _before_execute(conn, clauseelement, multiparams, params, execution_options):
        # Guard raw SQL drops/truncates/alters on known Prisma public tables.
        if not prisma_live:
            return
        try:
            sql = clauseelement.text if hasattr(clauseelement, "text") else str(clauseelement)
        except Exception:
            return
        upper = sql.upper()
        if not any(k in upper for k in ["DROP TABLE", "DROP COLUMN", "TRUNCATE", "ALTER TABLE"]):
            return
        from app.core.alembic_guards import PRISMA_PUBLIC_TABLES
        for t in PRISMA_PUBLIC_TABLES:
            # Conservative: block if prisma table name appears as identifier in destructive SQL
            # and statement is not explicitly targeting legal_platform.<table>
            token_patterns = [f'PUBLIC.{t.upper()}', f'PUBLIC."{t.upper()}"', f'"{t.upper()}"', f' {t.upper()} ', f' {t.upper()};', f' {t.upper()}\n']
            if any(p in upper or t.upper() in upper.split() for p in token_patterns):
                if f"{APP_SCHEMA.upper()}.{t.upper()}" in upper:
                    continue
                # Only block destructive statements; allow CREATE/SELECT/INSERT etc.
                if any(k in upper for k in ["DROP TABLE", "TRUNCATE", "DROP COLUMN", "ALTER TABLE"]):
                    # allow IF NOT EXISTS creates/benign alters are not matched here
                    raise RuntimeError(f"Blocked destructive SQL on Prisma/public table '{t}': {sql[:200]}")


def _configure(context_kwargs):
    context.configure(**context_kwargs)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        version_table="alembic_version",
        version_table_schema="legal_platform",
        include_schemas=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        ensure_app_schema(connection, APP_SCHEMA)
        connection.commit()
        _install_guards(connection)
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            version_table="alembic_version",
            version_table_schema="legal_platform",
            include_schemas=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        connection.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
