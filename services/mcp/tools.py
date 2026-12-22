import contextvars
import json
from datetime import date
from typing import Any, Literal
from urllib.parse import urlsplit
from uuid import UUID

import httpx
import msal
import requests
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import AwareDatetime, TypeAdapter
from typing_extensions import NotRequired, TypedDict

from config import Config
from identity import Identity

assertion_var: contextvars.ContextVar[str] = contextvars.ContextVar("assertion")
Priority = Literal["low", "normal", "high"]
TaskView = Literal["all", "inbox", "today", "upcoming", "history"]


class TaskOptions(TypedDict):
    project_id: NotRequired[UUID | None]
    description: NotRequired[str | None]
    due_date: NotRequired[date | None]
    due_at: NotRequired[AwareDatetime | None]
    priority: NotRequired[Priority]
    labels: NotRequired[list[str]]
    reminder_at: NotRequired[AwareDatetime | None]
    completed: NotRequired[bool]


class TaskCreate(TaskOptions):
    title: str


class TaskPatch(TaskOptions):
    title: NotRequired[str]


class ProjectPatch(TypedDict):
    name: NotRequired[str]
    archived: NotRequired[bool]


class Project(TypedDict):
    id: UUID
    owner_id: UUID
    name: str
    archived: bool
    created_at: AwareDatetime
    updated_at: AwareDatetime


class Task(TypedDict):
    id: UUID
    owner_id: UUID
    project_id: UUID | None
    title: str
    description: str | None
    due_date: date | None
    due_at: AwareDatetime | None
    priority: Priority
    labels: list[str]
    reminder_at: AwareDatetime | None
    completed: bool
    completed_at: AwareDatetime | None
    created_at: AwareDatetime
    updated_at: AwareDatetime


