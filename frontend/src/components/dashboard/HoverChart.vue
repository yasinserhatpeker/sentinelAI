<script setup lang="ts">
import { defineCopy, intlLocale } from "../../i18n";
import { computed, ref } from "vue";

import { useSharedCursor } from "../../composables/shared-cursor";
import { seriesPath, type ChartPoint } from "../../telemetry/chart-state";
import { dragWindow, type CustomWindow, type ReleaseMark } from "../../telemetry/service-window";

/**
 * Service chart: one line, the normal band and flagged minutes. Pointer or arrow keys
 * show a read-out with the time and whether that value sat inside the normal range.
 * An optional `reference` series (yesterday, already shifted) is drawn dashed under it.
 * Spec service-page-insights: charts with the same `cursorGroup` share one cursor (AC4),
 * `releases` draw thin marks named in the read-out (AC1), and `selectable` turns a mouse drag
 * into a `select` window (AC5).
 */
const props = defineProps<{ points: ChartPoint[]; start: number; end: number; band: { low: number; high: number } | null; flagged: number[]; label: string; format: (value: number) => string; mark?: number | null; reference?: ChartPoint[] | null; bucketMs?: number; cursorGroup?: string; releases?: ReleaseMark[]; selectable?: boolean }>();
const emit = defineEmits<{ select: [window: CustomWindow] }>();

const width = 800;
const height = 160;
const pad = 8;
const shared = useSharedCursor(props.cursorGroup);
const localCursor = ref<number | null>(null);
const cursorTime = computed({ get: () => (props.cursorGroup ? shared.value : localCursor.value), set: (value) => { if (props.cursorGroup) shared.value = value; else localCursor.value = value; } });
const halfBucket = computed(() => (props.bucketMs ?? 60_000) / 2);
const hover = computed(() => {
  const time = cursorTime.value;
  if (time === null || !props.points.length) return null;
  const index = nearest(time);
  return Math.abs(props.points[index]!.time - time) <= Math.max(halfBucket.value, 30_000) ? index : null;
});
const releasesInView = computed(() => (props.releases ?? []).filter((item) => item.time >= props.start && item.time <= props.end));
const maxValue = computed(() => Math.max(1, ...props.points.map((point) => point.value), ...(props.reference ?? []).map((point) => point.value), props.band?.high ?? 0) * 1.15);
const x = (time: number) => ((time - props.start) / Math.max(1, props.end - props.start)) * width;
const y = (value: number) => height - pad - (value / maxValue.value) * (height - pad * 2);
const line = computed(() => {
  const gap = props.points.length > 1 ? ((props.end - props.start) / props.points.length) * 3 : Infinity;
  return seriesPath(props.points, x, y, gap);
});
const referenceInView = computed(() => (props.reference ?? []).filter((point) => point.time >= props.start && point.time <= props.end));
const referenceLine = computed(() => seriesPath(referenceInView.value, x, y, (props.bucketMs ?? 60_000) * 1.5));
const flaggedSet = computed(() => new Set(props.flagged));
const flaggedPoints = computed(() => props.points.filter((point) => flaggedSet.value.has(point.time)));
const current = computed(() => (hover.value === null ? null : props.points[hover.value] ?? null));
function yesterdayAt(time: number): string | null {
  if (!referenceInView.value.length) return null;
  const half = (props.bucketMs ?? 60_000) / 2;
  const match = referenceInView.value.find((point) => Math.abs(point.time - time) <= half);
  return match ? copy().yesterday(props.format(match.value)) : copy().yesterdayNone;
}
const readout = computed(() => {
  const point = current.value;
  if (!point) return null;
  const high = props.band ? point.value > props.band.high : false;
  return {
    left: `${(x(point.time) / width) * 100}%`,
    flip: x(point.time) / width > 0.72,
    time: new Date(point.time).toLocaleString(intlLocale(), { hour: "2-digit", minute: "2-digit", day: "numeric", month: "short" }),
    value: props.format(point.value),
    state: flaggedSet.value.has(point.time) ? copy().flagged : high ? copy().above : copy().within,
    warn: high || flaggedSet.value.has(point.time),
    yesterday: yesterdayAt(point.time),
    releases: releasesInView.value.filter((item) => Math.abs(item.time - point.time) <= Math.max(halfBucket.value, 60_000)).map((item) => copy().release(item.label, new Date(item.time).toLocaleTimeString(intlLocale(), { hour: "2-digit", minute: "2-digit" }))),
  };
});
const summary = computed(() => {
  const last = props.points.at(-1);
  const t = copy();
  const band = props.band ? t.band(props.format(props.band.low), props.format(props.band.high)) : "";
  const releases = releasesInView.value.length ? ` ${t.releases(releasesInView.value.length)}` : "";
  return `${props.label}. ${last ? t.last(props.format(last.value)) : t.noData} ${band} ${t.marked(props.flagged.length)}${releases}`;
});

