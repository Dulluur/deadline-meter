import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import db
from app.schemas import SettingsInput
from app.tasks import current_day, router as tasks_router

app = FastAPI(title="Дедлайнометр", version="0.1.0")
app.include_router(tasks_router)

BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/", response_class=HTMLResponse, summary="Главная страница")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": app.title, "version": app.version,
            "demo_date": current_day().strftime("%d.%m.%Y") if os.getenv("METER_DEMO_DATE") else None,
        },
    )


@app.get("/health", summary="Проверка работы сервера")
def health():
    return {"status": "ok"}


@app.put("/api/settings", tags=["Настройки"], summary="Изменить дневной лимит")
def update_settings(item: SettingsInput) -> SettingsInput:
    with db.engine.begin() as conn:
        conn.execute(db.settings.update().where(db.settings.c.id == 1).values(daily=item.daily))
    return item
