import { afterEach, describe, expect, it } from "vitest";

import { setLocale } from "../../src/i18n";
import { clockText, formatMinutes, incidentClock, relativeWhen, rowDuration } from "../../src/incidents/duration";

// Spec dashboard-at-a-glance, AC3 and AC6.
const now = Date.parse("2026-12-13T12:00:00Z");
const ago = (minutes: number) => new Date(now - minutes * 60_000).toISOString();
const incident = (status: "open" | "investigating" | "resolved", started: number, last: number, resolved: number | null = null) => ({
  status, started_at: ago(started), last_seen_at: ago(last), resolved_at: resolved === null ? null : ago(resolved),
});

afterEach(() => setLocale("tr"));

describe("incident clock", () => {
  it("is ongoing while the last deviation is within five minutes", () => {
    const clock = incidentClock(incident("open", 42, 3), now);
    expect(clock).toEqual({ kind: "ongoing", minutes: 42, lastMinutes: 3 });
    expect(clockText(clock)).toBe("42 dk sürüyor · son sapma 3 dk önce");
  });

  it("reads calm once the last deviation is older than five minutes, for open and investigating", () => {
    for (const status of ["open", "investigating"] as const) {
      const clock = incidentClock(incident(status, 42, 12), now);
      expect(clock.kind).toBe("calm");
      expect(clockText(clock)).toBe("Sakinledi · son sapma 12 dk önce · toplam 42 dk");
    }
  });

  it("measures a resolved incident to its end, not to now", () => {
    const clock = incidentClock(incident("resolved", 100, 85, 82), now);
    expect(clock.kind).toBe("resolved");
    expect(clockText(clock)).toBe("18 dk sürdü");
    expect(rowDuration(clock)).toBe("18 dk");
  });

  it("says just now for a deviation in the last minute and never shows zero minutes", () => {
    const clock = incidentClock(incident("open", 0, 0), now);
    expect(clock.minutes).toBe(1);
    expect(clockText(clock)).toBe("1 dk sürüyor · son sapma az önce");
    expect(rowDuration(clock)).toBe("sürüyor");
  });

  it("writes the same states in English", () => {
    setLocale("en");
    expect(clockText(incidentClock(incident("open", 42, 3), now))).toBe("Ongoing for 42 min · last deviation 3 min ago");
    expect(clockText(incidentClock(incident("investigating", 65, 12), now))).toBe("Calm · last deviation 12 min ago · 1 h 5 min in total");
    expect(clockText(incidentClock(incident("resolved", 100, 85, 82), now))).toBe("Lasted 18 min");
    expect(rowDuration(incidentClock(incident("open", 30, 20), now))).toBe("calm");
  });
});

describe("durations and relative times", () => {
  it("formats minutes, hours and days", () => {
    expect(formatMinutes(42)).toBe("42 dk");
    expect(formatMinutes(65)).toBe("1 sa 5 dk");
    expect(formatMinutes(120)).toBe("2 sa");
    expect(formatMinutes(27 * 60)).toBe("1 gün 3 sa");
  });

  it("is relative within a day and a date after it", () => {
    expect(relativeWhen(ago(0), now)).toBe("az önce");
    expect(relativeWhen(ago(12), now)).toBe("12 dk önce");
    expect(relativeWhen(ago(190), now)).toBe("3 sa önce");
    const older = relativeWhen(ago(26 * 60), now);
    expect(older).not.toContain("önce");
    expect(older).toMatch(/12/);
  });
});
