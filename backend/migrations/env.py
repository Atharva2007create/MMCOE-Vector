from alembic import context

from app.core.settings import Settings
from app.db.session import create_database_engine


def migrate(connection):
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(dialect_name="postgresql", transactional_ddl=True)
    with context.begin_transaction():
        context.run_migrations()
elif context.config.attributes.get("connection") is not None:
    migrate(context.config.attributes["connection"])
else:
    engine = create_database_engine(Settings())
    if engine is None:
        raise RuntimeError("Configure PostgreSQL before running migrations")
    try:
        with engine.connect() as connection:
            migrate(connection)
    finally:
        engine.dispose()