function nearest(time: number) {
  let best = 0;
  props.points.forEach((point, index) => { if (Math.abs(point.time - time) < Math.abs(props.points[best]!.time - time)) best = index; });
  return best;
}
function timeAt(event: PointerEvent) {
  const rect = (event.currentTarget as HTMLElement).getBoundingClientRect();
  const ratio = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
  return props.start + ratio * (props.end - props.start);
}
function move(event: PointerEvent) {
  if (!props.points.length) return;
  const time = timeAt(event);
  cursorTime.value = props.points[nearest(time)]!.time;
  if (drag.value) drag.value = { ...drag.value, to: time };
}
function step(by: number) {
  if (!props.points.length) return;
  const index = Math.min(props.points.length - 1, Math.max(0, (hover.value ?? props.points.length - 1) + by));
  cursorTime.value = props.points[index]!.time;
}
function leave() {
  cursorTime.value = null;
  drag.value = null;
}

// Drag-select: mouse only, so touch keeps scrolling the page.
const drag = ref<{ from: number; to: number } | null>(null);
function down(event: PointerEvent) {
  if (!props.selectable || event.pointerType !== "mouse" || event.button !== 0) return;
  drag.value = { from: timeAt(event), to: timeAt(event) };
}
function up() {
  const current = drag.value;
  drag.value = null;
  if (!current) return;
  const window = dragWindow(current.from, current.to);
  if (window) emit("select", window);
}
const dragBand = computed(() => {
  if (!drag.value) return null;
  const from = x(Math.min(drag.value.from, drag.value.to));
  return { x: from, width: Math.max(1, x(Math.max(drag.value.from, drag.value.to)) - from) };
});

const copy = defineCopy({
  tr: {
    yesterday: (value: string) => `Dün bu saatte ${value}`, yesterdayNone: "Dün bu saatte veri yok",
    flagged: "Sentinel fark etti", above: "Normalin üstünde", within: "Normal aralıkta",
    band: (low: string, high: string) => `Normal aralık ${low}–${high}.`,
    last: (value: string) => `Son değer ${value}.`, noData: "Veri yok.",
    marked: (count: number) => `${count} dakika işaretli.`,
    release: (version: string, time: string) => `Yeni sürüm · ${version} · ${time}`,
    releases: (count: number) => `Bu aralıkta ${count} yeni sürüm var.`,
  },
  en: {
    yesterday: (value: string) => `${value} at this time yesterday`, yesterdayNone: "No data at this time yesterday",
    flagged: "Noticed by Sentinel", above: "Above normal", within: "Within normal range",
    band: (low: string, high: string) => `Normal range ${low}–${high}.`,
    last: (value: string) => `Latest value ${value}.`, noData: "No data.",
    marked: (count: number) => (count === 1 ? "1 minute flagged." : `${count} minutes flagged.`),
    release: (version: string, time: string) => `New release · ${version} · ${time}`,
    releases: (count: number) => (count === 1 ? "1 new release in this range." : `${count} new releases in this range.`),
  },
});
</script>

