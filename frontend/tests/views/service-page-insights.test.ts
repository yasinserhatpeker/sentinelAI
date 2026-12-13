import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

// Spec service-page-insights: source guards for what the helper tests cannot see.
const read = (path: string) => readFileSync(fileURLToPath(new URL(`../../src/${path}`, import.meta.url)), "utf8");
const page = read("views/ServiceDetailView.vue");

describe("service page", () => {
  it("shares one cursor, draws releases and turns a drag into a window (AC1, AC4, AC5)", () => {
    expect(page).toContain('cursor-group="service-page" selectable :releases="releaseMarks" @select="pickWindow"');
    expect(page).toContain("parseServiceWindow(route.query, scope.serviceRange)");
    expect(page).toContain("{{ copy().wholeRange }}");
  });

  it("keyboard focus moves the shared cursor too (AC4)", () => {
    const chart = read("components/dashboard/HoverChart.vue");
    expect(chart).toContain('@focus="step(0)"');
    expect(chart).toContain('event.pointerType !== "mouse"');
  });

  it("shows the map, checks and releases sections (AC6–AC8)", () => {
    expect(page).toContain('<ServiceMapLocal :service="serviceName"');
    expect(page).toContain('<ServiceChecks :service="serviceName" :checks="checks" />');
    expect(page).toContain('<ReleaseList :releases="releases" :now="now" />');
    expect(read("components/dashboard/ServiceMapLocal.vue")).toContain("const LIMIT = 6;");
  });

  it("keeps the single-copy note hidden per browser, never on the server (AC8)", () => {
    const checks = read("components/dashboard/ServiceChecks.vue");
    expect(checks).toContain("props.checks.instance_count === 1");
    expect(checks).toContain("window.localStorage.setItem(HIDDEN_KEY");
  });

  it("marks releases on the incident chart from the incident context (AC1)", () => {
    expect(read("components/dashboard/IncidentMetricPanel.vue")).toContain('props.incident.context?.deployments');
    expect(read("components/dashboard/MetricChart.vue")).toContain('class="chart-release"');
  });
});
