from datetime import date, timedelta

from app.logic import analyze

TODAY = date(2026, 12, 14)


def task(key, days, minutes, priority=2, done=False):
    return {
        "id": key,
        "due": (TODAY + timedelta(days=days)).isoformat(),
        "minutes": minutes,
        "priority": priority,
        "done": done,
    }


def test_empty_plan():
    plan = analyze([], 240, TODAY)
    assert plan["percent"] == 0
    assert plan["checks"] == []


def test_five_day_plan():
    tasks = [task(1, 4, 720), task(2, 1, 300), task(3, 0, 120), task(4, 2, 480)]
    plan = analyze(tasks, 240, TODAY)
    assert plan["total"] == 27 * 60
    assert plan["capacity"] == 20 * 60
    assert plan["percent"] == 135
    assert plan["deficit"] == 7 * 60


def test_early_deadline_at_risk():
    plan = analyze([task(1, 0, 360), task(2, 4, 600)], 240, TODAY)
    assert plan["percent"] == 80
    assert plan["deficit"] == 0
    assert plan["checks"][0]["deficit"] == 120
    assert plan["peak"] == 120


def test_same_deadline_priority_duration_and_id():
    tasks = [task(2, 0, 60), task(1, 0, 60), task(3, 0, 90), task(4, 0, 15, 3)]
    plan = analyze(tasks, 240, TODAY)
    assert [t["id"] for t in plan["tasks"]] == [4, 3, 1, 2]
    assert len(plan["checks"]) == 1


def test_completed_excluded_from_load():
    plan = analyze([task(1, 0, 60, done=True), task(2, 1, 120)], 240, TODAY)
    assert plan["total"] == 120
    assert [t["id"] for t in plan["tasks"]] == [2, 1]


def test_overdue_without_available_time():
    plan = analyze([task(1, -1, 90)], 240, TODAY)
    assert plan["capacity"] == 0
    assert plan["percent"] is None
    assert plan["deficit"] == 90


def test_small_overload_preserved():
    # 16 дней по 4 часа. Лишние 15 минут дают 100,390625%.
    plan = analyze([task(1, 15, 3855)], 240, TODAY)
    assert 100 < plan["percent"] < 100.5
    assert plan["deficit"] == 15


def test_level_boundaries():
    from app.logic import workload_level

    assert [workload_level(p) for p in (30, 60, 80, 100, 150, 151)] == list(range(6))
    assert workload_level(100.01) == 4


def test_early_risk_overrides_calm_message():
    plan = analyze([task(1, 0, 300), task(2, 9, 60)], 240, TODAY)
    assert plan["percent"] == 15
    assert plan["label"] == "Срок под угрозой"


def test_forecast_does_not_change_plan():
    from app.logic import forecast

    tasks = [task(1, 0, 120), task(2, 4, 1500)]
    before = analyze(tasks, 240, TODAY)
    later = forecast(tasks, 240, TODAY)
    assert later["capacity"] == 960
    assert later["percent"] == 168.75
    assert later["deficit"] == 660
    assert later["checks"][0]["capacity"] == 0
    assert analyze(tasks, 240, TODAY) == before
