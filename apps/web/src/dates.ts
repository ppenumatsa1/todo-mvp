import { Temporal } from "@js-temporal/polyfill";

export type OverlapChoice = "" | "earlier" | "later";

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
export function toInstant(
  value: string,
  overlapChoice: OverlapChoice = "",
  timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone,
): string | null {
  if (!value) return null;
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,3})?)?$/.test(value)) {
    throw new Error("Enter a valid local date and time.");
  }
  let local: Temporal.PlainDateTime;
  try {
    local = Temporal.PlainDateTime.from(value, { overflow: "reject" });
  } catch {
    throw new Error("Enter a valid local date and time.");
  }
  const earlier = local.toZonedDateTime(timeZone, {
    disambiguation: "earlier",
  });
  const later = local.toZonedDateTime(timeZone, { disambiguation: "later" });
  // In a spring-forward gap neither possible resolution retains the entered wall time.
  if (
    !earlier.toPlainDateTime().equals(local) ||
    !later.toPlainDateTime().equals(local)
  ) {
    throw new Error(
      "This local time does not exist due to a time zone transition.",
    );
  }
  if (earlier.epochNanoseconds !== later.epochNanoseconds && !overlapChoice) {
    throw new Error(
      "This local time occurs twice. Choose its first or second occurrence.",
    );
  }
  const chosen = overlapChoice === "later" ? later : earlier;
  return new Date(chosen.epochMilliseconds).toISOString();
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
