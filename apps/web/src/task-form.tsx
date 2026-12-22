import { useState } from "react";
import type { FormEvent } from "react";
import { toInstant, toLocalInput, type OverlapChoice } from "./dates";
import type { Priority, Project, Task, TaskInput } from "./types";

export function TaskForm({
  task,
  projects,
  onSave,
  onCancel,
}: {
  task?: Task;
  projects: Project[];
  onSave: (input: TaskInput) => Promise<void>;
  onCancel: () => void;
}) {
  const [title, setTitle] = useState(task?.title ?? "");
  const [description, setDescription] = useState(task?.description ?? "");
  const [project, setProject] = useState(task?.project_id ?? "");
  const [priority, setPriority] = useState<Priority>(
    task?.priority ?? "normal",
  );
  const [labels, setLabels] = useState(task?.labels.join(", ") ?? "");
  const [dueType, setDueType] = useState<"none" | "date" | "instant">(
    task?.due_date ? "date" : task?.due_at ? "instant" : "none",
  );
  const [dueDate, setDueDate] = useState(task?.due_date ?? "");
  const [dueAt, setDueAt] = useState(toLocalInput(task?.due_at ?? null));
  const [dueOverlap, setDueOverlap] = useState<OverlapChoice>("");
  const [reminder, setReminder] = useState(
    toLocalInput(task?.reminder_at ?? null),
  );
  const [reminderOverlap, setReminderOverlap] = useState<OverlapChoice>("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      if (!title.trim()) throw new Error("A title is required.");
      if (dueType === "date" && !dueDate) throw new Error("Choose a due date.");
      if (dueType === "instant" && !dueAt)
        throw new Error("Choose a due date and time.");
      setPending(true);
      setError("");
      await onSave({
        title: title.trim(),
        description: description.trim() || null,
        project_id: project || null,
        priority,
        labels: labels
          .split(",")
          .map((label) => label.trim())
          .filter(Boolean),
        due_date: dueType === "date" ? dueDate : null,
        // Keep the original instant if unchanged, including ambiguous DST fall-back times.
        due_at:
          dueType === "instant"
            ? task?.due_at && dueAt === toLocalInput(task.due_at) && !dueOverlap
              ? task.due_at
              : toInstant(dueAt, dueOverlap)
            : null,
        reminder_at:
          task?.reminder_at &&
          reminder === toLocalInput(task.reminder_at) &&
          !reminderOverlap
            ? task.reminder_at
            : toInstant(reminder, reminderOverlap),
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save task.");
    } finally {
      setPending(false);
    }
  }
  return (
    <form className="editor" onSubmit={(event) => void submit(event)}>
      <div className="section-heading">
        <div>
          <p className="eyebrow">THE DETAILS</p>
          <h2>{task ? "Edit task" : "Add a task"}</h2>
        </div>
        <button
          type="button"
          className="icon-button"
          onClick={onCancel}
          aria-label="Close task editor"
        >
          ×
        </button>
      </div>
      <label>
        Task title
        <input
          autoFocus
          required
          maxLength={500}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="What needs doing?"
        />
      </label>
      <label>
        Notes
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={3}
          placeholder="Add a little more detail…"
        />
      </label>
      <div className="form-grid">
        <label>
          Project
          <select value={project} onChange={(e) => setProject(e.target.value)}>
            <option value="">Inbox / no project</option>
            {projects
              .filter((p) => !p.archived || p.id === task?.project_id)
              .map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                  {p.archived ? " (archived)" : ""}
                </option>
              ))}
          </select>
        </label>
        <label>
          Priority
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value as Priority)}
          >
            <option value="low">Low</option>
            <option value="normal">Normal</option>
            <option value="high">High</option>
          </select>
        </label>
        <label>
          Due
          <select
            value={dueType}
            onChange={(e) => setDueType(e.target.value as typeof dueType)}
          >
            <option value="none">No due date</option>
            <option value="date">Date only</option>
            <option value="instant">Date and time</option>
          </select>
        </label>
        {dueType === "date" && (
          <label>
            Due date
            <input
              type="date"
              required
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
            />
          </label>
        )}
        {dueType === "instant" && (
          <>
            <label>
              Due date and time
              <input
                type="datetime-local"
                step="0.001"
                required
                value={dueAt}
                onChange={(e) => {
                  setDueAt(e.target.value);
                  setDueOverlap("");
                }}
              />
            </label>
            <label>
              Due time occurrence (only if repeated)
              <select
                value={dueOverlap}
                onChange={(e) => setDueOverlap(e.target.value as OverlapChoice)}
              >
                <option value="">Not specified</option>
                <option value="earlier">First occurrence</option>
                <option value="later">Second occurrence</option>
              </select>
            </label>
          </>
        )}
        <label>
          Reminder
          <input
            type="datetime-local"
            step="0.001"
            value={reminder}
            onChange={(e) => {
              setReminder(e.target.value);
              setReminderOverlap("");
            }}
          />
        </label>
        <label>
          Reminder time occurrence (only if repeated)
          <select
            value={reminderOverlap}
            onChange={(e) =>
              setReminderOverlap(e.target.value as OverlapChoice)
            }
          >
            <option value="">Not specified</option>
            <option value="earlier">First occurrence</option>
            <option value="later">Second occurrence</option>
          </select>
        </label>
        <label>
          Labels <span className="hint">(comma separated)</span>
          <input
            value={labels}
            onChange={(e) => setLabels(e.target.value)}
            placeholder="work, ideas"
          />
        </label>
      </div>
      <p className="hint">
        Times entered here use your device’s local time zone. Date-only
        deadlines never shift time zones. If a clock time occurs twice, choose
        its first or second occurrence. Times skipped by a clock change are
        rejected.
      </p>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <div className="actions">
        <button type="submit" className="primary" disabled={pending}>
          {pending ? "Saving…" : "Save task"}
        </button>
        <button type="button" className="text-button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}
