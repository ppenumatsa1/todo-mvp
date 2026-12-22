// datetime-local represents the browser's local zone, not UTC.
export function toLocalInput(instant: string | Date | null): string {
  if (!instant) return "";
  const date = instant instanceof Date ? instant : new Date(instant);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  const seconds = date.getSeconds();
  const millis = date.getMilliseconds();
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}${seconds || millis ? `:${pad(seconds)}${millis ? `.${String(millis).padStart(3, "0")}` : ""}` : ""}`;
}
export function toInstant(value: string): string | null {
  if (!value) return null;
  const date = new Date(value);
  const parts =
    /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,3}))?)?$/.exec(
      value,
    );
  if (
    !parts ||
    Number.isNaN(date.getTime()) ||
    date.getFullYear() !== Number(parts[1]) ||
    date.getMonth() + 1 !== Number(parts[2]) ||
    date.getDate() !== Number(parts[3]) ||
    date.getHours() !== Number(parts[4]) ||
    date.getMinutes() !== Number(parts[5]) ||
    date.getSeconds() !== Number(parts[6] || 0) ||
    date.getMilliseconds() !== Number((parts[7] || "").padEnd(3, "0"))
  ) {
    throw new Error("Enter a valid local date and time.");
  }
  return date.toISOString();
}
export function formatInstant(instant: string, timezone: string): string {
  try {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: timezone,
    }).format(new Date(instant));
  } catch {
    return instant;
  }
}
