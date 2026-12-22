import type { Project, Task } from "../../../contracts/types";

export function validTenantId(value: string): boolean {
  return /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(
    value,
  );
}

export function validDateOnly(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const [year, month, day] = value.split("-").map(Number);
  const date = new Date(0);
  date.setUTCFullYear(year, month - 1, day);
  return (
    date.getUTCFullYear() === year &&
    date.getUTCMonth() === month - 1 &&
    date.getUTCDate() === day
  );
}

// Local date/time is interpreted on this device. Explicit offsets are preserved as instants.
export function toInstant(value: string): string {
  const match =
    /^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d{1,9})?)?(Z|[+-]\d{2}:\d{2})?$/.exec(
      value,
    );
  if (
    !match ||
    !validDateOnly(match[1]) ||
    Number(match[2]) > 23 ||
    Number(match[3]) > 59 ||
    Number(match[4] ?? 0) > 59
  )
    throw new Error("Use YYYY-MM-DDTHH:mm with an optional UTC offset.");
  if (match[5] && match[5] !== "Z") {
    const [hours, minutes] = match[5].slice(1).split(":").map(Number);
    if (hours > 23 || minutes > 59) throw new Error("Invalid UTC offset.");
  }
  const date = new Date(value);
  if (!Number.isFinite(date.getTime()))
    throw new Error("Invalid date and time.");
  if (
    !match[5] &&
    (date.getHours() !== Number(match[2]) ||
      date.getMinutes() !== Number(match[3]))
  )
    throw new Error("This local time does not exist in your time zone.");
  return match[5] ? value : date.toISOString();
}

export function reminderKey(task: Task): string | null {
  return task.reminder_at ? JSON.stringify([task.id, task.reminder_at]) : null;
}

export function newReminders(tasks: Task[], seen: Set<string>): Task[] {
  return tasks.filter((task) => {
    const key = reminderKey(task);
    if (!key || seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

export function eligibleReminders(tasks: Task[], projects: Project[]): Task[] {
  const active = new Set(
    projects
      .filter((project) => !project.archived)
      .map((project) => project.id),
  );
  return tasks.filter(
    (task) =>
      !task.completed && (!task.project_id || active.has(task.project_id)),
  );
}

export function timezone(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
}
