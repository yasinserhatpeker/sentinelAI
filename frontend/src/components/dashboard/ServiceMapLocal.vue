<script setup lang="ts">
import { computed, ref } from "vue";

import { defineCopy } from "../../i18n";
import { serviceGlyph } from "../../telemetry/service-view";
import type { OverviewService } from "../../telemetry/types";
import StatusGlyph from "./StatusGlyph.vue";

/* The service's neighbourhood (spec service-page-insights, AC6): callers on the left, this service in
   the middle, the services it calls on the right. Each neighbour shows its status and links to its
   page. More than six on a side fold into "+N daha"; the columns stack on a phone. */
const props = defineProps<{ service: string; callers: string[]; callees: string[]; statuses: Record<string, OverviewService["status"]> }>();

const LIMIT = 6;
const copy = defineCopy({
  tr: { callers: "Bu servisi çağıranlar", callees: "Bu servisin çağırdıkları", none: "Yok", more: (count: number) => `+${count} daha`, self: "Bu servis" },
  en: { callers: "Calls this service", callees: "Called by this service", none: "None", more: (count: number) => `+${count} more`, self: "This service" },
});

const openCallers = ref(false);
const openCallees = ref(false);
const glyph = (name: string) => serviceGlyph(props.statuses[name] ?? "unknown");
const shown = (list: string[], open: boolean) => (open ? list : list.slice(0, LIMIT));
const callerList = computed(() => shown(props.callers, openCallers.value));
const calleeList = computed(() => shown(props.callees, openCallees.value));
</script>

<template>
  <div class="map">
    <div class="map-side">
      <h3 class="map-label">{{ copy().callers }}</h3>
      <ul v-if="callers.length" class="map-list">
        <li v-for="name in callerList" :key="name">
          <RouterLink class="map-node" :to="{ name: 'service', params: { name } }"><span class="map-name">{{ name }}</span><StatusGlyph :kind="glyph(name).kind" :label="glyph(name).label" /></RouterLink>
        </li>
        <li v-if="callers.length > LIMIT && !openCallers"><button type="button" class="dash-link" @click="openCallers = true">{{ copy().more(callers.length - LIMIT) }}</button></li>
      </ul>
      <p v-else class="map-none">{{ copy().none }}</p>
    </div>
    <span class="map-arrow" aria-hidden="true">→</span>
    <div class="map-self">
      <h3 class="map-label">{{ copy().self }}</h3>
      <span class="map-node is-self"><span class="map-name">{{ service }}</span><StatusGlyph :kind="glyph(service).kind" :label="glyph(service).label" /></span>
    </div>
    <span class="map-arrow" aria-hidden="true">→</span>
    <div class="map-side">
      <h3 class="map-label">{{ copy().callees }}</h3>
      <ul v-if="callees.length" class="map-list">
        <li v-for="name in calleeList" :key="name">
          <RouterLink class="map-node" :to="{ name: 'service', params: { name } }"><span class="map-name">{{ name }}</span><StatusGlyph :kind="glyph(name).kind" :label="glyph(name).label" /></RouterLink>
        </li>
        <li v-if="callees.length > LIMIT && !openCallees"><button type="button" class="dash-link" @click="openCallees = true">{{ copy().more(callees.length - LIMIT) }}</button></li>
      </ul>
      <p v-else class="map-none">{{ copy().none }}</p>
    </div>
  </div>
</template>

<style scoped>
.map { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr) auto minmax(0, 1fr); align-items: center; gap: 12px; }
.map-side, .map-self { display: grid; align-content: start; gap: 8px; min-width: 0; }
.map-label { margin: 0; color: var(--color-muted); font-size: var(--text-xs); font-weight: 600; }
.map-list { display: grid; gap: 6px; margin: 0; padding: 0; list-style: none; }
.map-node { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-width: 0; padding: 8px 10px; border: 1px solid var(--color-line); border-radius: var(--radius-md); background: var(--color-card); color: var(--color-ink); font-size: var(--text-sm); font-weight: 600; text-decoration: none; }
@media (hover: hover) { a.map-node:hover { border-color: var(--color-line-strong); } }
a.map-node:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
.map-node.is-self { border-color: var(--select-mark); background: var(--select-bg); color: var(--select-ink); }
.map-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.map-none { margin: 0; color: var(--color-muted); font-size: var(--text-sm); }
.map-arrow { color: var(--color-muted); font-size: var(--text-lg); }
@media (max-width: 760px) {
  .map { grid-template-columns: 1fr; }
  .map-arrow { justify-self: center; transform: rotate(90deg); }
}
</style>
