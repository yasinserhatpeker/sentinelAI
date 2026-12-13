<script setup lang="ts">
import { computed, ref } from "vue";

import { defineCopy, intlLocale } from "../../i18n";
import { usePreferencesStore } from "../../stores/preferences";
import { seriesPath } from "../../telemetry/chart-state";
import { niceMax, smoothLine, type ServiceLine } from "../../telemetry/overview-chart";

/* One line per service for the chosen measure (spec dashboard-ui-refresh → option A).
   Two layouts (spec dashboard-at-a-glance, AC11):
   - rows (default): every service in its own row on its own scale, so lines never tangle. Deviating
     minutes are amber bands behind the line; the right column shows the latest value, or the value
     under the pointer.
   - combined: every service in one chart. Services that need attention draw thicker; hovering or
     pinning a legend item fades the others.
   Lines are smoothed (one-bucket spikes dropped) and the hover shows raw values. */
const props = defineProps<{
  lines: ServiceLine[];
  colors: Record<string, string>;
  start: number;
  end: number;
  bucketMs: number;
  format: (value: number) => string;
  label: string;
  marker?: { time: number; text: string } | null;
  axis: string[];
  highlight: string[];
}>();

const copy = defineCopy({
  tr: {
    none: "Bu aralıkta ölçüm yok.",
    layout: "Grafik görünümü",
    rows: "Servis başına",
    combined: "Tek grafik",
    rowsKey: "Her servis kendi satırında ve kendi ölçeğinde. Sarı alanlar sapmalı dakikalardır.",
    combinedKey: "Kalın çizgiler sapma gösteren servislerdir. Birini öne almak için adına gelin.",
    rowLabel: (service: string, latest: string, peak: string, deviating: number) => `${service}, son değer ${latest}, en yüksek ${peak}${deviating ? `, ${deviating} sapmalı ölçüm` : ""}.`,
  },
  en: {
    none: "No measurements in this range.",
    layout: "Chart layout",
    rows: "Per service",
    combined: "One chart",
    rowsKey: "Each service in its own row, on its own scale. Amber areas are minutes with a deviation.",
    combinedKey: "Thicker lines are services with a deviation. Point at a name to bring it forward.",
    rowLabel: (service: string, latest: string, peak: string, deviating: number) => `${service}, latest ${latest}, highest ${peak}${deviating ? `, ${deviating} readings with a deviation` : ""}.`,
  },
});

const preferences = usePreferencesStore();
const layout = computed(() => preferences.chartLayout);

const width = 1000;
const height = 240;
const laneHeight = 40;
const span = computed(() => Math.max(1, props.end - props.start));
const smoothed = computed(() => props.lines.map((line) => ({ ...line, points: smoothLine(line.points) })));
const top = computed(() => niceMax(Math.max(0, ...smoothed.value.flatMap((line) => line.points.map((point) => point.value)))));
const focus = ref<string | null>(null);
const pinned = ref<string | null>(null);
const active = computed(() => focus.value ?? pinned.value);
const lit = (service: string) => (active.value ? active.value === service : props.highlight.includes(service));
const colorOf = (service: string) => props.colors[service] ?? "var(--color-line-strong)";
const dim = (service: string) => Boolean(active.value) && active.value !== service;
const x = (time: number) => ((time - props.start) / span.value) * width;
const y = (value: number) => height - (value / top.value) * (height - 8) - 2;
const hasData = computed(() => props.lines.some((line) => line.points.length));

// Highlighted lines draw last, so they sit on top.
const paths = computed(() => smoothed.value
  .map((line) => ({ service: line.service, d: seriesPath(line.points, x, y, props.bucketMs * 1.5), lit: lit(line.service) }))
  .sort((a, b) => Number(a.lit) - Number(b.lit)));
const markerLeft = computed(() => (props.marker && props.marker.time >= props.start && props.marker.time <= props.end ? (x(props.marker.time) / width) * 100 : null));
const yLabels = computed(() => [top.value, top.value / 2].map((value) => ({ value: props.format(value), top: `${((height - (value / top.value) * (height - 8) - 2) / height) * 100}%` })));

