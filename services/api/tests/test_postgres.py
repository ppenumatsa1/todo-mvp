"""Optional integration test: point API_TEST_POSTGRES_DSN at an empty disposable database."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from test_api import CONFIG, KEY, OTHER, MutationClient, token

from app import auth
from app.db import get_session
from app.main import app
from app.models import Project


@pytest.mark.skipif(
    not os.environ.get("API_TEST_POSTGRES_DSN"),
    reason="no disposable PostgreSQL configured",
)
def test_postgres_migration_owner_integrity_and_atomic_delete(monkeypatch):
    engine = create_engine(os.environ["API_TEST_POSTGRES_DSN"])
    role = f"api_test_{uuid4().hex}"
    sql = (Path(__file__).parent.parent / "migrations" / "001_initial.sql").read_text()
    with engine.connect() as connection:
        assert (
            connection.scalar(text("select to_regclass('public.projects')")) is None
        ), "database must be empty"
        connection.exec_driver_sql(sql)
        connection.exec_driver_sql(f'CREATE ROLE "{role}" NOLOGIN')
        connection.exec_driver_sql(f'GRANT USAGE ON SCHEMA public TO "{role}"')
        connection.exec_driver_sql(
            f'GRANT SELECT, INSERT, UPDATE, DELETE ON projects, tasks TO "{role}"'
        )
        connection.exec_driver_sql(
            f'GRANT SELECT, INSERT, UPDATE ON mutation_receipts TO "{role}"'
        )
        connection.commit()

    runtime_engine = create_engine(os.environ["API_TEST_POSTGRES_DSN"])

    @event.listens_for(runtime_engine, "connect")
    def set_runtime_role(connection, _):
        connection.autocommit = True
        connection.execute(f'SET ROLE "{role}"')
        connection.autocommit = False

    def session_override():
        with Session(runtime_engine) as session:
            with session.begin():
                yield session

    monkeypatch.setattr(auth, "auth_config", lambda: CONFIG)
    monkeypatch.setattr(
        auth,
        "jwks",
        lambda _: SimpleNamespace(
            get_signing_key_from_jwt=lambda _: SimpleNamespace(key=KEY.public_key())
        ),
    )
    app.dependency_overrides[get_session] = session_override
    try:
        with MutationClient(
            app, headers={"Authorization": f"Bearer {token()}"}
        ) as client:
            request_id = str(uuid4())

            def create_once(_):
                with MutationClient(
                    app, headers={"Authorization": f"Bearer {token()}"}
                ) as retry_client:
                    return retry_client.post(
                        "/tasks",
                        json={"title": "once"},
                        headers={"X-Request-ID": request_id},
                    )

            with ThreadPoolExecutor(max_workers=2) as pool:
                concurrent = list(pool.map(create_once, range(2)))
            assert [r.status_code for r in concurrent] == [201, 201]
            assert concurrent[0].json() == concurrent[1].json()
            assert len(client.get("/tasks").json()) == 1
            with engine.connect() as conn:
                assert not conn.scalar(
                    text(
                        "select has_table_privilege(:role, 'mutation_receipts', 'DELETE')"
                    ),
                    {"role": role},
                )
            project = client.post("/projects", json={"name": "Postgres"}).json()
            task = client.post(
                "/tasks",
                json={"title": "done", "project_id": project["id"], "completed": True},
            ).json()
            with engine.begin() as conn:
                # The composite foreign key protects against cross-owner links even
                # if a future application path accidentally bypasses its check.
                with pytest.raises(IntegrityError):
                    with conn.begin_nested():
                        conn.execute(
                            text("update tasks set owner_id=:owner where id=:id"),
                            {"owner": OTHER, "id": task["id"]},
                        )

            def fail_delete(*_):
                raise RuntimeError("simulate delete failure")

            event.listen(Project, "before_delete", fail_delete)
            try:
                with pytest.raises(RuntimeError, match="simulate delete failure"):
                    client.delete(f"/projects/{project['id']}")
            finally:
                event.remove(Project, "before_delete", fail_delete)
            assert (
                client.get(f"/tasks/{task['id']}").json()["project_id"] == project["id"]
            )
            assert client.get(f"/projects/{project['id']}").status_code == 200
            assert client.delete(f"/projects/{project['id']}").status_code == 204
            assert client.get(f"/tasks/{task['id']}").json()["project_id"] is None
    finally:
        app.dependency_overrides.clear()
        runtime_engine.dispose()
        with engine.begin() as conn:
            conn.exec_driver_sql(
                f'REVOKE ALL ON projects, tasks, mutation_receipts FROM "{role}"'
            )
            conn.exec_driver_sql(f'REVOKE USAGE ON SCHEMA public FROM "{role}"')
            conn.exec_driver_sql(f'DROP ROLE "{role}"')
        engine.dispose()
