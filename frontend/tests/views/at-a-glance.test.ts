import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

// Spec dashboard-at-a-glance: source-level guards for the parts the helper tests cannot see.
const read = (path: string) => readFileSync(fileURLToPath(new URL(`../../src/${path}`, import.meta.url)), "utf8");
const template = (source: string) => source.split("<template>")[1]?.split("</template>\n\n<style")[0] ?? "";
const style = (source: string) => source.replace(/^[\s\S]*?(?=<style)/, "");

describe("status line on Genel durum (AC1)", () => {
  const overview = read("views/OverviewView.vue");
  it("sits above the figures, is announced politely and links to what it names", () => {
    const view = template(overview);
    expect(view.indexOf('class="ov-status"')).toBeGreaterThan(-1);
    expect(view.indexOf('class="ov-status"')).toBeLessThan(view.indexOf('class="ov-figures"'));
    expect(view).toContain('<RouterLink v-if="glance.to" :to="glance.to">');
    expect(overview).toContain("statusLine({");
  });
});

describe("readable deviation map (AC2)", () => {
  const map = read("components/dashboard/DeviationMap.vue");
  it("names each row in words, hides the squares from screen readers and shows the total", () => {
    const view = template(map);
    expect(view).toContain('role="img" tabindex="0" :aria-label="row.label"');
    expect(view).toContain('aria-hidden="true"');
    expect(view).toContain('class="map-total"');
  });
  it("draws levels 1 to 3 with a pattern as well as a shade", () => {
    const css = style(map);
    for (const level of [1, 2, 3]) expect(css).toMatch(new RegExp(`\\.map-cells i\\.is-${level} \\{[^}]*background-image`));
  });
  it("adds a one-sentence summary under the map", () => {
    expect(template(read("views/OverviewView.vue"))).toContain('<p class="ov-map-summary">{{ mapSummary }}</p>');
  });
});

describe("incident header, rows and phone bar (AC3–AC6)", () => {
  const workspace = read("components/dashboard/IncidentWorkspace.vue");
  const view = template(workspace);
  const css = style(workspace);

  it("shows the incident clock in the header and duration in each row", () => {
    expect(workspace).toContain("clockText(incidentClock(incident, now.value))");
    expect(view.match(/:duration="rowLength\(incident\)"/g)).toHaveLength(2);
    expect(read("components/dashboard/IncidentRow.vue")).toContain('class="incident-row-length"');
  });

  it("keeps the head steady only on wide screens, under the top bar", () => {
    expect(css).toMatch(/@media \(min-width: 1181px\) \{\s*\.incident-steady \{ position: sticky; top: 56px;/);
    for (const id of ["finding-title", "evidence-title", "incident-record-title", "affected-title"]) expect(view).toContain(`jump('${id}')`);
  });

  it("repeats the same take and resolve buttons in a bottom bar at 640 px and below", () => {
    const bar = view.slice(view.indexOf('class="incident-phone-bar"'));
    expect(bar).toContain("emit('changeStatus', 'investigating')");
    expect(bar).toContain('@click="confirmResolve = true"');
    expect(css).toMatch(/@media \(max-width: 640px\) \{[\s\S]*\.incident-phone-bar \{ position: sticky; bottom: 0;[^}]*safe-area-inset-bottom/);
  });
});

describe("notification links lead to the action (AC7)", () => {
  it("marks the inbox link and the incident page reads and then drops the mark", () => {
    expect(read("views/NotificationsView.vue")).toContain("query: { kaynak: 'bildirim' }");
    const incidents = read("views/IncidentsView.vue");
    expect(incidents).toContain(":from-notification=\"route.query.kaynak === 'bildirim'\"");
    expect(incidents).toContain("const { kaynak: _kaynak, ...query } = route.query;");
  });

  it("moves focus only for an incident that is not resolved and only for people who can act", () => {
    const workspace = read("components/dashboard/IncidentWorkspace.vue");
    const watcher = workspace.slice(workspace.indexOf("watch(() => [props.fromNotification"), workspace.indexOf("}, { immediate: true });", workspace.indexOf("watch(() => [props.fromNotification")));
    expect(watcher).toContain('if (props.selected.status === "resolved" || props.canChangeStatus === false) return;');
    expect(watcher).toContain("(takeButton.value ?? assignButton.value)?.focus();");
  });
});

describe("overview chart separates the services (AC11)", () => {
  const chart = read("components/dashboard/ServiceLinesChart.vue");
  const view = template(chart);
  it("defaults to one row per service and keeps the combined chart as a choice", () => {
    expect(read("stores/preferences.ts")).toContain('=== "combined" ? "combined" : "rows"');
    expect(view).toContain("v-else-if=\"layout === 'rows'\"");
    expect(view).toContain(":aria-pressed=\"layout === 'combined'\"");
  });
  it("names each row in words and marks deviating minutes behind the line", () => {
    expect(view).toContain(':aria-label="copy().rowLabel(lane.service, lane.latest, lane.peak, lane.deviating)"');
    expect(view).toContain('class="lane-band"');
  });
  it("draws a card-coloured ring under each combined line so crossings stay readable", () => {
    expect(style(chart)).toMatch(/\.lines-ring \{[^}]*stroke: var\(--color-card\)/);
  });
});
