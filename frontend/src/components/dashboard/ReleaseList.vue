<script setup lang="ts">
import { defineCopy, intlLocale } from "../../i18n";
import { relativeWhen } from "../../incidents/duration";
import { releaseSentence, type Release } from "../../telemetry/insights";
import StatusPill, { type PillTone } from "./StatusPill.vue";

/* "Sürümler" (spec service-page-insights, AC2): the last releases of the service, newest first, each
   with a before-and-after sentence over 30 minutes on each side. */
defineProps<{ releases: Release[]; now: number }>();

const copy = defineCopy({
  tr: {
    verdict: { steady: "Değişiklik yok", worse: "Kötüleşti", better: "İyileşti", not_enough_data: "Veri yetersiz", too_recent: "Yeni" },
    commit: (value: string) => `commit ${value}`,
    note: "Her sürüm, yayından önceki ve sonraki 30 dakikayla karşılaştırılır.",
  },
  en: {
    verdict: { steady: "No change", worse: "Worse", better: "Better", not_enough_data: "Not enough data", too_recent: "New" },
    commit: (value: string) => `commit ${value}`,
    note: "Each release is compared with the 30 minutes before and after it went out.",
  },
});

const tones: Record<Release["verdict"], PillTone> = { steady: "green", worse: "amber", better: "blue", not_enough_data: "grey", too_recent: "grey" };
const clock = (iso: string) => new Date(iso).toLocaleString(intlLocale(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
</script>

<template>
  <div class="releases">
    <p class="dash-note">{{ copy().note }}</p>
    <ol class="releases-list">
      <li v-for="release in releases" :key="release.id" class="release">
        <div class="release-head">
          <strong class="release-version">{{ release.deployment_id }}</strong>
          <StatusPill :tone="tones[release.verdict]" :label="copy().verdict[release.verdict]" />
          <time class="release-when" :datetime="release.deployed_at" :title="clock(release.deployed_at)">{{ relativeWhen(release.deployed_at, now) }}</time>
        </div>
        <p class="release-sentence">{{ releaseSentence(release) }}</p>
        <p v-if="release.description || release.commit" class="release-meta">
          <span v-if="release.description">{{ release.description }}</span>
          <code v-if="release.commit">{{ copy().commit(release.commit) }}</code>
        </p>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.releases { display: grid; gap: 10px; }
.releases-list { display: grid; gap: 0; margin: 0; padding: 0; list-style: none; }
.release { display: grid; gap: 4px; padding: 12px 0; border-top: 1px solid var(--color-line); }
.release:first-child { border-top: 0; padding-top: 0; }
.release-head { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; }
.release-version { color: var(--color-heading); font-size: var(--text-sm); }
.release-when { margin-left: auto; color: var(--color-muted); font-size: var(--text-sm); font-variant-numeric: tabular-nums; }
.release-sentence { margin: 0; color: var(--color-ink); font-size: var(--text-sm); }
.release-meta { display: flex; flex-wrap: wrap; gap: 4px 10px; margin: 0; color: var(--color-muted); font-size: var(--text-xs); }
.release-meta code { font-size: var(--text-xs); }
</style>
