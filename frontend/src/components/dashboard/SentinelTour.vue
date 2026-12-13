<script setup lang="ts">
import { defineCopy } from "../../i18n";
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import type { TourPage } from "../../onboarding/tour";
import { useOverviewStore } from "../../stores/overview";
import { useScopeStore } from "../../stores/scope";
import { useTourStore } from "../../stores/tour";
import { useWorkspaceStore } from "../../stores/workspace";

/**
 * The dashboard tour (spec first-run-onboarding). Opens each step's page, waits for the
 * part it explains, dims the rest and places the card beside, below or above it. Below
 * 820 px the card is a bottom sheet. A part that does not appear gets a centred card.
 */
const tour = useTourStore();
const router = useRouter();
const route = useRoute();
const scope = useScopeStore();
const overview = useOverviewStore();
const workspace = useWorkspaceStore();
const card = ref<HTMLElement | null>(null);
const primary = ref<HTMLButtonElement | null>(null);
const rect = ref<{ x: number; y: number; w: number; h: number } | null>(null);
const narrow = ref(false);
const placing = ref(false);
let target: HTMLElement | null = null;
let returnFocus: HTMLElement | null = null;
let run = 0;
const pad = 8;
const gap = 18;
const cardWidth = 380;
const cardHeight = 260;
const WAIT_MS = 2000;

const reducedMotion = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;

function pagePath(page: TourPage): string {
  if (page === "service") {
    const current = route.name === "service" && typeof route.params.name === "string" ? route.params.name : "";
    // A service that is off its normal has the most to show: checks, releases, connections.
    const busy = overview.data?.services.find((item) => item.status === "degraded" || item.status === "recovering")?.service;
    const name = current || busy || scope.selectedService || workspace.current?.services[0]?.service || "";
    return name ? `/servisler/${name}` : "/servisler";
  }
  return { overview: "/genel-durum", incidents: "/olaylar", notifications: "/bildirimler", experiments: "/deneyler" }[page];
}
const onPage = (page: TourPage) => route.meta.nav === page;

/** Waits for `[data-tour=…]` to be in the page, up to two seconds. */
function waitFor(selector: string, token: number): Promise<HTMLElement | null> {
  return new Promise((resolve) => {
    const found = () => document.querySelector<HTMLElement>(selector);
    const now = found();
    if (now) { resolve(now); return; }
    const observer = new MutationObserver(() => {
      const element = found();
      if (element || token !== run) { done(element); }
    });
    const timer = window.setTimeout(() => done(found()), WAIT_MS);
    function done(element: HTMLElement | null) {
      observer.disconnect();
      window.clearTimeout(timer);
      resolve(token === run ? element : null);
    }
    observer.observe(document.body, { childList: true, subtree: true });
  });
}

async function place() {
  const step = tour.step;
  const token = ++run;
  target = null;
  rect.value = null;
  if (!step) return;
  placing.value = true;
  if (step.page && !onPage(step.page)) await router.push(pagePath(step.page)).catch(() => undefined);
  const element = step.target ? await waitFor(`[data-tour="${step.target}"]`, token) : null;
  if (token !== run) return;
  target = element;
  narrow.value = window.innerWidth < 820;
  if (element) {
    // The sticky top bar covers the first pixels: scroll-margin keeps the part below it.
    const previousMargin = element.style.scrollMarginTop;
    element.style.scrollMarginTop = "88px";
    element.scrollIntoView({ block: narrow.value || element.offsetHeight > window.innerHeight * 0.6 ? "start" : "center", behavior: reducedMotion() ? "auto" : "smooth" });
    window.setTimeout(() => { element.style.scrollMarginTop = previousMargin; }, 1200);
  }
  placing.value = false;
  await nextTick();
  measure();
  primary.value?.focus({ preventScroll: true });
}

function measure() {
  narrow.value = window.innerWidth < 820;
  if (!target || !target.isConnected) { rect.value = null; return; }
  const box = target.getBoundingClientRect();
  // A part taller than the screen is outlined only where it is visible.
  const top = Math.max(box.top - pad, 8);
  const bottom = Math.min(box.bottom + pad, window.innerHeight - 8);
  rect.value = bottom > top ? { x: box.left - pad, y: top, w: box.width + pad * 2, h: bottom - top } : null;
}

