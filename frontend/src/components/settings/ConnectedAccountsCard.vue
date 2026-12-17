<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import type { SocialProvider } from "../../api/auth";
import { defineCopy } from "../../i18n";
import { providerNames, socialMessage } from "../../social/labels";
import { getConnections, removeConnection, startConnection, type SocialConnection } from "../../social/service";
import { useSessionStore } from "../../stores/session";
import { useToastStore } from "../../stores/toast";
import { TelemetryApiError } from "../../telemetry/types";
import LoadingSkeleton from "../shared/LoadingSkeleton.vue";
import ProviderLogo from "../shared/ProviderLogo.vue";

/* Google and GitHub on the Profile page (spec social-sign-in). */
const words = defineCopy({
  tr: {
    title: "Bağlı hesaplar", none: "Bağlı değil", connect: "Bağla", disconnect: "Bağlantıyı kaldır",
    failed: "Bağlı hesaplar yüklenemedi. Sayfayı yenileyin.",
    connected: (name: string) => `${name} hesabınız bağlandı.`, disconnected: (name: string) => `${name} bağlantısı kaldırıldı.`,
    connectLabel: (name: string) => `${name} hesabını bağla`, disconnectLabel: (name: string) => `${name} bağlantısını kaldır`,
  },
  en: {
    title: "Connected accounts", none: "Not connected", connect: "Connect", disconnect: "Disconnect",
    failed: "Couldn't load your connected accounts. Refresh the page.",
    connected: (name: string) => `Your ${name} account is connected.`, disconnected: (name: string) => `${name} is disconnected.`,
    connectLabel: (name: string) => `Connect ${name}`, disconnectLabel: (name: string) => `Disconnect ${name}`,
  },
});
const route = useRoute();
const router = useRouter();
const session = useSessionStore();
const toasts = useToastStore();
const connections = ref<SocialConnection[]>([]);
const state = ref<"loading" | "ready" | "failed">("loading");
const busy = ref(false);

async function load() {
  try {
    connections.value = (await session.withFreshAccess(getConnections)).results;
    state.value = "ready";
  } catch {
    state.value = "failed";
  }
}

function explain(error: unknown) {
  toasts.error(socialMessage(error instanceof TelemetryApiError ? error.code : ""));
}

async function connect(provider: SocialProvider) {
  busy.value = true;
  try {
    window.location.assign((await session.withFreshAccess((token) => startConnection(token, provider))).redirect);
  } catch (error) {
    busy.value = false;
    explain(error);
  }
}

async function disconnect(item: SocialConnection) {
  if (!item.can_disconnect) {
    toasts.error(socialMessage("social_last_method"));
    return;
  }
  busy.value = true;
  try {
    await session.withFreshAccess((token) => removeConnection(token, item.provider));
    toasts.success(words().disconnected(providerNames[item.provider]));
  } catch (error) {
    explain(error);
  }
  await load();
  busy.value = false;
}

onMounted(() => {
  void load();
  const { social_linked: linked, social_error: refused } = route.query;
  if (linked === "google" || linked === "github") toasts.success(words().connected(providerNames[linked]));
  if (typeof refused === "string" && refused) toasts.error(socialMessage(refused));
  if (linked || refused) void router.replace({ query: { ...route.query, social_linked: undefined, social_error: undefined } });
});
</script>

<template>
  <section v-if="state !== 'ready' || connections.length" class="dash-panel accounts" aria-labelledby="accounts-title">
    <h2 id="accounts-title">{{ words().title }}</h2>
    <LoadingSkeleton v-if="state === 'loading'" variant="records" :lines="2" />
    <p v-else-if="state === 'failed'" class="dash-notice dash-notice--error" role="alert">{{ words().failed }}</p>
    <ul v-else>
      <li v-for="item in connections" :key="item.provider">
        <ProviderLogo :provider="item.provider" />
        <span class="accounts-name">{{ providerNames[item.provider] }}<small>{{ item.connected ? item.email : words().none }}</small></span>
        <button v-if="item.connected" type="button" class="dash-btn dash-btn--secondary dash-btn--sm" :disabled="busy" :aria-label="words().disconnectLabel(providerNames[item.provider])" @click="disconnect(item)">{{ words().disconnect }}</button>
        <button v-else type="button" class="dash-btn dash-btn--secondary dash-btn--sm" :disabled="busy" :aria-label="words().connectLabel(providerNames[item.provider])" @click="connect(item.provider)">{{ words().connect }}</button>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.accounts { gap: 14px; }
.accounts h2 { margin: 0; color: var(--color-heading); font-size: var(--text-base); font-weight: 600; }
.accounts ul { display: grid; gap: 14px; margin: 0; padding: 0; list-style: none; }
.accounts li { display: flex; align-items: center; gap: 12px; color: var(--color-heading); }
.accounts li > :first-child { flex: none; }
.accounts-name { display: grid; flex: 1; min-width: 0; font-size: var(--text-base); font-weight: 600; }
.accounts-name small { overflow-wrap: anywhere; color: var(--color-muted); font-size: var(--text-sm); font-weight: 400; }
</style>
