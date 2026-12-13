import { describe, expect, it } from "vitest";

import { bucketForSpan, dragWindow, parseServiceWindow, windowBucket, windowQuery } from "../../src/telemetry/service-window";

// Spec service-page-insights, AC5.
const now = Date.parse("2026-12-13T12:00:00Z");
const iso = (minutesAgo: number) => new Date(now - minutesAgo * 60_000).toISOString();

describe("service window in the address", () => {
  it("reads a preset and a custom window", () => {
    expect(parseServiceWindow({ aralik: "6h" }, "1h", now)).toEqual({ range: "6h", custom: null });
    const parsed = parseServiceWindow({ aralik: "1h", baslangic: iso(90), bitis: iso(30) }, "1h", now);
    expect(parsed.custom).toEqual({ start: now - 90 * 60_000, end: now - 30 * 60_000 });
  });

  it("falls back quietly on bad, too short, too long, too old or future values", () => {
    for (const query of [
      { aralik: "2d" },
      { baslangic: "yesterday", bitis: iso(0) },
      { baslangic: iso(1), bitis: iso(0) },
      { baslangic: iso(25 * 60), bitis: iso(0) },
      { baslangic: iso(8 * 24 * 60), bitis: iso(8 * 24 * 60 - 30) },
      { baslangic: iso(10), bitis: iso(-10) },
      { baslangic: iso(0), bitis: iso(30) },
    ]) expect(parseServiceWindow(query, "24h", now)).toEqual({ range: isPreset(query.aralik) ? query.aralik : "24h", custom: null });
  });

  it("picks a bucket that stays detailed and under the point limit", () => {
    expect(bucketForSpan(90 * 60_000)).toBe("1m");
    expect(bucketForSpan(6 * 60 * 60_000)).toBe("5m");
    expect(bucketForSpan(20 * 60 * 60_000)).toBe("15m");
    expect(windowBucket({ range: "24h", custom: null })).toBe("15m");
  });

  it("writes the window and keeps other keys such as the decision link", () => {
    expect(windowQuery({ karar: "abc", aralik: "1h" }, { range: "6h", custom: null })).toEqual({ karar: "abc", aralik: "6h" });
    const query = windowQuery({ baslangic: "x", bitis: "y" }, { range: "1h", custom: { start: now - 3_600_000, end: now } });
    expect(query).toEqual({ aralik: "1h", baslangic: iso(60), bitis: iso(0) });
  });

  it("turns a drag into a whole-minute window in either direction", () => {
    expect(dragWindow(now, now - 10 * 60_000 - 20_000)).toEqual({ start: now - 11 * 60_000, end: now });
    expect(dragWindow(now, now + 30_000)).toBeNull();
  });
});

function isPreset(value: unknown): value is "1h" | "6h" | "24h" {
  return value === "1h" || value === "6h" || value === "24h";
}
