import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine

from app import db, tasks
from app.main import app

URL = "/api/tasks"
ITEM = dict(title="Лабораторная", subject="Python", due="2026-12-20",
            minutes=90, priority=2)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(tmp_path, monkeypatch, anyio_backend):
    """Каждый тест получает отдельную SQLite-базу с настоящей миграцией."""
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(tasks, "engine", engine)
    try:
        command.upgrade(Config("alembic.ini"), "head")
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
            yield api
    finally:
        engine.dispose()


@pytest.mark.anyio
async def test_crud(client):
    assert (await client.get(URL)).json() == []
    response = await client.post(URL, json=ITEM)
    assert response.status_code == 201
    path = f"{URL}/{response.json()['id']}"
    assert (await client.get(path)).json() == response.json()
    changed = await client.put(path, json=ITEM | {"minutes": 120})
    assert changed.json()["minutes"] == 120
    assert (await client.delete(path)).status_code == 204
    assert (await client.get(path)).status_code == 404


@pytest.mark.anyio
async def test_submission_and_reopening(client):
    item = (await client.post(URL, json=ITEM)).json()
    path = f"{URL}/{item['id']}"
    for done, expected in [(True, 0), (False, 90)]:
        result = await client.put(path, json=ITEM | {"done": done})
        assert bool(result.json()["finished"]) == done
        plan = (await client.get(URL + "/plan")).json()
        assert plan["total"] == expected
        assert plan["daily"] == 240


@pytest.mark.anyio
@pytest.mark.parametrize("change", [
    {"minutes": 16}, {"minutes": 0}, {"priority": 4},
    {"title": " "}, {"due": "2026-02-31"},
])
async def test_invalid_input(client, change):
    response = await client.post(URL, json=ITEM | change)
    assert response.status_code == 422
    assert (await client.get(URL)).json() == []


@pytest.mark.anyio
async def test_missing_task(client):
    assert (await client.put(URL + "/42", json=ITEM)).status_code == 404
    assert (await client.delete(URL + "/42")).status_code == 404


@pytest.mark.anyio
async def test_daily_limit(client):
    for minutes in (0, 17, 1441):
        response = await client.put("/api/settings", json={"daily": minutes})
        assert response.status_code == 422
    assert (await client.get(URL + "/plan")).json()["daily"] == 240
    response = await client.put("/api/settings", json={"daily": 195})
    assert response.status_code == 200
    plan = (await client.get(URL + "/plan")).json()
    assert plan["daily"] == 195
    assert plan["later"]["percent"] == 0


@pytest.mark.anyio
async def test_practical_then_defense(client):
    item = (await client.post(URL, json=ITEM)).json()
    path = f"{URL}/{item['id']}"
    for practical, done, minutes in [
        (True, False, 0), (True, True, 0), (True, False, 0), (False, False, 90)
    ]:
        result = await client.put(path, json=ITEM | dict(practical=practical, done=done))
        assert result.status_code == 200
        plan = (await client.get(URL + "/plan")).json()
        assert plan["total"] == minutes
        task, = plan["tasks"]
        assert task["practical"] == practical
        assert task["done"] == done
        assert bool(task["finished"]) == done
        if practical and not done:
            assert plan["label"] == "Осталась защита"
