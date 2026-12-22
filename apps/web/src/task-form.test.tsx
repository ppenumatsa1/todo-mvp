import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TaskForm } from "./task-form";
import { toInstant, toLocalInput } from "./dates";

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
});
