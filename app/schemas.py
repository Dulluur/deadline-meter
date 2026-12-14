"""Данные задания при вводе и в ответе API."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class TaskInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=100, examples=["Лабораторная работа"])
    subject: str = Field(min_length=1, max_length=60, examples=["Python"])
    due: date = Field(description="Дата сдачи в формате ГГГГ-ММ-ДД")
    minutes: int = Field(strict=True, gt=0, multiple_of=15, examples=[90])
    priority: int = Field(strict=True, ge=1, le=3, description="1 — низкая, 2 — средняя, 3 — высокая", examples=[2])
    practical: bool = Field(default=False, strict=True, description="Практическая часть выполнена")
    done: bool = Field(default=False, strict=True)


class TaskOutput(TaskInput):
    id: int
    finished: date | None


class SettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    daily: int = Field(strict=True, ge=15, le=1440, multiple_of=15,
                       description="Доступное время в минутах за день", examples=[240])
