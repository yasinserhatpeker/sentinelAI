<script setup lang="ts">
/**
 * Three product views drawn in the page (not pictures), stacked and tilted under the hero:
 * the overview line that is off its normal, the incident timeline and the service list.
 * Static, follows the theme through tokens; on narrow screens only the overview shows, flat.
 */
export interface LandingScreensCopy {
  label: string; overview: string; offNormal: string; timeline: string; services: string;
  events: readonly { time: string; text: string; hot?: boolean }[];
  rows: readonly { name: string; state: string; tone: "off" | "watch" | "ok" }[];
}
const props = defineProps<{ copy: LandingScreensCopy }>();
</script>

<template>
  <div class="screens" role="img" :aria-label="props.copy.label">
    <div class="screens-stack">
      <div class="screen screen--overview">
        <div class="screen-head"><span>{{ props.copy.overview }}</span><span class="mono">14:05</span></div>
        <p class="screen-title"><span class="hot">checkout</span> {{ props.copy.offNormal }}</p>
        <svg viewBox="0 0 560 190" preserveAspectRatio="none" aria-hidden="true">
          <rect x="330" y="0" width="80" height="190" class="band" />
          <path d="M0 46 C60 40 120 52 180 44 S300 40 360 46 S480 42 560 44" class="quiet" />
          <path d="M0 112 C60 106 120 118 180 110 S300 114 330 108 C350 52 370 62 390 84 S470 114 560 110" class="off" />
          <path d="M0 166 C80 161 160 171 240 163 S400 169 560 165" class="quiet" />
        </svg>
      </div>
      <div class="screen screen--timeline">
        <span class="screen-head">{{ props.copy.timeline }}</span>
        <dl class="events">
          <template v-for="event in props.copy.events" :key="event.time">
            <dt class="mono" :class="{ hot: event.hot }">{{ event.time }}</dt>
            <dd :class="{ strong: event.hot }">{{ event.text }}</dd>
          </template>
        </dl>
      </div>
      <div class="screen screen--services">
        <span class="screen-head">{{ props.copy.services }}</span>
        <dl class="rows">
          <template v-for="row in props.copy.rows" :key="row.name">
            <dt :class="{ strong: row.tone === 'off' }">{{ row.name }}</dt>
            <dd :class="`tone-${row.tone}`">{{ row.state }}</dd>
          </template>
        </dl>
      </div>
    </div>
  </div>
</template>

<style scoped>
.screens { position: relative; width: 100%; max-width: 1080px; height: 600px; margin-inline: auto; perspective: 2400px; }
.screens-stack { position: absolute; inset: 0; transform: rotateX(28deg) rotateY(-14deg) rotateZ(4deg); transform-origin: 50% 30%; transform-style: preserve-3d; }
.screen { position: absolute; box-sizing: border-box; display: flex; flex-direction: column; gap: 12px; padding: 20px; border: 1px solid var(--color-line); border-radius: 14px; background: var(--color-card); box-shadow: 0 40px 80px -24px rgba(10, 12, 16, .35); text-align: left; }
.screen--overview { left: 12%; top: 20px; width: 600px; height: 360px; }
.screen--timeline { left: 56%; top: 200px; width: 360px; transform: translateZ(60px); }
.screen--services { left: 2%; top: 330px; width: 330px; transform: translateZ(30px); }
.screen-head { display: flex; justify-content: space-between; color: var(--color-muted); font-size: 12px; }
.screen-title { margin: 0; color: var(--color-heading); font-size: 22px; font-weight: 500; letter-spacing: -.01em; }
.screen svg { display: block; width: 100%; height: 190px; }
.mono { font-family: var(--font-mono); }
.hot { color: var(--color-brand); }
.strong { color: var(--color-heading); }
.band { fill: var(--color-brand); fill-opacity: .1; }
.quiet { fill: none; stroke: var(--color-line-strong); stroke-width: 2; opacity: .6; vector-effect: non-scaling-stroke; }
.off { fill: none; stroke: var(--color-brand); stroke-width: 2.4; vector-effect: non-scaling-stroke; }
.events, .rows { display: grid; margin: 0; font-size: 13px; line-height: 1.4; color: var(--color-ink); }
.events { grid-template-columns: 52px 1fr; gap: 10px 12px; }
.events dt { color: var(--color-muted); }
.events dt.hot { color: var(--color-brand); }
.rows { grid-template-columns: 1fr auto; gap: 8px 16px; }
.events dd, .rows dd { margin: 0; }
.tone-off { color: var(--color-brand); }
.tone-watch { color: var(--color-stale); }
.tone-ok { color: var(--color-ok); }

/* Narrow screens: no tilt and no stack, the overview alone. */
@media (max-width: 900px) {
  .screens { height: auto; perspective: none; }
  .screens-stack { position: static; transform: none; }
  .screen--overview { position: static; width: 100%; height: auto; }
  .screen svg { height: 150px; }
  .screen--timeline, .screen--services { display: none; }
}
</style>