// Rows: each lane scales to its own highest value; the area under the line gives it weight.
const lanes = computed(() => smoothed.value.map((line, index) => {
  const raw = props.lines[index];
  const peak = niceMax(Math.max(0, ...line.points.map((point) => point.value)));
  const ly = (value: number) => laneHeight - (value / peak) * (laneHeight - 6) - 1;
  const d = seriesPath(line.points, x, ly, props.bucketMs * 1.5);
  // Close each connected run down to the baseline for the soft fill.
  const area = d.split("M").filter(Boolean).map((run) => {
    const coords = run.split("L");
    const first = coords[0].split(" ")[0];
    const last = coords[coords.length - 1].split(" ")[0];
    return `M${first} ${laneHeight}L${run}L${last} ${laneHeight}Z`;
  }).join("");
  const bands = raw.deviating.map((time) => ({ x: x(time - props.bucketMs / 2), w: Math.max(2, (props.bucketMs / span.value) * width) }));
  const latest = raw.points.at(-1);
  return {
    service: line.service, d, area, bands,
    latest: latest ? props.format(latest.value) : "—",
    peak: props.format(peak),
    warn: props.highlight.includes(line.service),
    deviating: raw.deviating.length,
  };
}));

const hover = ref<number | null>(null);
const plot = ref<HTMLElement | null>(null);
function move(event: PointerEvent) {
  const box = plot.value?.getBoundingClientRect();
  if (!box || !hasData.value) return;
  const share = Math.min(1, Math.max(0, (event.clientX - box.left) / box.width));
  hover.value = Math.round((props.start + share * span.value - props.start) / props.bucketMs) * props.bucketMs + props.start;
}
const valueAt = (line: ServiceLine, at: number) => {
  const point = line.points.find((item) => Math.abs(item.time - at) < props.bucketMs / 2);
  return { value: point ? props.format(point.value) : "—", warn: line.deviating.some((time) => Math.abs(time - at) < props.bucketMs / 2) };
};
const hoverTime = computed(() => (hover.value === null ? null : new Date(hover.value).toLocaleTimeString(intlLocale(), { hour: "2-digit", minute: "2-digit" })));
const hoverLeft = computed(() => (hover.value === null ? null : `${((hover.value - props.start) / span.value) * 100}%`));
const readout = computed(() => {
  if (hover.value === null) return null;
  const at = hover.value;
  const rows = [...props.lines].sort((a, b) => Number(lit(b.service)) - Number(lit(a.service))).map((line) => ({ service: line.service, ...valueAt(line, at) }));
  const share = (at - props.start) / span.value;
  return { left: `${share * 100}%`, flip: share > .7, time: hoverTime.value, rows };
});
const laneValue = (index: number) => {
  const lane = lanes.value[index];
  if (hover.value === null) return { value: lane.latest, warn: lane.warn };
  return valueAt(props.lines[index], hover.value);
};
</script>

