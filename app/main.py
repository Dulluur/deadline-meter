from fastapi import FastAPI

app = FastAPI(title="Дедлайнометр", version="0.1.0")


@app.get("/", summary="Главная страница")
def home():
    return {"message": "Дедлайнометр запущен"}


@app.get("/health", summary="Проверка работы сервера")
def health():
    return {"status": "ok"}
