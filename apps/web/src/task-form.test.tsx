import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { TaskForm } from "./task-form";
import { toInstant, toLocalInput } from "./dates";
import type { Task } from "./types";

afterEach(cleanup);

describe("task editor", () => {
  it("sends a date-only value without converting it to an instant", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<TaskForm projects={[]} onCancel={() => {}} onSave={onSave} />);
    fireEvent.change(screen.getByLabelText("Task title"), {
      target: { value: "Plan" },
    });
    fireEvent.change(screen.getByLabelText("Due"), {
      target: { value: "date" },
    });
    fireEvent.change(screen.getByLabelText("Due date"), {
      target: { value: "2026-02-25" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save task" }));
    await waitFor(() =>
      expect(onSave).toHaveBeenCalledWith(
        expect.objectContaining({
          title: "Plan",
          due_date: "2026-02-25",
          due_at: null,
        }),
      ),
    );
  });
  it("round trips sub-minute instant precision", () => {
    const instant = "2026-02-25T18:45:37.123Z";
    expect(toInstant(toLocalInput(instant))).toBe(instant);
  });
  it("preserves unchanged existing due and reminder instants", async () => {
    const instant = "2026-11-01T06:30:00.000Z";
    const task: Task = {
      id: "task",
      owner_id: "owner",
      project_id: null,
      title: "Plan",
      description: null,
      due_date: null,
      due_at: instant,
      priority: "normal",
      labels: [],
      reminder_at: instant,
      completed: false,
      completed_at: null,
      created_at: instant,
      updated_at: instant,
    };
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(
      <TaskForm
        task={task}
        projects={[]}
        onCancel={() => {}}
        onSave={onSave}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Save task" }));
    await waitFor(() =>
      expect(onSave).toHaveBeenCalledWith(
        expect.objectContaining({ due_at: instant, reminder_at: instant }),
      ),
    );
  });
});
