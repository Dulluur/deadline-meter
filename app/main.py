from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

app = FastAPI(title="Дедлайнометр", version="0.1.0")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/", response_class=HTMLResponse, summary="Главная страница")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": app.title, "version": app.version},
    )


@app.get("/health", summary="Проверка работы сервера")
def health():
    return {"status": "ok"}
