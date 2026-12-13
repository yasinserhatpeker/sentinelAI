<script setup lang="ts">
/**
 * One story beside a drawn product view, in the same card as LandingCapability.
 * kind "incident": two services that broke together, one incident. kind "normal": one service
 * against its own normal, with the release that came just before. Static.
 */
const props = defineProps<{ id: string; tint: number; title: string; body: string; kind: "incident" | "normal"; visual: { label: string; head: string; badge?: string; legend: string; time: string }; reverse?: boolean }>();
</script>

<template>
  <article class="landing-capability grid overflow-hidden rounded-3xl border border-line bg-card lg:grid-cols-2" :aria-labelledby="props.id">
    <div class="flex items-center justify-center p-6 sm:p-10" :class="[`landing-tint-${props.tint}`, { 'lg:order-2': props.reverse }]">
      <div class="story-view" role="img" :aria-label="props.visual.label">
        <div class="story-head"><span>{{ props.visual.head }}</span><span v-if="props.visual.badge" class="story-badge">{{ props.visual.badge }}</span></div>
        <svg v-if="props.kind === 'incident'" viewBox="0 0 600 140" preserveAspectRatio="none" aria-hidden="true">
          <rect x="250" y="0" width="120" height="140" class="band" />
          <path d="M0 100 C80 96 160 104 250 98 C275 40 300 50 330 70 S420 100 600 98" class="off" />
          <path d="M0 120 C100 116 200 124 280 118 C300 96 330 104 360 112 S480 120 600 118" class="watch" />
        </svg>
        <svg v-else viewBox="0 0 600 140" preserveAspectRatio="none" aria-hidden="true">
          <path d="M0 104 C60 100 120 108 180 102 S300 106 360 100 S480 104 600 102" class="normal" />
          <path d="M0 102 C60 98 120 106 180 100 S280 98 330 96 C350 44 380 54 400 74 S500 98 600 98" class="off" />
          <line x1="330" y1="0" x2="330" y2="140" class="release" />
        </svg>
        <div class="story-foot"><span>{{ props.visual.legend }}</span><span class="mono">{{ props.visual.time }}</span></div>
      </div>
    </div>
    <div class="flex flex-col justify-center p-8 sm:p-12 lg:p-16">
      <h3 :id="props.id" class="text-[clamp(26px,2.6vw,36px)] leading-[1.1] font-normal tracking-[-.035em] text-heading">{{ props.title }}</h3>
      <p class="mt-5 max-w-[480px] text-base leading-[1.7] text-muted">{{ props.body }}</p>
    </div>
  </article>
</template>

<style scoped>
.story-view { box-sizing: border-box; display: flex; width: 100%; max-width: 560px; flex-direction: column; gap: 14px; padding: 22px; border: 1px solid var(--color-line); border-radius: 12px; background: var(--color-card); box-shadow: 0 24px 48px -24px rgba(10, 20, 35, .35); }
.story-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; color: var(--color-heading); font-size: 16px; font-weight: 500; }
.story-badge { flex-shrink: 0; padding: 4px 10px; border-radius: 999px; background: color-mix(in srgb, var(--color-brand) 14%, transparent); color: var(--color-warn-ink); font-size: 12px; font-weight: 600; }
:global(.dark) .story-badge { color: #ff8a66; }
.story-view svg { display: block; width: 100%; height: 140px; }
.story-foot { display: flex; justify-content: space-between; gap: 12px; color: var(--color-muted); font-size: 13px; }
.mono { font-family: var(--font-mono); }
.band { fill: var(--color-brand); fill-opacity: .1; }
.off { fill: none; stroke: var(--color-brand); stroke-width: 2.4; vector-effect: non-scaling-stroke; }
.watch { fill: none; stroke: var(--color-focus); stroke-width: 2; vector-effect: non-scaling-stroke; }
.normal { fill: none; stroke: var(--color-line-strong); stroke-width: 1.6; stroke-dasharray: 4 5; vector-effect: non-scaling-stroke; }
.release { stroke: var(--color-focus); stroke-dasharray: 3 4; vector-effect: non-scaling-stroke; }
</style>
