<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";

import { transitionLabel, hideDelay, showDelay } from "../../composables/auth-transition";
import { useSessionStore, type AuthTransition } from "../../stores/session";

const session = useSessionStore();

const shown = ref<AuthTransition>(null);
const visible = ref(false);
let shownAt = 0;
let showTimer: number | undefined;
let hideTimer: number | undefined;

const label = computed(() => (shown.value ? transitionLabel(shown.value) : ""));

function clearTimers() {
  window.clearTimeout(showTimer);
  window.clearTimeout(hideTimer);
  showTimer = hideTimer = undefined;
}

watch(() => session.transition, (step, previous) => {
  if (step) {
    window.clearTimeout(hideTimer);
    hideTimer = undefined;
    shown.value = step;
    if (visible.value || showTimer !== undefined) return;
    const show = () => { showTimer = undefined; visible.value = true; shownAt = Date.now(); };
    const delay = showDelay(step);
    if (delay) showTimer = window.setTimeout(show, delay);
    else show();
    return;
  }
  window.clearTimeout(showTimer);
  showTimer = undefined;
  if (!visible.value) return;
  // A failed sign-in hands the form and its error back at once.
  const failedSignIn = previous === "signing-in" && !session.isAuthenticated;
  const remaining = hideDelay(previous ?? shown.value ?? "restoring", shownAt, Date.now(), failedSignIn);
  hideTimer = window.setTimeout(() => { hideTimer = undefined; visible.value = false; }, remaining);
});

onBeforeUnmount(clearTimers);
</script>

<template>
  <Teleport to="body">
    <Transition name="auth-transition">
      <!-- The sign-in page's dark lit scene; the mark's orange bar steps out and back while waiting. -->
      <div v-if="visible" class="auth-transition" role="status" aria-live="polite">
        <div class="auth-transition-card">
          <svg class="auth-transition-mark" width="44" height="44" viewBox="0 0 32 32" aria-hidden="true">
            <rect x="2" y="4" width="20" height="6.5" rx="3.25" fill="#f5f4f0" />
            <rect class="auth-transition-bar" x="10" y="12.75" width="20" height="6.5" rx="3.25" fill="#ff4d1c" />
            <rect x="2" y="21.5" width="20" height="6.5" rx="3.25" fill="#f5f4f0" />
          </svg>
          <p class="auth-transition-label">{{ label }}</p>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
