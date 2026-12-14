"""Миграции используют то же подключение и описание таблиц, что и приложение."""
from alembic import context

from app.db import engine, meta


def migrate(**options):
    context.configure(target_metadata=meta, render_as_batch=True, **options)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate(url=engine.url, literal_binds=True)
else:
    with engine.connect() as connection:
        migrate(connection=connection)