/** Beside when there is room, otherwise below or above, otherwise in the lower corner. */
const placement = computed<"sheet" | "centre" | "right" | "left" | "below" | "above" | "corner">(() => {
  if (narrow.value) return "sheet";
  const box = rect.value;
  if (!box) return "centre";
  const width = window.innerWidth;
  const height = window.innerHeight;
  if (box.x + box.w + gap + cardWidth <= width - 16) return "right";
  if (box.x - gap - cardWidth >= 16) return "left";
  if (box.y + box.h + gap + cardHeight <= height - 16) return "below";
  if (box.y - gap - cardHeight >= 16) return "above";
  return "corner";
});

const cardStyle = computed(() => {
  const box = rect.value;
  if (!box) return {};
  const width = window.innerWidth;
  const clampTop = (value: number) => Math.min(Math.max(16, value), window.innerHeight - cardHeight - 16);
  const clampLeft = (value: number) => Math.min(Math.max(16, value), width - cardWidth - 16);
  switch (placement.value) {
    case "right": {
      const top = clampTop(box.y);
      return { left: `${box.x + box.w + gap}px`, top: `${top}px`, "--tail": `${Math.min(Math.max(24, box.y + Math.min(box.h, 120) / 2 - top), cardHeight - 24)}px` };
    }
    case "left": {
      const top = clampTop(box.y);
      return { left: `${box.x - gap - cardWidth}px`, top: `${top}px`, "--tail": `${Math.min(Math.max(24, box.y + Math.min(box.h, 120) / 2 - top), cardHeight - 24)}px` };
    }
    case "below": return { left: `${clampLeft(box.x)}px`, top: `${box.y + box.h + gap}px` };
    case "above": return { left: `${clampLeft(box.x)}px`, top: `${box.y - gap - cardHeight}px` };
    default: return {};
  }
});

watch(() => tour.open, (open) => {
  if (open) {
    returnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", measure, true);
  } else {
    run += 1;
    target = null;
    window.removeEventListener("resize", measure);
    window.removeEventListener("scroll", measure, true);
    returnFocus?.focus?.();
    returnFocus = null;
  }
}, { immediate: true });
watch(() => [tour.index, tour.step?.id], () => { if (tour.open) void place(); }, { immediate: true });
onBeforeUnmount(() => {
  run += 1;
  window.removeEventListener("resize", measure);
  window.removeEventListener("scroll", measure, true);
});

function trap(event: KeyboardEvent) {
  if (event.key !== "Tab" || !card.value) return;
  const items = [...card.value.querySelectorAll<HTMLElement>("button, a[href]")];
  if (!items.length) return;
  const first = items[0]!;
  const last = items[items.length - 1]!;
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
}

const isLast = computed(() => (tour.index ?? 0) + 1 === tour.total);
const count = computed(() => (tour.step?.page ? `${(tour.index ?? 0) + 1} / ${tour.pageSteps}` : ""));

const copy = defineCopy({
  tr: { skip: "Turu bitir", back: "Geri", finish: "Bitir", next: "İleri" },
  en: { skip: "End tour", back: "Back", finish: "Finish", next: "Next" },
});
</script>

<template>
  <Teleport to="body">
    <Transition name="tour">
      <div v-if="tour.open && tour.step" class="tour" :class="{ 'is-placing': placing }" @keydown.esc.prevent="tour.finish()" @keydown.right.prevent="tour.next()" @keydown.left.prevent="tour.back()" @keydown="trap">
        <svg class="tour-dim" aria-hidden="true" @click="tour.finish()">
          <defs>
            <mask id="tour-hole">
              <rect width="100%" height="100%" fill="#fff" />
              <rect v-if="rect" class="tour-hole" :x="rect.x" :y="rect.y" :width="rect.w" :height="rect.h" rx="12" fill="#000" />
            </mask>
          </defs>
          <rect width="100%" height="100%" fill="rgba(11, 20, 34, .55)" mask="url(#tour-hole)" />
          <rect v-if="rect" class="tour-ring" :x="rect.x" :y="rect.y" :width="rect.w" :height="rect.h" rx="12" />
        </svg>
        <div ref="card" :key="tour.step.id" class="tour-card" :class="`is-${placement}`" :style="cardStyle" role="dialog" aria-modal="true" aria-labelledby="tour-title" aria-describedby="tour-text">
          <div class="tour-head">
            <span v-if="count" class="tour-count">{{ count }}</span>
            <h2 id="tour-title">{{ tour.step.title }}</h2>
          </div>
          <p id="tour-text">{{ tour.step.text }}</p>
          <div v-if="tour.pageSteps > 1" class="tour-dots" aria-hidden="true"><i v-for="n in tour.pageSteps" :key="n" :class="{ on: n - 1 === tour.index }" /></div>
          <div class="tour-actions">
            <button v-if="!isLast" type="button" class="tour-skip" @click="tour.finish()">{{ copy().skip }}</button>
            <span class="tour-spacer" />
            <button v-if="(tour.index ?? 0) > 0" type="button" class="dash-btn dash-btn--quiet tour-btn" @click="tour.back()">{{ copy().back }}</button>
            <button ref="primary" type="button" class="dash-btn tour-btn" @click="tour.next()">{{ isLast ? copy().finish : copy().next }} <span v-if="!isLast" class="dash-arrow" aria-hidden="true">→</span></button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.tour { position: fixed; inset: 0; z-index: 200; }
