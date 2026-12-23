import hashlib
import json
from datetime import date, datetime, timezone
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from .auth import Principal, current_principal, owner_options, selected_owner
from .config import cors_origins
from .db import get_session
from .models import MutationReceipt, Project, Task, now
from .schemas import (
    Priority,
    ProjectCreate,
    ProjectPatch,
    TaskCreate,
    TaskPatch,
    UserContext,
)

app = FastAPI(title="Task API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-Request-ID",
        "X-Confirm-Destructive",
        "Idempotency-Key",
    ],
)


def mutation_id(
    request: Request,
    request_id: UUID = Header(alias="X-Request-ID"),
    confirmation: str | None = Header(default=None, alias="X-Confirm-Destructive"),
) -> str:
    if request.method == "DELETE" and (confirmation or "").lower() != "true":
        raise HTTPException(403, "Explicit destructive confirmation required")
    return str(request_id)


def mutate(
    session: Session,
    actor: Principal,
    owner: str,
    request_id: str,
    method: str,
    path: str,
    body,
    status: int,
    operation,
):
    fingerprint = hashlib.sha256(
        json.dumps(
            [method, path, owner, body],
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
    ).hexdigest()
    dialect = session.get_bind().dialect.name
    insert = pg_insert if dialect == "postgresql" else sqlite_insert
    session.execute(
        insert(MutationReceipt)
        .values(
            actor_id=actor.owner_id,
            request_id=request_id,
            fingerprint=fingerprint,
            status_code=0,
            response_body=None,
        )
        .on_conflict_do_nothing(index_elements=["actor_id", "request_id"])
    )
    receipt = session.get(MutationReceipt, (actor.owner_id, request_id))
    if receipt is None:
        raise RuntimeError("Mutation receipt was not persisted")
    if receipt.fingerprint != fingerprint:
        raise HTTPException(409, "Request ID already used for a different operation")
    if receipt.status_code:
        return (
            Response(status_code=204)
            if receipt.status_code == 204
            else JSONResponse(receipt.response_body, status_code=receipt.status_code)
        )
    result = operation()
    session.flush()
    receipt.status_code = status
    receipt.response_body = jsonable_encoder(result) if status != 204 else None
    session.flush()
    return (
        Response(status_code=204)
        if status == 204
        else JSONResponse(receipt.response_body, status_code=status)
    )


def project_for(
    session: Session, owner: str, project_id: str, lock: bool = False
) -> Project:
    stmt = select(Project).where(Project.owner_id == owner, Project.id == project_id)
    if lock:
        stmt = stmt.with_for_update()
    project = session.scalar(stmt)
    if project is None:
        raise HTTPException(404, "Project not found")
    return project


def task_for(session: Session, owner: str, task_id: str) -> Task:
    task = session.scalar(
        select(Task).where(Task.owner_id == owner, Task.id == task_id).with_for_update()
    )
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


def ensure_eligible_project(session: Session, owner: str, project_id: str):
    project = project_for(session, owner, project_id, lock=True)
    if project.archived:
        raise HTTPException(422, "Archived project cannot receive tasks")


def set_task_values(task: Task, changes: dict, session: Session, owner: str):
    if "project_id" in changes and changes["project_id"] is not None:
        changes["project_id"] = str(changes["project_id"])
        if changes["project_id"] != task.project_id:
            ensure_eligible_project(session, owner, changes["project_id"])
    due_date = changes.get("due_date", task.due_date)
    due_at = changes.get("due_at", task.due_at)
    if due_date is not None and due_at is not None:
        raise HTTPException(422, "due_date and due_at are mutually exclusive")
    if "completed" in changes and changes["completed"] != task.completed:
        task.completed_at = now() if changes["completed"] else None
    for key, value in changes.items():
        setattr(task, key, value)
    task.updated_at = now()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/me")
def user_context(principal: Principal = Depends(current_principal)) -> UserContext:
    return UserContext(is_admin=principal.admin, users=owner_options(principal))


@app.get("/projects")
def list_projects(
    include_archived: bool = False,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
):
    stmt = select(Project).where(Project.owner_id == owner)
    if not include_archived:
        stmt = stmt.where(Project.archived.is_(False))
    return session.scalars(stmt.order_by(Project.created_at, Project.id)).all()


@app.post("/projects", status_code=201)
def create_project(
    body: ProjectCreate,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
    actor: Principal = Depends(current_principal),
    request_id: str = Depends(mutation_id),
):
    def operation():
        project = Project(owner_id=owner, name=body.name)
        session.add(project)
        session.flush()
        return project

    return mutate(
        session,
        actor,
        owner,
        request_id,
        "POST",
        "/projects",
        body.model_dump(mode="json"),
        201,
        operation,
    )


@app.get("/projects/{project_id}")
def get_project(
    project_id: UUID,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
):
    return project_for(session, owner, str(project_id))


@app.patch("/projects/{project_id}")
def patch_project(
    project_id: UUID,
    body: ProjectPatch,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
    actor: Principal = Depends(current_principal),
    request_id: str = Depends(mutation_id),
):
    def operation():
        project = project_for(session, owner, str(project_id), lock=True)
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(project, key, value)
        project.updated_at = now()
        return project

    return mutate(
        session,
        actor,
        owner,
        request_id,
        "PATCH",
        f"/projects/{project_id}",
        body.model_dump(mode="json", exclude_unset=True),
        200,
        operation,
    )


@app.delete("/projects/{project_id}", status_code=204)
def delete_project(
    project_id: UUID,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
    actor: Principal = Depends(current_principal),
    request_id: str = Depends(mutation_id),
):
    def operation():
        project = project_for(session, owner, str(project_id), lock=True)
        session.execute(
            update(Task)
            .where(Task.owner_id == owner, Task.project_id == project.id)
            .values(project_id=None)
        )
        session.delete(project)

    return mutate(
        session,
        actor,
        owner,
        request_id,
        "DELETE",
        f"/projects/{project_id}",
        None,
        204,
        operation,
    )


@app.post("/tasks", status_code=201)
def create_task(
    body: TaskCreate,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
    actor: Principal = Depends(current_principal),
    request_id: str = Depends(mutation_id),
):
    def operation():
        task = Task(
            owner_id=owner,
            title=body.title,
            completed=False,
            priority="normal",
            labels=[],
        )
        set_task_values(task, body.model_dump(exclude_unset=True), session, owner)
        session.add(task)
        session.flush()
        session.refresh(task)
        return task

    return mutate(
        session,
        actor,
        owner,
        request_id,
        "POST",
        "/tasks",
        body.model_dump(mode="json", exclude_unset=True),
        201,
        operation,
    )


@app.get("/tasks")
def list_tasks(
    view: Literal["all", "inbox", "today", "upcoming", "history"] = "all",
    timezone_name: str = Query(default="UTC", alias="timezone"),
    q: str | None = None,
    project_id: str | None = None,
    priority: Priority | None = None,
    label: str | None = None,
    due_from: date | None = None,
    due_to: date | None = None,
    completed: bool | None = None,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
):
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(422, "Invalid timezone")
    if project_id and project_id != "inbox":
        try:
            project_id = str(UUID(project_id))
        except ValueError:
            raise HTTPException(422, "Invalid project_id")
    today = datetime.now(timezone.utc).astimezone(zone).date()
    projects = {
        p.id: p
        for p in session.scalars(select(Project).where(Project.owner_id == owner))
    }
    tasks = session.scalars(
        select(Task).where(Task.owner_id == owner).order_by(Task.created_at, Task.id)
    ).all()
    result = []
    for task in tasks:
        archived = (
            task.project_id is not None
            and task.project_id in projects
            and projects[task.project_id].archived
        )
        if view == "history":
            if not (task.completed or archived):
                continue
        elif task.completed or archived:
            continue
        if view == "inbox" and task.project_id is not None:
            continue
        due = task.due_date
        if task.due_at is not None:
            due = task.due_at.astimezone(zone).date()
        if view == "today" and (due is None or due > today):
            continue
        if view == "upcoming" and (due is None or due <= today):
            continue
        if (
            q is not None
            and q.casefold()
            not in (task.title + " " + (task.description or "")).casefold()
        ):
            continue
        if project_id is not None and task.project_id != (
            None if project_id == "inbox" else project_id
        ):
            continue
        if priority is not None and task.priority != priority:
            continue
        if label is not None and label not in task.labels:
            continue
        if (due_from is not None and (due is None or due < due_from)) or (
            due_to is not None and (due is None or due > due_to)
        ):
            continue
        if completed is not None and task.completed != completed:
            continue
        result.append(task)
    if view == "today":
        result.sort(
            key=lambda task: (
                task.due_date
                if task.due_date is not None
                else task.due_at.astimezone(zone).date(),
                task.created_at,
                task.id,
            )
        )
    return result


@app.get("/tasks/{task_id}")
def get_task(
    task_id: UUID,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
):
    return task_for(session, owner, str(task_id))


@app.patch("/tasks/{task_id}")
def patch_task(
    task_id: UUID,
    body: TaskPatch,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
    actor: Principal = Depends(current_principal),
    request_id: str = Depends(mutation_id),
):
    def operation():
        task = task_for(session, owner, str(task_id))
        set_task_values(task, body.model_dump(exclude_unset=True), session, owner)
        return task

    return mutate(
        session,
        actor,
        owner,
        request_id,
        "PATCH",
        f"/tasks/{task_id}",
        body.model_dump(mode="json", exclude_unset=True),
        200,
        operation,
    )


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(
    task_id: UUID,
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
    actor: Principal = Depends(current_principal),
    request_id: str = Depends(mutation_id),
):
    def operation():
        session.delete(task_for(session, owner, str(task_id)))

    return mutate(
        session,
        actor,
        owner,
        request_id,
        "DELETE",
        f"/tasks/{task_id}",
        None,
        204,
        operation,
    )


@app.get("/reminders/due")
def due_reminders(
    owner: str = Depends(selected_owner),
    session: Session = Depends(get_session, scope="function"),
):
    stmt = (
        select(Task)
        .outerjoin(
            Project,
            (Task.owner_id == Project.owner_id) & (Task.project_id == Project.id),
        )
        .where(
            Task.owner_id == owner,
            Task.completed.is_(False),
            Task.reminder_at.is_not(None),
            Task.reminder_at <= now(),
            (Task.project_id.is_(None) | Project.archived.is_(False)),
        )
        .order_by(Task.reminder_at, Task.id)
    )
    return session.scalars(stmt).all()