<template>
  <div class="lines">
    <div class="lines-bar">
      <div class="lines-switch" role="group" :aria-label="copy().layout">
        <button type="button" :aria-pressed="layout === 'rows'" @click="preferences.chartLayout = 'rows'">{{ copy().rows }}</button>
        <button type="button" :aria-pressed="layout === 'combined'" @click="preferences.chartLayout = 'combined'">{{ copy().combined }}</button>
      </div>
      <p class="lines-key">{{ layout === "rows" ? copy().rowsKey : copy().combinedKey }}</p>
    </div>

    <template v-if="!hasData">
      <p class="dash-note lines-empty">{{ copy().none }}</p>
    </template>

    <div v-else-if="layout === 'rows'" class="lanes" :aria-label="label" role="group">
      <div class="lanes-head" aria-hidden="true"><span /><span /><span class="lanes-time">{{ hoverTime ?? "" }}</span></div>
      <div v-for="(lane, index) in lanes" :key="lane.service" class="lane" role="img" :aria-label="copy().rowLabel(lane.service, lane.latest, lane.peak, lane.deviating)">
        <span class="lane-name" :class="{ 'is-lit': lane.warn }"><i :style="{ background: colorOf(lane.service) }" aria-hidden="true" />{{ lane.service }}</span>
        <div :ref="index === 0 ? (el) => { plot = el as HTMLElement | null; } : undefined" class="lane-plot" aria-hidden="true">
          <svg :viewBox="`0 0 ${width} ${laneHeight}`" preserveAspectRatio="none">
            <rect v-for="(band, bandIndex) in lane.bands" :key="bandIndex" class="lane-band" :x="band.x" y="0" :width="band.w" :height="laneHeight" />
            <line class="lines-base" x1="0" :x2="width" :y1="laneHeight - .5" :y2="laneHeight - .5" vector-effect="non-scaling-stroke" />
            <path class="lane-area" :d="lane.area" :style="{ fill: colorOf(lane.service) }" />
            <path class="lane-line" :d="lane.d" :style="{ stroke: colorOf(lane.service) }" vector-effect="non-scaling-stroke" />
          </svg>
          <span class="lane-peak">{{ lane.peak }}</span>
        </div>
        <b class="lane-value" :class="{ 'is-warn': laneValue(index).warn }" aria-hidden="true">{{ laneValue(index).value }}</b>
      </div>
      <div class="lanes-hit" aria-hidden="true" @pointermove="move" @pointerleave="hover = null">
        <span v-if="markerLeft !== null && marker" class="lanes-marker" :style="{ left: `${markerLeft}%` }" />
        <span v-if="hoverLeft" class="lanes-cursor" :style="{ left: hoverLeft }" />
      </div>
    </div>

    <template v-else>
      <ul class="lines-legend">
        <li v-for="line in lines" :key="line.service">
          <button type="button" :class="{ 'is-lit': lit(line.service) }" :aria-pressed="pinned === line.service" @mouseenter="focus = line.service" @mouseleave="focus = null" @focus="focus = line.service" @blur="focus = null" @click="pinned = pinned === line.service ? null : line.service">
            <i :style="{ background: colorOf(line.service) }" aria-hidden="true" />{{ line.service }}
          </button>
        </li>
      </ul>
      <div ref="plot" class="lines-plot" role="img" :aria-label="label" @pointermove="move" @pointerleave="hover = null">
        <span v-for="item in yLabels" :key="item.top" class="lines-y" :style="{ top: item.top }">{{ item.value }}</span>
        <span v-if="markerLeft !== null && marker" class="lines-tag" :class="{ 'is-flip': markerLeft > 80 }" :style="{ left: `${markerLeft}%` }">{{ marker.text }}</span>
        <svg :viewBox="`0 0 ${width} ${height}`" preserveAspectRatio="none" aria-hidden="true">
          <line v-for="value in [0.25, 0.5, 0.75]" :key="value" class="lines-grid" x1="0" :x2="width" :y1="height * value" :y2="height * value" vector-effect="non-scaling-stroke" />
          <line class="lines-base" x1="0" :x2="width" :y1="height - 1" :y2="height - 1" vector-effect="non-scaling-stroke" />
          <template v-for="item in paths" :key="item.service">
            <path class="lines-ring" :class="{ 'is-lit': item.lit, 'is-dim': dim(item.service) }" :d="item.d" vector-effect="non-scaling-stroke" />
            <path class="lines-path" :class="{ 'is-lit': item.lit, 'is-dim': dim(item.service) }" :d="item.d" :style="{ stroke: colorOf(item.service) }" vector-effect="non-scaling-stroke" />
          </template>
          <line v-if="hover !== null" class="lines-cursor" :x1="x(hover)" :x2="x(hover)" y1="0" :y2="height" vector-effect="non-scaling-stroke" />
        </svg>
        <div v-if="readout" class="lines-readout" :class="{ 'is-flip': readout.flip }" :style="{ left: readout.left }">
          <strong>{{ readout.time }}</strong>
          <span v-for="row in readout.rows" :key="row.service"><i :style="{ background: colorOf(row.service) }" />{{ row.service }}<b :class="{ 'is-warn': row.warn }">{{ row.value }}</b></span>
        </div>
      </div>
    </template>

    <div v-if="hasData" class="lines-axis" :class="{ 'is-lanes': layout === 'rows' }" aria-hidden="true"><span v-for="item in axis" :key="item">{{ item }}</span></div>
  </div>
