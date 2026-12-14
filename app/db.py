"""Подключение к SQLite и описание таблиц Дедлайнометра."""

import os
from pathlib import Path

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Integer, MetaData, String, Table,
    create_engine,
)
from sqlalchemy.engine import URL

database_url = os.getenv("DATABASE_URL")
if not database_url:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(exist_ok=True)
    database_url = URL.create("sqlite", database=str(data_dir / "meter.db"))

engine = create_engine(database_url)
meta = MetaData()

# Даты храним в формате ГГГГ-ММ-ДД, длительность — в минутах.
tasks = Table(
    "tasks", meta,
    Column("id", Integer, primary_key=True),
    Column("title", String(100), nullable=False),
    Column("subject", String(60), nullable=False),
    Column("due", String(10), nullable=False),
    Column("minutes", Integer, nullable=False),
    Column("priority", Integer, nullable=False),
    Column("practical", Boolean, nullable=False, server_default="0"),
    Column("done", Boolean, nullable=False, server_default="0"),
    Column("finished", String(10)),
    CheckConstraint("minutes > 0 AND minutes % 15 = 0", name="valid_minutes"),
    CheckConstraint("priority BETWEEN 1 AND 3", name="valid_priority"),
)

# В однопользовательской версии нужен один набор настроек.
settings = Table(
    "settings", meta,
    Column("id", Integer, primary_key=True),
    Column("daily", Integer, nullable=False, server_default="240"),
    CheckConstraint("id = 1", name="single_profile"),
    CheckConstraint("daily BETWEEN 15 AND 1440 AND daily % 15 = 0", name="valid_daily"),
)

verdicts = Table(
    "verdicts", meta,
    Column("id", Integer, primary_key=True),
    Column("level", Integer, nullable=False),
    Column("phrase", String(200), nullable=False),
)

# Первичный ключ по дате позволяет хранить один итоговый расчёт за день.
history = Table(
    "history", meta,
    Column("day", String(10), primary_key=True),
    Column("total", Integer, nullable=False),
    Column("capacity", Integer, nullable=False),
)
