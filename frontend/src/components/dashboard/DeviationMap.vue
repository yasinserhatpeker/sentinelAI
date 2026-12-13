<script setup lang="ts">
import { computed } from "vue";

import { defineCopy } from "../../i18n";
import { cellLevel, rowSummary } from "../../telemetry/overview-chart";

/* Deviation map (spec dashboard-ui-refresh → option A): one row per service, one square per time slice.
   Darker squares hold more deviating minutes. Each row links to its service.
   Spec dashboard-at-a-glance, item 16: the levels differ by pattern as well as shade, every row ends
   with its total in words, and the squares are one focusable image whose name lists the spans. */
const props = defineProps<{
  rows: Array<{ service: string; counts: number[] }>;
  cellMinutes: number;
  cellTitle: (index: number, minutes: number) => string;
  start: number;
  clock: (time: number) => string;
}>();

const copy = defineCopy({
  tr: {
    total: (minutes: number) => (minutes ? `${minutes} dk sapma` : "sapma yok"),
    label: (service: string, total: number, spans: string) => (total ? `${service}, toplam ${total} dakika sapma. ${spans}.` : `${service}, bu aralıkta sapma yok.`),
    span: (from: string, to: string, minutes: number) => `${from}–${to}, ${minutes} dakika`,
  },
  en: {
    total: (minutes: number) => (minutes ? `${minutes} min deviation` : "no deviation"),
    label: (service: string, total: number, spans: string) => (total ? `${service}, ${total} minutes of deviation in total. ${spans}.` : `${service}, no deviation in this range.`),
    span: (from: string, to: string, minutes: number) => `${from}–${to}, ${minutes} minutes`,
  },
});

const described = computed(() => props.rows.map((row) => {
  const summary = rowSummary(row.counts, props.cellMinutes, props.start);
  const spans = summary.spans.map((span) => copy().span(props.clock(span.from), props.clock(span.to), span.minutes)).join(", ");
  return { ...row, total: summary.total, label: copy().label(row.service, summary.total, spans) };
}));
</script>

<template>
  <div class="map">
    <div v-for="row in described" :key="row.service" class="map-row">
      <RouterLink class="map-name" :to="{ name: 'service', params: { name: row.service } }" :title="row.service">{{ row.service }}</RouterLink>
      <div class="map-cells" role="img" tabindex="0" :aria-label="row.label" :style="{ gridTemplateColumns: `repeat(${row.counts.length}, minmax(0, 1fr))` }">
        <i v-for="(minutes, index) in row.counts" :key="index" :class="`is-${cellLevel(minutes, cellMinutes)}`" :title="cellTitle(index, minutes)" aria-hidden="true" />
      </div>
      <span class="map-total" :class="{ 'is-quiet': !row.total }" aria-hidden="true">{{ copy().total(row.total) }}</span>
    </div>
  </div>
</template>

<style scoped>
.map { display: grid; gap: 6px; }
.map-row { display: grid; grid-template-columns: minmax(90px, 150px) minmax(0, 1fr) minmax(64px, auto); align-items: center; gap: 12px; }
.map-name { overflow: hidden; color: var(--color-heading); font-size: var(--text-sm); font-weight: 500; text-decoration: none; text-overflow: ellipsis; white-space: nowrap; }
@media (hover: hover) { .map-name:hover { color: var(--color-link); text-decoration: underline; } }
.map-cells { display: grid; gap: 2px; border-radius: var(--radius-sm); }
.map-cells:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
.map-cells i { height: 18px; border-radius: var(--radius-sm); background-color: var(--tint-grey-bg); }
/* Shade and pattern together: sparse dots, dense dots, stripes, solid. */
.map-cells i.is-1 {
  background-color: color-mix(in srgb, var(--tint-amber-mark) 25%, var(--color-card));
  background-image: radial-gradient(circle, var(--tint-amber-ink) 1px, transparent 1.5px);
  background-size: 6px 6px;
}
.map-cells i.is-2 {
  background-color: color-mix(in srgb, var(--tint-amber-mark) 50%, var(--color-card));
  background-image: radial-gradient(circle, var(--tint-amber-ink) 1px, transparent 1.5px);
  background-size: 3px 3px;
}
.map-cells i.is-3 {
  background-color: var(--tint-amber-mark);
  background-image: repeating-linear-gradient(135deg, var(--color-card) 0 1px, transparent 1px 4px);
}
.map-cells i.is-4 { background-color: color-mix(in srgb, var(--tint-amber-mark) 70%, #5c2a06); }
.map-total { color: var(--color-heading); font-size: var(--text-sm); font-variant-numeric: tabular-nums; white-space: nowrap; }
.map-total.is-quiet { color: var(--color-muted); }
@media (max-width: 640px) {
  .map-row { grid-template-columns: minmax(0, 1fr) auto; }
  .map-cells { grid-column: 1 / -1; grid-row: 2; }
}
</style>
