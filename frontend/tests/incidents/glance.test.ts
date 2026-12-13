import { afterEach, describe, expect, it } from "vitest";

import { setLocale } from "../../src/i18n";
import { statusLine, type StatusLineInput } from "../../src/incidents/glance";
import type { IncidentSummary } from "../../src/incidents/types";
import type { OverviewService } from "../../src/telemetry/types";

// Spec dashboard-at-a-glance, AC1: the first matching state wins.
const now = Date.parse("2026-12-13T12:00:00Z");
const service = (name: string, status: OverviewService["status"] = "healthy") => ({ service: name, status }) as OverviewService;
const lead = (overrides: Partial<IncidentSummary> = {}): IncidentSummary => ({
  id: "i1", environment: "demo", root_service: "orders-api", services: ["orders-api"], status: "open", severity: "warning",
  started_at: new Date(now - 12 * 60_000).toISOString(), last_seen_at: new Date(now - 60_000).toISOString(), resolved_at: null,
  correlation_version: "v1", anomaly_count: 2, ...overrides,
});
const base = (overrides: Partial<StatusLineInput> = {}): StatusLineInput => ({
  overviewStatus: "ready", services: [service("orders-api"), service("payments-api")], openIncidents: 0, lead: null,
  faults: [], seriesError: false, now, ...overrides,
});

afterEach(() => setLocale("tr"));

describe("Genel durum status line", () => {
  it("shows nothing until the overview has services", () => {
    expect(statusLine(base({ overviewStatus: "loading" }))).toBeNull();
    expect(statusLine(base({ overviewStatus: "error" }))).toBeNull();
    expect(statusLine(base({ services: [] }))).toBeNull();
  });

  it("puts an ongoing incident first and links to it", () => {
    const line = statusLine(base({
      lead: lead(), openIncidents: 1, services: [service("orders-api", "degraded"), service("payments-api", "recovering")],
      faults: [{ service: "orders-api" }], seriesError: true,
    }));
    expect(line).toEqual({ tone: "amber", text: "orders-api servisinde bir olay sürüyor, 12 dk oldu.", to: "/olaylar/i1" });
  });

  it("counts several incidents and marks a critical lead red", () => {
    const line = statusLine(base({ lead: lead({ severity: "critical" }), openIncidents: 3 }));
    expect(line?.tone).toBe("red");
    expect(line?.text).toBe("3 olay sürüyor. Öne çıkanı orders-api servisinde, 12 dk oldu.");
  });

  it("ignores a resolved lead", () => {
    expect(statusLine(base({ lead: lead({ status: "resolved" }) }))?.tone).toBe("green");
  });

  it("then a recovering service, then a slow one, then an experiment, then stale data", () => {
    expect(statusLine(base({ services: [service("a", "recovering"), service("b", "degraded")] }))).toMatchObject({ tone: "blue", to: "/olaylar" });
    expect(statusLine(base({ services: [service("a", "degraded"), service("b")], faults: [{ service: "b" }] }))).toMatchObject({ to: "/servisler/a" });
    expect(statusLine(base({ faults: [{ service: "payments-api" }], seriesError: true }))).toMatchObject({ to: "/deneyler" });
    expect(statusLine(base({ seriesError: true }))).toMatchObject({ tone: "amber", to: null });
  });

  it("says all normal with the service count, in both languages", () => {
    expect(statusLine(base())?.text).toBe("Her şey normal. 2 servis her zamanki gibi çalışıyor.");
    setLocale("en");
    expect(statusLine(base())?.text).toBe("Everything is normal. 2 services are running as usual.");
  });
});
