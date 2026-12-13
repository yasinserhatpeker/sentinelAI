<script setup lang="ts">
// Routes own every screen: public pages, login and the dashboard (see router/index.ts).
import { watchEffect } from "vue";
import { useRoute } from "vue-router";

import AuthTransition from "./components/shared/AuthTransition.vue";
import ToastHost from "./components/shared/ToastHost.vue";
import { usePublicPreferences } from "./composables/public-preferences";

const route = useRoute();

// Paint <html> in the screen's base colour, so overscroll and the first frame never flash white.
const { theme } = usePublicPreferences();
watchEffect(() => {
  const root = document.documentElement;
  root.dataset.stage = route.name === "login" ? "login" : theme.value;
});
</script>

<template>
  <!-- Keyed by the top-level screen, so dashboard sections do not remount the layout.
       Screens change at once, with no fade (2026-12-13). -->
  <div class="page-stage">
    <RouterView v-slot="{ Component }">
      <div :key="route.matched[0]?.path ?? route.path" class="page">
        <component :is="Component" />
      </div>
    </RouterView>
  </div>
  <AuthTransition />
  <ToastHost />
</template>
