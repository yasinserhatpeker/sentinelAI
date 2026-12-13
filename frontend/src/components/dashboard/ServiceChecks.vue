<script setup lang="ts">
import { computed, ref } from "vue";

import { defineCopy } from "../../i18n";
import { checkName, checkSentence, type ChecksResponse } from "../../telemetry/insights";
import StatusPill from "./StatusPill.vue";

/* "Kontroller" (spec service-page-insights, AC7–AC8): one plain row per signal the service sends.
   A row reads "farklı" only when detection named that signal in the window; no new thresholds.
   The single-copy note can be hidden in this browser. */
const props = defineProps<{ service: string; checks: ChecksResponse }>();

const HIDDEN_KEY = "sentinel-single-copy-hidden";
const copy = defineCopy({
  tr: {
    flagged: "Farklı", ok: "Normal",
    unattributed: (minutes: number) => `Bu aralıkta ${minutes} dakika boyunca servis genel olarak farklıydı, tek bir ölçüme bağlanamadı.`,
    single: "Bu servis tek kopya çalışıyor. Bu kopya durursa servis de durur.",
    hide: "Bu notu gizle",
  },
  en: {
    flagged: "Different", ok: "Normal",
    unattributed: (minutes: number) => `For ${minutes} minutes in this range the service behaved differently overall, without one measurement to point to.`,
    single: "This service runs as a single copy. If that copy stops, the service stops.",
    hide: "Hide this note",
  },
});

function readHidden(): string[] {
  try { return JSON.parse(window.localStorage.getItem(HIDDEN_KEY) ?? "[]") as string[]; } catch { return []; }
}
const hidden = ref(readHidden());
// A count that stayed at zero and is usually zero (an empty queue, no failed tasks) says nothing.
const rows = computed(() => props.checks.results.filter((check) => check.flagged || check.unit !== "count" || check.value > 0 || (check.usual ?? 0) > 0));
const showSingle = computed(() => props.checks.instance_count === 1 && !hidden.value.includes(props.service));
function hideSingle() {
  hidden.value = [...new Set([...hidden.value, props.service])];
  try { window.localStorage.setItem(HIDDEN_KEY, JSON.stringify(hidden.value)); } catch { /* storage blocked */ }
}
</script>

<template>
  <div class="checks">
    <p v-if="showSingle" class="dash-notice checks-single" role="note">
      <span>{{ copy().single }}</span>
      <button type="button" class="dash-link" @click="hideSingle">{{ copy().hide }}</button>
    </p>
    <p v-if="checks.unattributed_minutes" class="checks-unattributed">{{ copy().unattributed(checks.unattributed_minutes) }}</p>
    <ul class="checks-list">
      <li v-for="check in rows" :key="check.signal" class="check">
        <span class="check-name">{{ checkName(check.signal) }}</span>
        <StatusPill :tone="check.flagged ? 'amber' : 'green'" :label="check.flagged ? copy().flagged : copy().ok" />
        <span class="check-sentence">{{ checkSentence(check) }}</span>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.checks { display: grid; gap: 10px; }
.checks-single { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px 12px; margin: 0; }
.checks-unattributed { margin: 0; padding: 8px 12px; border-left: 3px solid var(--tint-amber-mark); background: var(--tint-amber-bg); color: var(--tint-amber-ink); font-size: var(--text-sm); border-radius: var(--radius-sm); }
.checks-list { display: grid; margin: 0; padding: 0; list-style: none; }
.check { display: grid; grid-template-columns: 140px auto minmax(0, 1fr); align-items: center; gap: 12px; padding: 10px 0; border-top: 1px solid var(--color-line); }
.check:first-child { border-top: 0; }
.check-name { color: var(--color-heading); font-size: var(--text-sm); font-weight: 600; }
.check-sentence { color: var(--color-ink); font-size: var(--text-sm); }
@media (max-width: 640px) {
  .check { grid-template-columns: 1fr auto; gap: 4px 10px; }
  .check-sentence { grid-column: 1 / -1; }
}
</style>
