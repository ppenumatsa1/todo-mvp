import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("./dates", async (importOriginal) => {
  const actual = await importOriginal<typeof import("./dates")>();
  return {
    ...actual,
    toInstant: (value: string, choice: "" | "earlier" | "later" = "") =>
      actual.toInstant(value, choice, "America/New_York"),
  };
});

import { TaskForm } from "./task-form";

afterEach(cleanup);

describe("task editor clock changes", () => {
  it("requires a choice before saving an overlapping due time", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<TaskForm projects={[]} onCancel={() => {}} onSave={onSave} />);
    fireEvent.change(screen.getByLabelText("Task title"), {
      target: { value: "DST task" },
    });
    fireEvent.change(screen.getByLabelText("Due"), {
      target: { value: "instant" },
    });
    fireEvent.change(screen.getByLabelText("Due date and time"), {
      target: { value: "2026-11-01T01:30" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save task" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("occurs twice");
    expect(onSave).not.toHaveBeenCalled();
    fireEvent.change(
      screen.getByLabelText("Due time occurrence (only if repeated)"),
      { target: { value: "later" } },
    );
    fireEvent.click(screen.getByRole("button", { name: "Save task" }));
    await waitFor(() =>
      expect(onSave).toHaveBeenCalledWith(
        expect.objectContaining({ due_at: "2026-11-01T06:30:00.000Z" }),
      ),
    );
  });

  it("rejects a nonexistent reminder even with a selected occurrence", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<TaskForm projects={[]} onCancel={() => {}} onSave={onSave} />);
    fireEvent.change(screen.getByLabelText("Task title"), {
      target: { value: "DST task" },
    });
    fireEvent.change(screen.getByLabelText("Reminder"), {
      target: { value: "2026-03-08T02:30" },
    });
    fireEvent.change(
      screen.getByLabelText("Reminder time occurrence (only if repeated)"),
      { target: { value: "earlier" } },
    );
    fireEvent.click(screen.getByRole("button", { name: "Save task" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "does not exist",
    );
    expect(onSave).not.toHaveBeenCalled();
  });
});
