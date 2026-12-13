<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";

import { useExclusiveMenu } from "../../composables/exclusive-menu";
import { defineCopy, intlLocale } from "../../i18n";
import { inboxLine, notificationCopy, relativeTime, unreadBadge } from "../../notifications/labels";
import type { InboxItem } from "../../notifications/types";
import { useNotificationsStore } from "../../stores/notifications";
import { useToastStore } from "../../stores/toast";

/** Top-bar bell: the unread count, the newest few, and the way to the full Bildirimler page. */
const copy = defineCopy({
  tr: { open: "Bildirimler", unread: (count: number) => `, ${count} okunmamış`, title: "Bildirimler", markAll: "Tümünü okundu say", empty: "Henüz bildirim yok.", failed: "Bildirimler yüklenemedi.", all: "Tüm bildirimler" },
  en: { open: "Notifications", unread: (count: number) => `, ${count} unread`, title: "Notifications", markAll: "Mark all as read", empty: "No notifications yet.", failed: "Couldn't load notifications.", all: "All notifications" },
});

const notifications = useNotificationsStore();
const toasts = useToastStore();
const route = useRoute();
const open = ref(false);
useExclusiveMenu(open);
const root = ref<HTMLElement | null>(null);
const trigger = ref<HTMLButtonElement | null>(null);
const panel = ref<HTMLElement | null>(null);
// The panel lives under <body> and is placed against the viewport: the top bar's blur would
// otherwise trap it under the page on narrow screens.
const PANEL_WIDTH = 360;
const EDGE = 12;
const place = ref({ top: 0, left: 0, width: PANEL_WIDTH });
function position() {
  const rect = trigger.value?.getBoundingClientRect();
  if (!rect) return;
  const width = Math.min(PANEL_WIDTH, window.innerWidth - EDGE * 2);
  const left = Math.min(Math.max(EDGE, rect.right - width), window.innerWidth - width - EDGE);
  place.value = { top: rect.bottom + 8, left, width };
}

function toggle() {
  open.value = !open.value;
  if (open.value) {
    position();
    void notifications.loadRecent();
  }
}
function close(returnFocus = false) {
  if (!open.value) return;
  open.value = false;
  if (returnFocus) void nextTick(() => trigger.value?.focus());
}
function handleOutside(event: PointerEvent) {
  if (open.value && event.target instanceof Node && !root.value?.contains(event.target) && !panel.value?.contains(event.target)) close();
}
function handleKeydown(event: KeyboardEvent) {
  if (event.key === "Escape" && open.value) close(true);
}
function choose(item: InboxItem) {
  close();
  if (!item.read_at) void notifications.read({ ids: [item.id] }).catch(() => undefined);
}
async function markAll() {
  await notifications.read({ all: true }).catch(() => toasts.error(notificationCopy().failed));
}
function reposition() { if (open.value) position(); }

watch(() => route.fullPath, () => close());
onMounted(() => {
  document.addEventListener("pointerdown", handleOutside);
  document.addEventListener("keydown", handleKeydown);
  window.addEventListener("resize", reposition);
  window.addEventListener("scroll", reposition, true);
});
onBeforeUnmount(() => {
  document.removeEventListener("pointerdown", handleOutside);
  document.removeEventListener("keydown", handleKeydown);
  window.removeEventListener("resize", reposition);
  window.removeEventListener("scroll", reposition, true);
});
</script>