class API:
    def __init__(
        self,
        config: Config,
        identity: Identity,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.config, self.identity, self.transport = config, identity, transport

    async def request(
        self,
        method: str,
        path: str,
        *,
        owner_id: UUID | None = None,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        request_id: UUID | None = None,
        confirm: bool = False,
    ) -> Any:
        if method != "GET" and request_id is None:
            raise ValueError("A stable request_id is required for mutations.")
        if method == "DELETE" and not confirm:
            raise ValueError("Explicit user confirmation is required for deletion.")
        query = {
            k: str(v).lower() if isinstance(v, bool) else str(v)
            for k, v in (params or {}).items()
            if v is not None
        }
        if owner_id is not None:
            query["owner_id"] = str(owner_id)
        try:
            token = await self.identity.exchange(assertion_var.get())
            headers = {"Authorization": f"Bearer {token}"}
            if request_id:
                headers["X-Request-ID"] = str(request_id)
            if method == "DELETE":
                headers["X-Confirm-Destructive"] = "true"
            async with httpx.AsyncClient(
                transport=self.transport, follow_redirects=False, timeout=15
            ) as client:
                response = await client.request(
                    method,
                    self.config.api_base_url + path,
                    params=query,
                    json=body,
                    headers=headers,
                )
        except (
            httpx.HTTPError,
            requests.RequestException,
            msal.exceptions.MsalError,
            ValueError,
            RuntimeError,
        ):
            raise ValueError(
                "Delegated API request failed; retry only with the same request_id."
            ) from None
        if not response.is_success:
            raise ValueError(f"Task API returned HTTP {response.status_code}.")
        try:
            return None if response.status_code == 204 else response.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError(
                "Invalid Task API response; retry only with the same request_id."
            ) from None


def create_server(
    config: Config,
    identity: Identity,
    transport: httpx.AsyncBaseTransport | None = None,
) -> FastMCP:
    server = FastMCP(
        "todo-mvp",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[urlsplit(config.public_url).netloc],
            allowed_origins=["http://127.0.0.1:6274", "http://localhost:6274"],
        ),
    )
    api = API(config, identity, transport)

    @server.tool()
    async def list_projects(
        owner_id: UUID | None = None, include_archived: bool | None = None
    ) -> list[Project]:
        """List projects."""
        return await api.request(
            "GET",
            "/projects",
            owner_id=owner_id,
            params={"include_archived": include_archived},
        )

    @server.tool()
    async def create_project(
        name: str, request_id: UUID, owner_id: UUID | None = None
    ) -> Project:
        """Create a project. Reuse request_id after uncertain outcomes."""
        return await api.request(
            "POST",
            "/projects",
            owner_id=owner_id,
            body={"name": name},
            request_id=request_id,
        )

    @server.tool()
    async def get_project(id: UUID, owner_id: UUID | None = None) -> Project:
        """Get a project."""
        return await api.request("GET", f"/projects/{id}", owner_id=owner_id)

    @server.tool()
    async def update_project(
        id: UUID, changes: ProjectPatch, request_id: UUID, owner_id: UUID | None = None
    ) -> Project:
        """Update a project. Reuse request_id after uncertain outcomes."""
        return await api.request(
            "PATCH",
            f"/projects/{id}",
            owner_id=owner_id,
            body=dict(changes),
            request_id=request_id,
        )

    @server.tool()
    async def delete_project(
        id: UUID, request_id: UUID, confirm: bool, owner_id: UUID | None = None
    ) -> None:
        """Delete a project and unfile its tasks. Set confirm only after explicit user approval; reuse request_id on retry."""
        return await api.request(
            "DELETE",
            f"/projects/{id}",
            owner_id=owner_id,
            request_id=request_id,
            confirm=confirm,
        )

    @server.tool()
    async def list_tasks(
        owner_id: UUID | None = None,
        view: TaskView | None = None,
        timezone: str | None = None,
        q: str | None = None,
        project_id: UUID | Literal["inbox"] | None = None,
        priority: Priority | None = None,
        label: str | None = None,
        due_from: date | None = None,
        due_to: date | None = None,
        completed: bool | None = None,
    ) -> list[Task]:
        """List and filter tasks."""
        params = dict(
            view=view,
            timezone=timezone,
            q=q,
            project_id=project_id,
            priority=priority,
            label=label,
            due_from=due_from,
            due_to=due_to,
            completed=completed,
        )
        return await api.request("GET", "/tasks", owner_id=owner_id, params=params)

    @server.tool()
    async def create_task(
        task: TaskCreate, request_id: UUID, owner_id: UUID | None = None
    ) -> Task:
        """Create a task. Reuse request_id after uncertain outcomes."""
        body = TypeAdapter(TaskCreate).dump_python(task, mode="json")
        return await api.request(
            "POST", "/tasks", owner_id=owner_id, body=body, request_id=request_id
        )

    @server.tool()
    async def get_task(id: UUID, owner_id: UUID | None = None) -> Task:
        """Get a task."""
        return await api.request("GET", f"/tasks/{id}", owner_id=owner_id)

    @server.tool()
    async def update_task(
        id: UUID, changes: TaskPatch, request_id: UUID, owner_id: UUID | None = None
    ) -> Task:
        """Update a task. Nullable fields can be cleared; reuse request_id after uncertain outcomes."""
        body = TypeAdapter(TaskPatch).dump_python(changes, mode="json")
        return await api.request(
            "PATCH", f"/tasks/{id}", owner_id=owner_id, body=body, request_id=request_id
        )

    @server.tool()
    async def delete_task(
        id: UUID, request_id: UUID, confirm: bool, owner_id: UUID | None = None
    ) -> None:
        """Delete a task. Set confirm only after explicit user approval; reuse request_id on retry."""
        return await api.request(
            "DELETE",
            f"/tasks/{id}",
            owner_id=owner_id,
            request_id=request_id,
            confirm=confirm,
        )

    @server.tool()
    async def list_due_reminders(owner_id: UUID | None = None) -> list[Task]:
        """List due reminders, excluding archived projects."""
        return await api.request("GET", "/reminders/due", owner_id=owner_id)

    @server.tool()
    async def rename_project(
        id: UUID, name: str, request_id: UUID, owner_id: UUID | None = None
    ) -> Project:
        """Rename a project; reuse request_id on retry."""
        return await update_project(id, {"name": name}, request_id, owner_id)

    @server.tool()
    async def archive_project(
        id: UUID, request_id: UUID, owner_id: UUID | None = None
    ) -> Project:
        """Archive a project; reuse request_id on retry."""
        return await update_project(id, {"archived": True}, request_id, owner_id)

    @server.tool()
    async def unarchive_project(
        id: UUID, request_id: UUID, owner_id: UUID | None = None
    ) -> Project:
        """Unarchive a project; reuse request_id on retry."""
        return await update_project(id, {"archived": False}, request_id, owner_id)

    @server.tool()
    async def complete_task(
        id: UUID, request_id: UUID, owner_id: UUID | None = None
    ) -> Task:
        """Complete a task; reuse request_id on retry."""
        return await update_task(id, {"completed": True}, request_id, owner_id)

    @server.tool()
    async def reopen_task(
        id: UUID, request_id: UUID, owner_id: UUID | None = None
    ) -> Task:
        """Reopen a task; reuse request_id on retry."""
        return await update_task(id, {"completed": False}, request_id, owner_id)

    @server.tool()
    async def move_task(
        id: UUID,
        project_id: UUID | None,
        request_id: UUID,
        owner_id: UUID | None = None,
    ) -> Task:
        """Move a task to a project, or to inbox with null; reuse request_id on retry."""
        return await update_task(id, {"project_id": project_id}, request_id, owner_id)

    @server.tool()
    async def set_reminder(
        id: UUID,
        reminder_at: AwareDatetime,
        request_id: UUID,
        owner_id: UUID | None = None,
    ) -> Task:
        """Set a reminder instant; reuse request_id on retry."""
        return await update_task(id, {"reminder_at": reminder_at}, request_id, owner_id)

    @server.tool()
    async def clear_reminder(
        id: UUID, request_id: UUID, owner_id: UUID | None = None
    ) -> Task:
        """Clear a reminder; reuse request_id on retry."""
        return await update_task(id, {"reminder_at": None}, request_id, owner_id)

    return server