</template>

<style scoped>
.lines { --lane-name: 168px; --lane-value: 76px; --lane-gap: 12px; display: grid; gap: 10px; }
.lines-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; }
.lines-switch { display: inline-flex; padding: 2px; border: 1px solid var(--color-line); border-radius: var(--radius-md); }
.lines-switch button { min-height: 28px; padding: 0 10px; border: 0; border-radius: var(--radius-sm); background: none; color: var(--color-muted); font: inherit; font-size: var(--text-sm); cursor: pointer; }
.lines-switch button[aria-pressed="true"] { background: var(--color-surface-alt); color: var(--color-heading); font-weight: 600; }
.lines-switch button:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 1px; }
.lines-key { margin: 0; color: var(--color-muted); font-size: var(--text-sm); }

/* Rows layout */
.lanes { position: relative; display: grid; gap: 6px; }
.lanes-head { display: grid; grid-template-columns: var(--lane-name) 1fr var(--lane-value); gap: var(--lane-gap); min-height: 16px; }
.lanes-time { color: var(--color-heading); font-size: var(--text-xs); font-weight: 600; text-align: right; font-variant-numeric: tabular-nums; }
.lane { display: grid; grid-template-columns: var(--lane-name) 1fr var(--lane-value); align-items: center; gap: var(--lane-gap); }
.lane-name { display: inline-flex; align-items: center; gap: 8px; min-width: 0; overflow: hidden; color: var(--color-ink); font-size: var(--text-sm); text-overflow: ellipsis; white-space: nowrap; }
.lane-name.is-lit { color: var(--color-heading); font-weight: 600; }
.lane-name i { flex: none; width: 10px; height: 10px; border-radius: 50%; }
.lane-plot { position: relative; height: 40px; }
.lane-plot svg { display: block; width: 100%; height: 100%; overflow: visible; }
.lane-band { fill: var(--tint-amber-mark); opacity: .3; }
.lane-area { opacity: .14; }
.lane-line { fill: none; stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.lane-peak { position: absolute; top: -2px; left: 0; padding-right: 4px; background: var(--color-card); color: var(--color-muted); font-size: var(--text-xs); line-height: 1; font-variant-numeric: tabular-nums; }
.lane-value { color: var(--color-heading); font-size: var(--text-sm); font-weight: 600; text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.lane-value.is-warn { color: var(--tint-amber-ink); }
.lanes-hit { position: absolute; top: 0; bottom: 0; left: calc(var(--lane-name) + var(--lane-gap)); right: calc(var(--lane-value) + var(--lane-gap)); touch-action: pan-y; }
.lanes-cursor, .lanes-marker { position: absolute; top: 16px; bottom: 0; width: 0; border-left: 1px dashed var(--color-muted); pointer-events: none; }
.lanes-marker { border-left-color: var(--tint-amber-mark); }

/* Combined layout */
.lines-legend { display: flex; flex-wrap: wrap; gap: 4px 8px; margin: 0; padding: 0; list-style: none; color: var(--color-ink); font-size: var(--text-sm); }
.lines-legend button { display: inline-flex; align-items: center; gap: 6px; padding: 2px 6px; border: 0; border-radius: var(--radius-sm); background: none; color: var(--color-muted); font: inherit; font-size: var(--text-sm); cursor: pointer; }
.lines-legend button.is-lit { color: var(--color-heading); font-weight: 600; }
@media (hover: hover) { .lines-legend button:hover { background: var(--color-surface); } }
.lines-legend button[aria-pressed="true"] { background: var(--color-surface-alt); color: var(--color-heading); }
.lines-legend i { width: 14px; height: 4px; border-radius: var(--radius-sm); }
.lines-plot { position: relative; height: 240px; touch-action: pan-y; }
.lines-plot svg { display: block; width: 100%; height: 100%; overflow: visible; }
.lines-grid { stroke: var(--color-line); stroke-width: 1; }
.lines-base { stroke: var(--color-line-strong); stroke-width: 1; }
/* A card-coloured ring under each line keeps crossings readable. */
.lines-ring { fill: none; stroke: var(--color-card); stroke-width: 5; stroke-linejoin: round; stroke-linecap: round; transition: opacity 120ms ease; }
.lines-ring.is-lit { stroke-width: 6; }
.lines-path { fill: none; stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; transition: opacity 120ms ease; }
.lines-path.is-lit { stroke-width: 3; }
.lines-path.is-dim, .lines-ring.is-dim { opacity: .15; }
.lines-cursor { stroke: var(--color-muted); stroke-width: 1; stroke-dasharray: 3 3; }
.lines-y { position: absolute; left: 0; z-index: 1; padding-right: 6px; background: var(--color-card); color: var(--color-muted); font-size: var(--text-xs); line-height: 1; transform: translateY(-50%); font-variant-numeric: tabular-nums; }
.lines-tag { position: absolute; top: 4px; z-index: 1; margin-left: 6px; padding: 1px 6px; border-radius: var(--radius-sm); background: var(--tint-amber-bg); color: var(--tint-amber-ink); font-size: var(--text-xs); font-weight: 600; white-space: nowrap; }
.lines-tag.is-flip { margin-left: -6px; transform: translateX(-100%); }
.lines-readout { position: absolute; top: 8px; z-index: 2; display: grid; gap: 3px; min-width: 180px; padding: 8px 10px; border: 1px solid var(--color-line); border-radius: var(--radius-md); background: var(--color-card); box-shadow: var(--shadow-float); font-size: var(--text-xs); pointer-events: none; transform: translateX(12px); }
.lines-readout.is-flip { transform: translateX(calc(-100% - 12px)); }
.lines-readout strong { color: var(--color-heading); }
.lines-readout span { display: grid; grid-template-columns: 8px 1fr auto; align-items: center; gap: 6px; color: var(--color-ink); }
.lines-readout i { width: 8px; height: 3px; border-radius: var(--radius-sm); }
.lines-readout b { color: var(--color-heading); font-variant-numeric: tabular-nums; }
.lines-readout b.is-warn { color: var(--tint-amber-ink); }

.lines-axis { display: flex; justify-content: space-between; color: var(--color-muted); font-size: var(--text-xs); font-variant-numeric: tabular-nums; }
.lines-axis.is-lanes { margin-left: calc(var(--lane-name) + var(--lane-gap)); margin-right: calc(var(--lane-value) + var(--lane-gap)); }
.lines-empty { padding: 40px 0; text-align: center; }

@media (prefers-reduced-motion: reduce) { .lines-path, .lines-ring { transition: none; } }
:global(.dash-still) .lines-path, :global(.dash-still) .lines-ring { transition: none; }

/* Phone: name and value on one line, the line full width under them. */
@media (max-width: 640px) {
  .lanes-head { grid-template-columns: 1fr auto; }
  .lanes-head span:first-child { display: none; }
  .lane { grid-template-columns: 1fr auto; grid-template-areas: "name value" "plot plot"; row-gap: 2px; }
  .lane-name { grid-area: name; }
  .lane-value { grid-area: value; }
  .lane-plot { grid-area: plot; }
  .lanes-hit { left: 0; right: 0; }
  .lines-axis.is-lanes { margin: 0; }
}
</style>
