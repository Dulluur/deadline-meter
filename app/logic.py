"""Расчёт учебной нагрузки в минутах без обращения к базе данных."""

from datetime import date, timedelta
from itertools import groupby


LEVELS = (
    (30, "Отпуск"),
    (60, "Всё под контролем"),
    (80, "Пора начинать"),
    (100, "На грани"),
    (150, "Академический пожар"),
    (float("inf"), "Режим выживания"),
)


def workload_level(percent):
    if percent is None:
        return len(LEVELS) - 1
    return next(i for i, (limit, _) in enumerate(LEVELS) if percent <= limit)


def analyze(tasks, daily: int, today: date):
    active = sorted(
        (task for task in tasks if not task["done"] and not task.get("practical")),
        key=lambda t: (t["due"], -t["priority"], -t["minutes"], t["id"]),
    )
    total = capacity = peak = 0
    checks = []

    # Проверяем все задания с одинаковым сроком вместе.
    for due, group in groupby(active, key=lambda t: t["due"]):
        total += sum(task["minutes"] for task in group)
        days = max(0, (date.fromisoformat(due) - today).days + 1)
        capacity = daily * days
        deficit = max(0, total - capacity)
        peak = max(peak, deficit)
        checks.append(dict(due=due, total=total, capacity=capacity, deficit=deficit))

    # У просроченного плана нет доступного времени, процент не определён.
    percent = 100 * total / capacity if capacity else (None if total else 0)
    level = workload_level(percent)
    label = LEVELS[level][1]
    ready = sorted((t for t in tasks if t.get("practical") and not t["done"]),
                   key=lambda t: (t["due"], t["id"]))
    if not active:
        label = "Осталась защита" if ready else "План свободен"
    elif peak and total <= capacity:
        label = "Срок под угрозой"
    elif capacity == 0:
        label = "Сроки прошли"

    return {
        "level": level,
        "label": label,
        "tasks": active + ready + [task for task in tasks if task["done"]],
        "daily": daily,
        "total": total,
        "capacity": capacity,
        "percent": percent,
        "deficit": max(0, total - capacity),
        "peak": peak,
        "checks": checks,
    }


def forecast(tasks, daily: int, today: date):
    """Пересчитать те же задания с завтрашнего дня, не меняя сроки."""
    tomorrow = analyze(tasks, daily, today + timedelta(days=1))
    return {key: tomorrow[key] for key in ("capacity", "percent", "deficit", "peak", "checks")}
