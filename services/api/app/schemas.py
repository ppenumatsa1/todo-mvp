from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

Priority = Literal["low", "normal", "high"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UserOption(BaseModel):
    id: UUID
    name: str


class UserContext(BaseModel):
    is_admin: bool
    users: list[UserOption]


class ProjectCreate(Input):
    name: str

    @field_validator("name")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("name must not be blank")
        return value


class ProjectPatch(Input):
    name: str | None = None
    archived: bool | None = None

    @field_validator("name")
    @classmethod
    def nonblank(cls, value):
        if value is not None and not value.strip():
            raise ValueError("name must not be blank")
        return value

    @model_validator(mode="after")
    def reject_nulls(self):
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("name and archived cannot be null")
        return self


class TaskPatch(Input):
    project_id: UUID | None = None
    title: str | None = None
    description: str | None = None
    due_date: date | None = None
    due_at: datetime | None = None
    priority: Priority | None = None
    labels: list[str] | None = None
    reminder_at: datetime | None = None
    completed: bool | None = None

    @field_validator("title")
    @classmethod
    def nonblank(cls, value):
        if value is not None and not value.strip():
            raise ValueError("title must not be blank")
        return value

    @field_validator("due_at", "reminder_at")
    @classmethod
    def aware(cls, value):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("timestamp must include a timezone")
        return value

    @model_validator(mode="after")
    def reject_nulls(self):
        if any(
            name in self.model_fields_set and getattr(self, name) is None
            for name in ("title", "priority", "labels", "completed")
        ):
            raise ValueError("title, priority, labels and completed cannot be null")
        return self


class TaskCreate(TaskPatch):
    title: str
