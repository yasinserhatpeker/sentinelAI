<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";

import { socialProviders, startSocial, type SocialProvider } from "../../api/auth";
import { defineCopy } from "../../i18n";
import { socialMessage } from "../../social/labels";
import { useToastStore } from "../../stores/toast";
import { pendingInvitation } from "../../workspace/invitation";
import ProviderLogo from "../shared/ProviderLogo.vue";

/* Google and GitHub on the sign-in and sign-up cards (spec social-sign-in). */
const props = defineProps<{ intent: "sign-in" | "sign-up"; next?: string }>();
const words = defineCopy({
  tr: {
    or: "ya da",
    "sign-in": { google: "Google ile giriş yap", github: "GitHub ile giriş yap" },
    "sign-up": { google: "Google ile kayıt ol", github: "GitHub ile kayıt ol" },
  },
  en: {
    or: "or",
    "sign-in": { google: "Sign in with Google", github: "Sign in with GitHub" },
    "sign-up": { google: "Sign up with Google", github: "Sign up with GitHub" },
  },
});
const toasts = useToastStore();
const providers = ref<SocialProvider[]>(["google", "github"]);
// Until the answer is here the buttons keep their place unseen, so the card does not jump.
const known = ref(false);
const busy = ref(false);

async function start(provider: SocialProvider) {
  busy.value = true;
  try {
    const invitation = pendingInvitation();
    window.location.assign(await startSocial(provider, { ...(props.next ? { next: props.next } : {}), ...(invitation ? { invitation } : {}) }));
  } catch (error) {
    busy.value = false;
    toasts.error(socialMessage(error instanceof Error ? error.message : ""));
  }
}

// The browser's Back button may restore this page as it was left, with the buttons off.
function restored(event: PageTransitionEvent) { if (event.persisted) busy.value = false; }
onMounted(async () => {
  window.addEventListener("pageshow", restored);
  providers.value = await socialProviders().catch(() => []);
  known.value = true;
});
onBeforeUnmount(() => window.removeEventListener("pageshow", restored));
</script>

<template>
  <div v-if="providers.length" :class="{ invisible: !known }">
    <div class="mt-4 flex items-center gap-3 text-xs font-semibold tracking-wide text-[#8f8b84] uppercase" aria-hidden="true"><span class="h-px flex-1 bg-[#e6dccf]"></span>{{ words().or }}<span class="h-px flex-1 bg-[#e6dccf]"></span></div>
    <div class="mt-3 grid gap-2.5">
      <button v-for="provider in providers" :key="provider" type="button" :disabled="busy" class="flex min-h-[42px] w-full items-center justify-center gap-2.5 rounded-lg border border-[#ddd1c2] bg-white px-4 text-[14px] font-semibold text-[#1c1b19] transition-colors hover:border-sentinel-accent disabled:cursor-wait disabled:opacity-65" @click="start(provider)">
        <ProviderLogo :provider="provider" />{{ words()[intent][provider] }}
      </button>
    </div>
  </div>
</template>