<template>
  <div ref="root" class="bell">
    <button
      ref="trigger" type="button" class="dash-icon-btn bell-button"
      :aria-label="copy().open + (notifications.unread ? copy().unread(notifications.unread) : '')" :title="copy().open"
      aria-haspopup="true" aria-controls="top-bar-notifications" :aria-expanded="open" @click="toggle"
    >
      <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
        <path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9" />
        <path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" />
      </svg>
      <span v-if="notifications.unread" class="bell-count" aria-hidden="true">{{ unreadBadge(notifications.unread) }}</span>
    </button>
    <Teleport to="body">
    <div v-if="open" id="top-bar-notifications" ref="panel" class="bell-panel" :style="{ top: `${place.top}px`, left: `${place.left}px`, width: `${place.width}px` }" role="region" :aria-label="copy().title">
      <div class="bell-head">
        <strong>{{ copy().title }}</strong>
        <button v-if="notifications.unread" type="button" class="bell-link" @click="markAll">{{ copy().markAll }}</button>
      </div>
      <p v-if="notifications.recentFailed" class="bell-note" role="alert">{{ copy().failed }}</p>
      <p v-else-if="notifications.recentLoading && !notifications.recent.length" class="bell-note">…</p>
      <ol v-else-if="notifications.recent.length" class="bell-list">
        <li v-for="item in notifications.recent" :key="item.id">
          <RouterLink :to="{ name: 'incidents', params: { id: item.incident_id } }" :class="{ 'bell-item--unread': !item.read_at }" @click="choose(item)">
            <span class="bell-dot" :class="`bell-dot--${item.event === 'incident.resolved' ? 'resolved' : item.severity}`" aria-hidden="true" />
            <span class="bell-text">
              <span class="bell-line">{{ inboxLine(item) }}</span>
              <small>{{ notificationCopy().events[item.event] }} · <time :datetime="item.created_at">{{ relativeTime(item.created_at, intlLocale()) }}</time></small>
            </span>
          </RouterLink>
        </li>
      </ol>
      <p v-else class="bell-note">{{ copy().empty }}</p>
      <div class="bell-foot">
        <RouterLink :to="{ name: 'notifications' }" @click="close()">{{ copy().all }} <span class="dash-arrow" aria-hidden="true">→</span></RouterLink>
      </div>
    </div>
    </Teleport>
  </div>
</template>

<style scoped>
.bell { position: relative; flex: none; }
.bell-button:focus-visible { outline: 3px solid var(--color-focus); outline-offset: 2px; }
.bell-count { position: absolute; top: -6px; right: -7px; min-width: 18px; height: 18px; padding: 0 5px; box-sizing: border-box; border: 2px solid var(--color-card); border-radius: 999px; background: var(--color-bad); color: #fff; font-size: var(--text-xs); font-weight: 600; line-height: 14px; text-align: center; }
.bell-panel { position: fixed; z-index: 60; border: 1px solid var(--color-line); border-radius: var(--radius-lg); background: var(--color-card); box-shadow: 0 14px 30px rgba(0, 0, 0, .14); animation: dash-pop 180ms cubic-bezier(.2, .8, .2, 1); overflow: hidden; }
.bell-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 16px 10px; border-bottom: 1px solid var(--color-line); }
.bell-head strong { color: var(--color-heading); font-size: var(--text-md); font-weight: 600; }
.bell-link { padding: 0; border: 0; background: none; color: var(--color-link); font: inherit; font-size: var(--text-sm); font-weight: 600; cursor: pointer; }
@media (hover: hover) { .bell-link:hover { text-decoration: underline; } }
.bell-note { margin: 0; padding: 18px 16px; color: var(--color-muted); font-size: var(--text-base); }
.bell-list { max-height: 360px; margin: 0; padding: 4px 0; overflow-y: auto; list-style: none; }
.bell-list a { display: flex; gap: 10px; padding: 10px 16px; color: var(--color-ink); text-decoration: none; }
@media (hover: hover) { .bell-list a:hover { background: var(--color-surface-alt); } }
.bell-list a:focus-visible { outline: 2px solid var(--color-focus); outline-offset: -2px; }
.bell-dot { flex: none; width: 8px; height: 8px; margin-top: 6px; border-radius: 50%; background: var(--color-muted); }
.bell-dot--warning { background: var(--color-warn); }
.bell-dot--critical { background: var(--color-bad); }
.bell-dot--resolved { background: var(--color-ok); }
.bell-text { display: grid; gap: 2px; min-width: 0; }
.bell-line { font-size: var(--text-base); line-height: 1.4; overflow-wrap: anywhere; }
.bell-item--unread .bell-line { color: var(--color-heading); font-weight: 600; }
.bell-text small { color: var(--color-muted); font-size: var(--text-xs); }
.bell-foot { padding: 10px 16px 12px; border-top: 1px solid var(--color-line); }
.bell-foot a { color: var(--color-link); font-size: var(--text-sm); font-weight: 600; text-decoration: none; }
@media (hover: hover) { .bell-foot a:hover { text-decoration: underline; } }
@media (prefers-reduced-motion: reduce) { .bell-panel { animation: none; } }
</style>
