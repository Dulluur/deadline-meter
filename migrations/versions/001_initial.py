"""Создание таблиц и заполнение начальных данных

Revision ID: 001
Revises:
Create Date: 2026-12-14 17:58:12.839419

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('history',
    sa.Column('day', sa.String(length=10), nullable=False),
    sa.Column('total', sa.Integer(), nullable=False),
    sa.Column('capacity', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('day')
    )
    settings = op.create_table('settings',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('daily', sa.Integer(), server_default='240', nullable=False),
    sa.CheckConstraint('daily BETWEEN 15 AND 1440 AND daily % 15 = 0', name='valid_daily'),
    sa.CheckConstraint('id = 1', name='single_profile'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('tasks',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=100), nullable=False),
    sa.Column('subject', sa.String(length=60), nullable=False),
    sa.Column('due', sa.String(length=10), nullable=False),
    sa.Column('minutes', sa.Integer(), nullable=False),
    sa.Column('priority', sa.Integer(), nullable=False),
    sa.Column('done', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('finished', sa.String(length=10), nullable=True),
    sa.CheckConstraint('minutes > 0 AND minutes % 15 = 0', name='valid_minutes'),
    sa.CheckConstraint('priority BETWEEN 1 AND 3', name='valid_priority'),
    sa.PrimaryKeyConstraint('id')
    )
    verdicts = op.create_table('verdicts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('level', sa.Integer(), nullable=False),
    sa.Column('phrase', sa.String(length=200), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )


    # Лимит в минутах и по две фразы для каждого уровня нагрузки.
    op.bulk_insert(settings, [{"id": 1, "daily": 240}])
    phrases = [
        ("Можно даже сходить на пары.", "У календаря сегодня выходной."),
        ("Подозрительно спокойно.", "Есть время на вторую чашку чая."),
        ("Завтра уже сегодня.", "Пора открыть тот самый файл."),
        ("Запас времени тает.", "План плотный. Начни с первого пункта."),
        ("Пора обсудить перенос срока.", "Завтрашний ты просит подкрепление."),
        ("Машина времени была бы кстати.", "Плану нужна срочная разгрузка."),
    ]
    op.bulk_insert(verdicts, [
        {"level": level, "phrase": phrase}
        for level, pair in enumerate(phrases)
        for phrase in pair
    ])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('verdicts')
    op.drop_table('tasks')
    op.drop_table('settings')
    op.drop_table('history')
