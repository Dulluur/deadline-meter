"""Операции с заданиями по адресу /api/tasks."""

from datetime import date, datetime
from zoneinfo import ZoneInfo
import os

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select
from sqlalchemy.engine import Connection

from app.db import engine, settings, tasks, verdicts
from app.logic import analyze, forecast
from app.schemas import TaskInput, TaskOutput

router = APIRouter(prefix="/api/tasks", tags=["Задания"])
zone = ZoneInfo(os.getenv("METER_TZ", "Asia/Yakutsk"))


def current_day():
    fixed = os.getenv("METER_DEMO_DATE")
    return date.fromisoformat(fixed) if fixed else datetime.now(zone).date()


def find_task(conn: Connection, task_id: int):
    query = select(tasks).where(tasks.c.id == task_id)
    row = conn.execute(query).mappings().one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Задание не найдено")
    return row


def task_values(item: TaskInput, finished: str | None = None):
    values = item.model_dump(mode="json")
    # Старые клиенты передают только done. Защита подразумевает готовую практику.
    values["practical"] = item.practical or item.done
    if item.done and not finished:
        finished = current_day().isoformat()
    values["finished"] = finished if item.done else None
    return values


@router.get("", response_model=list[TaskOutput], summary="Список заданий")
def list_tasks():
    with engine.connect() as conn:
        return conn.execute(select(tasks).order_by(tasks.c.id)).mappings().all()


@router.get("/plan", summary="Нагрузка и очередь заданий")
def get_plan():
    with engine.connect() as conn:
        daily = conn.execute(select(settings.c.daily)).scalar_one()
        rows = conn.execute(select(tasks).order_by(tasks.c.id)).mappings().all()
        today = current_day()
        plan = analyze(rows, daily, today)
        if not plan["total"] and any(not row["done"] for row in rows):
            phrase = "Практика выполнена. Осталось защитить работы."
        elif not plan["total"]:
            phrase = "Добавь задание, чтобы оценить нагрузку."
        elif not plan["capacity"]:
            phrase = "Пересмотри сроки просроченных заданий."
        elif plan["peak"] and not plan["deficit"]:
            phrase = "В целом времени хватает, но один из сроков требует внимания."
        else:
            query = (select(verdicts.c.phrase)
                     .where(verdicts.c.level == plan["level"])
                     .order_by(func.random()).limit(1))
            phrase = conn.scalar(query) or "Проверь ближайшие сроки."
    return {**plan, "phrase": phrase, "later": forecast(rows, daily, today)}


@router.get("/{task_id}", response_model=TaskOutput, summary="Получить задание")
def get_task(task_id: int):
    with engine.connect() as conn:
        return find_task(conn, task_id)


@router.post("", response_model=TaskOutput, status_code=201, summary="Создать задание")
def create_task(item: TaskInput):
    with engine.begin() as conn:
        result = conn.execute(tasks.insert().values(**task_values(item)))
        return find_task(conn, result.inserted_primary_key[0])


@router.put("/{task_id}", response_model=TaskOutput, summary="Заменить данные задания")
def update_task(task_id: int, item: TaskInput):
    with engine.begin() as conn:
        old = find_task(conn, task_id)
        values = task_values(item, old["finished"])
        conn.execute(tasks.update().where(tasks.c.id == task_id).values(**values))
        return find_task(conn, task_id)


@router.delete("/{task_id}", status_code=204, summary="Удалить задание")
def delete_task(task_id: int):
    with engine.begin() as conn:
        result = conn.execute(tasks.delete().where(tasks.c.id == task_id))
        if not result.rowcount:
            raise HTTPException(status_code=404, detail="Задание не найдено")
