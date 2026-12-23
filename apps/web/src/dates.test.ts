import { describe, expect, it } from "vitest";
import { toInstant } from "./dates";

describe("IANA zone clock transitions", () => {
  const zone = "America/New_York";

  it("requires a choice for a repeated fall-back time", () => {
    expect(() => toInstant("2026-11-01T01:30", "", zone)).toThrow(
      "occurs twice",
    );
    expect(toInstant("2026-11-01T01:30", "earlier", zone)).toBe(
      "2026-11-01T05:30:00.000Z",
    );
    expect(toInstant("2026-11-01T01:30", "later", zone)).toBe(
      "2026-11-01T06:30:00.000Z",
    );
  });

  it("rejects a spring-forward gap even when an occurrence was selected", () => {
    for (const choice of ["", "earlier", "later"] as const) {
      expect(() => toInstant("2026-03-08T02:30", choice, zone)).toThrow(
        "does not exist",
      );
    }
  });

  it("handles ordinary times and non-hour DST overlaps", () => {
    expect(toInstant("2026-11-01T03:30", "", zone)).toBe(
      "2026-11-01T08:30:00.000Z",
    );
    expect(
      toInstant("2026-04-05T01:45", "earlier", "Australia/Lord_Howe"),
    ).toBe("2026-04-04T14:45:00.000Z");
    expect(toInstant("2026-04-05T01:45", "later", "Australia/Lord_Howe")).toBe(
      "2026-04-04T15:15:00.000Z",
    );
  });
});