<template>
  <div class="hover-chart" tabindex="0" role="img" :aria-label="summary" @pointermove="move" @pointerleave="leave" @pointerdown="down" @pointerup="up" @keydown.left.prevent="step(-1)" @keydown.right.prevent="step(1)" @focus="step(0)" @blur="leave" :class="{ 'is-selectable': selectable }">
    <svg :viewBox="`0 0 ${width} ${height}`" preserveAspectRatio="none" aria-hidden="true">
      <rect v-if="band" class="hc-band" x="0" :width="width" :y="y(band.high)" :height="Math.max(2, y(band.low) - y(band.high))" />
      <rect v-if="dragBand" class="hc-drag" :x="dragBand.x" y="0" :width="dragBand.width" :height="height" />
      <line v-for="item in releasesInView" :key="`${item.time}-${item.label}`" class="hc-release" :x1="x(item.time)" :x2="x(item.time)" y1="0" :y2="height" vector-effect="non-scaling-stroke" />
      <line v-if="mark" class="hc-mark" :x1="x(mark)" :x2="x(mark)" y1="0" :y2="height" vector-effect="non-scaling-stroke" />
      <path v-if="referenceLine" class="hc-reference" :d="referenceLine" vector-effect="non-scaling-stroke" />
      <path class="hc-line" :d="line" vector-effect="non-scaling-stroke" />
      <circle v-for="point in flaggedPoints" :key="point.time" class="hc-flag" :cx="x(point.time)" :cy="y(point.value)" r="4" vector-effect="non-scaling-stroke" />
      <line v-if="current" class="hc-cursor" :x1="x(current.time)" :x2="x(current.time)" y1="0" :y2="height" vector-effect="non-scaling-stroke" />
    </svg>
    <div v-if="readout" class="hc-readout" :class="{ 'is-flip': readout.flip }" :style="{ left: readout.left }">
      <strong>{{ readout.time }}</strong><span>{{ readout.value }}</span><span :class="{ 'is-warn': readout.warn }">{{ readout.state }}</span><span v-if="readout.yesterday">{{ readout.yesterday }}</span><span v-for="item in readout.releases" :key="item" class="is-release">{{ item }}</span>
    </div>
  </div>
</template>

<style scoped>
.hover-chart { position: relative; height: 160px; cursor: crosshair; border-radius: var(--radius-md); }
.hover-chart svg { display: block; width: 100%; height: 100%; }
.hc-band { fill: color-mix(in srgb, var(--color-primary) 10%, transparent); }
.hc-line { fill: none; stroke: var(--color-primary); stroke-width: 2; stroke-linejoin: round; }
.hc-reference { fill: none; stroke: var(--color-muted); stroke-width: 1.5; stroke-dasharray: 5 4; opacity: .85; }
.hc-flag { fill: var(--color-warn); stroke: var(--color-card); stroke-width: 1.5; }
.hc-mark { stroke: var(--color-warn); stroke-width: 1.5; stroke-dasharray: 4 4; }
.hc-release { stroke: var(--tint-violet-mark); stroke-width: 1.5; }
.hc-drag { fill: color-mix(in srgb, var(--color-focus) 16%, transparent); }
.hover-chart.is-selectable { user-select: none; }
.hc-readout .is-release { color: var(--tint-violet-ink); font-weight: 600; }
.hc-cursor { stroke: var(--color-heading); stroke-width: 1; opacity: .5; }
.hc-readout { position: absolute; top: 6px; display: grid; gap: 2px; padding: 8px 10px; border-radius: var(--radius-md); background: var(--color-card); border: 1px solid var(--color-line); box-shadow: var(--shadow-float); color: var(--color-heading); font-size: var(--text-xs); white-space: nowrap; pointer-events: none; transform: translateX(10px); animation: dash-pop 160ms ease; }
.hc-readout.is-flip { transform: translateX(calc(-100% - 10px)); }
.hc-readout span { color: var(--color-muted); }
.hc-readout .is-warn { color: var(--tint-amber-ink); }
</style>
