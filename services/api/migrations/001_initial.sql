-- Run once as the separate schema owner/bootstrap identity, not the API identity.
BEGIN;
CREATE TABLE projects (
    id varchar(36) PRIMARY KEY,
    owner_id varchar(36) NOT NULL,
    name text NOT NULL,
    archived boolean NOT NULL,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL,
    CONSTRAINT uq_project_owner_id UNIQUE (owner_id, id)
);
CREATE INDEX ix_projects_owner_id ON projects (owner_id);
CREATE TABLE tasks (
    id varchar(36) PRIMARY KEY,
    owner_id varchar(36) NOT NULL,
    project_id varchar(36),
    title text NOT NULL,
    description text,
    due_date date,
    due_at timestamptz,
    priority text NOT NULL,
    labels json NOT NULL,
    reminder_at timestamptz,
    completed boolean NOT NULL,
    completed_at timestamptz,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL,
    CONSTRAINT fk_task_owned_project FOREIGN KEY (owner_id, project_id) REFERENCES projects (owner_id, id),
    CONSTRAINT ck_task_one_due CHECK (due_date IS NULL OR due_at IS NULL),
    CONSTRAINT ck_task_priority CHECK (priority IN ('low', 'normal', 'high'))
);
CREATE INDEX ix_tasks_owner_id ON tasks (owner_id);
CREATE TABLE mutation_receipts (
    actor_id varchar(36) NOT NULL,
    request_id varchar(36) NOT NULL,
    fingerprint varchar(64) NOT NULL,
    status_code integer NOT NULL,
    response_body json,
    PRIMARY KEY (actor_id, request_id)
);
COMMIT;
