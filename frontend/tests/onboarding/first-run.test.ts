import { describe, expect, it } from "vitest";

import { landingPath, needsSetup, setFlag, takeFlag } from "../../src/onboarding/first-run";
import { pingCommand, setupGuide, setupStage } from "../../src/onboarding/setup-guide";
import { setLocale, type Locale } from "../../src/i18n";

const memory = () => {
  const map = new Map<string, string>();
  return { getItem: (key: string) => map.get(key) ?? null, setItem: (key: string, value: string) => { map.set(key, value); }, removeItem: (key: string) => { map.delete(key); } };
};

describe("first-run landing", () => {
  it("opens setup for an own project with no services, the overview otherwise", () => {
    expect(needsSetup({ is_demo: false, service_count: 0 })).toBe(true);
    expect(landingPath({ is_demo: false, service_count: 0 })).toBe("/kurulum");
    expect(landingPath({ is_demo: false, service_count: 2 })).toBe("/genel-durum");
    expect(landingPath({ is_demo: true, service_count: 0 })).toBe("/genel-durum");
    expect(landingPath(null)).toBe("/genel-durum");
  });

  it("reads a session flag once", () => {
    const storage = memory();
    expect(takeFlag(storage, "x")).toBe(false);
    setFlag(storage, "x");
    expect(takeFlag(storage, "x")).toBe(true);
    expect(takeFlag(storage, "x")).toBe(false);
    const broken = { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); }, removeItem: () => undefined };
    expect(() => setFlag(broken, "x")).not.toThrow();
    expect(takeFlag(broken, "x")).toBe(false);
  });
});

describe("guided setup", () => {
  it("moves key → connection → check", () => {
    expect(setupStage({ hasKey: false, chosen: true, copied: true, checking: true })).toBe(1);
    expect(setupStage({ hasKey: true, chosen: false, copied: false, checking: false })).toBe(2);
    expect(setupStage({ hasKey: true, chosen: true, copied: false, checking: false })).toBe(2);
    expect(setupStage({ hasKey: true, chosen: true, copied: true, checking: false })).toBe(3);
    expect(setupStage({ hasKey: true, chosen: true, copied: false, checking: true })).toBe(3);
  });

  it("builds a test send that only calls the ping route", () => {
    expect(pingCommand("https://sentinel.example.test", "snt_abc_def")).toBe('curl -sS -X POST -H "Authorization: Bearer snt_abc_def" https://sentinel.example.test/api/otlp/v1/ping');
  });

  it("has the same shape in both languages", () => {
    const shape = (language: Locale) => {
      setLocale(language);
      const guide = setupGuide();
      return { stages: guide.stages.length, checklist: guide.checklist.length, choices: Object.keys(guide.choices).sort() };
    };
    expect(shape("en")).toEqual(shape("tr"));
    expect(shape("tr")).toEqual({ stages: 3, checklist: 4, choices: ["collector", "compose", "direct"] });
    setLocale("tr");
  });
});

describe("tour targets", () => {
  it("every page step points at a part that the page marks", async () => {
    const { readFileSync } = await import("node:fs");
    const read = (file: string) => readFileSync(new URL(`../../src/${file}`, import.meta.url), "utf8");
    const pages = ["views/OverviewView.vue", "views/ServiceDetailView.vue", "components/dashboard/IncidentWorkspace.vue", "views/NotificationsView.vue", "views/ExperimentsView.vue"].map(read).join("\n");
    const { tourSteps } = await import("../../src/onboarding/tour");
    for (const step of tourSteps()) if (step.target) expect(pages).toContain(`data-tour="${step.target}"`);
    // The sidebar uses its own prefix, so a page part is never confused with a menu item.
    expect(read("views/DashboardLayout.vue")).toContain(':data-tour="`nav-${item.nav}`"');
  });
});