.tour-dim { position: absolute; inset: 0; width: 100%; height: 100%; }
.tour-hole, .tour-ring { transition: x 320ms cubic-bezier(.2, .8, .2, 1), y 320ms cubic-bezier(.2, .8, .2, 1), width 320ms ease, height 320ms ease; }
.tour-ring { fill: none; stroke: #f0b27a; stroke-width: 2; animation: tour-ring 1.6s ease-in-out infinite alternate; }
.tour-card { position: absolute; display: grid; gap: 14px; width: min(380px, calc(100vw - 32px)); box-sizing: border-box; padding: 22px; border-radius: var(--radius-lg); background: var(--color-card); color: var(--color-ink); box-shadow: 0 30px 60px -20px rgba(8, 18, 31, .55); animation: tour-pop 260ms cubic-bezier(.2, .8, .2, 1); }
.tour.is-placing .tour-card { visibility: hidden; }
.tour-card.is-right::before, .tour-card.is-left::before { content: ""; position: absolute; top: var(--tail); width: 14px; height: 14px; margin-top: -7px; border-radius: var(--radius-sm); background: var(--color-card); transform: rotate(45deg); }
.tour-card.is-right::before { left: -7px; }
.tour-card.is-left::before { right: -7px; }
.tour-card.is-centre { left: 50%; top: 50%; transform: translate(-50%, -50%); animation: none; }
.tour-card.is-corner { right: 24px; bottom: 24px; }
.tour-card.is-sheet { left: 0; right: 0; bottom: 0; width: auto; padding: 20px 20px calc(20px + env(safe-area-inset-bottom)); border-radius: var(--radius-lg) var(--radius-lg) 0 0; animation: tour-sheet 260ms cubic-bezier(.2, .8, .2, 1); }
.tour-head { display: grid; gap: 2px; }
.tour-count { color: var(--color-muted); font-size: var(--text-xs); font-weight: 600; }
.tour-head h2 { margin: 0; color: var(--color-heading); font-size: var(--text-lg); font-weight: 600; }
.tour-card p { margin: 0; color: var(--color-heading); font-weight: 500; letter-spacing: -.01em; font-size: var(--text-md); line-height: 1.45; }
.tour-dots { display: flex; flex-wrap: wrap; gap: 5px; }
.tour-dots i { width: 6px; height: 6px; border-radius: var(--radius-sm); background: var(--color-line); transition: width 260ms ease, background-color 260ms ease; }
.tour-dots i.on { width: 18px; background: var(--color-primary); }
.tour-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.tour-spacer { flex: 1; }
.tour-skip { min-height: 40px; padding: 0 6px; border: 0; background: none; color: var(--color-muted); font-size: var(--text-base); font-weight: 600; cursor: pointer; }
@media (hover: hover) { .tour-skip:hover { color: var(--color-ink); } }
.tour-btn { min-height: 40px; padding: 0 14px; }
.tour :is(button):focus-visible { outline: 3px solid var(--color-focus); outline-offset: 2px; }
.tour-enter-active, .tour-leave-active { transition: opacity 220ms ease; }
.tour-enter-from, .tour-leave-to { opacity: 0; }
@keyframes tour-pop { from { opacity: 0; transform: translateY(6px) scale(.98); } }
@keyframes tour-sheet { from { transform: translateY(24px); opacity: 0; } }
@keyframes tour-ring { to { stroke-opacity: .35; } }
@media (prefers-reduced-motion: reduce) {
  .tour-card, .tour-ring { animation: none; }
  .tour-hole, .tour-ring, .tour-dots i, .tour-enter-active, .tour-leave-active { transition: none; }
}
</style>
