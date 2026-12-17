<script setup lang="ts">
import SocialButtons from "../components/public/SocialButtons.vue";
import BrandMark from "../components/shared/BrandMark.vue";
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { setPublicMetadata, usePublicPreferences } from "../composables/public-preferences";
import { dashboardHome, safeNextPath } from "../router/access";
import { useSessionStore } from "../stores/session";
import { useToastStore } from "../stores/toast";
import { socialMessage } from "../social/labels";
import { ssoMessage } from "../sso/labels";
import { TelemetryApiError } from "../telemetry/types";

// Moved verbatim from App.vue; since then the card gained sign-up, Google and GitHub entries (2026-12-13).
const route = useRoute();
const router = useRouter();
const session = useSessionStore();
const { locale } = usePublicPreferences();
watch(locale, (value) => setPublicMetadata("login", value), { immediate: true });
const loginCopy = computed(() => locale.value === "tr" ? {
  title: "Giriş", noAccount: "Hesabınız yok mu?", signup: "Ücretsiz kayıt ol", identifier: "Kullanıcı adı veya e-posta", identifierPlaceholder: "Kullanıcı adınızı veya e-posta adresinizi girin", password: "Parola", passwordPlaceholder: "Parolanızı girin", show: "Göster", hide: "Gizle", submit: "Giriş yap", error: "Giriş yapılamadı. Bilgilerinizi kontrol edip tekrar deneyin.", invalid: "Kullanıcı adı veya parola hatalı.", back: "Ana sayfaya dön", showPassword: "Parolayı göster", hidePassword: "Parolayı gizle",
} : {
  title: "Sign in", noAccount: "No account yet?", signup: "Sign up free", identifier: "Username or email", identifierPlaceholder: "Enter your username or email address", password: "Password", passwordPlaceholder: "Enter your password", show: "Show", hide: "Hide", submit: "Sign in", error: "Sign in failed. Check your details and try again.", invalid: "Username or password is incorrect.", back: "Back to home", showPassword: "Show password", hidePassword: "Hide password",
});
const identifier = ref(""); const password = ref(""); const showPassword = ref(false);
const loading = ref(false);
const toasts = useToastStore();
let errorToast = 0;

// Company sign-in (spec oidc-single-sign-on) has no entry on this card for now; a browser that
// comes back from the provider with ?sso_error=<code> still hears why. Google and GitHub use ?social_error=<code>.
onMounted(() => {
  const { sso_error: company, social_error: social } = route.query;
  const message = typeof company === "string" && company ? ssoMessage(company) : typeof social === "string" && social ? socialMessage(social) : "";
  if (message) {
    errorToast = toasts.error(message);
    void router.replace({ query: { ...route.query, sso_error: undefined, social_error: undefined } });
  }
});

// The only change to this screen: a failed sign-in is reported as a toast (approved 2026-12-05).
async function continueWithToken() {
  if (errorToast) { toasts.dismiss(errorToast); errorToast = 0; }
  loading.value = true;
  try {
    await session.signIn(identifier.value, password.value);
    await router.replace(safeNextPath(route.query.next) ?? dashboardHome);
  } catch (error) {
    // auth.ts carries the API error code as the message of a plain Error.
    const code = error instanceof TelemetryApiError ? error.code : error instanceof Error ? error.message : "request_failed";
    errorToast = toasts.error(code === "invalid_credentials" ? loginCopy.value.invalid : loginCopy.value.error);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <main class="login-scene grid min-h-screen place-items-center overflow-hidden p-6 antialiased">
    <section class="login-card relative w-full max-w-[380px] rounded-[18px] border border-[#efe6da] bg-[#f8f3ec] px-8 pt-9 pb-7 shadow-[0_24px_70px_rgba(8, 18, 31, .3)] max-sm:px-5 max-sm:py-7" aria-labelledby="login-title">
      <RouterLink to="/" class="flex items-center justify-center gap-3 text-[23px] leading-none text-heading" aria-label="SentinelAI ana sayfa"><BrandMark :size="25" /><span class="wordmark">SentinelAI</span></RouterLink>
      <h1 id="login-title" class="mt-7 mb-4 text-[22px] font-medium tracking-[-.045em] text-[#3a3733]">{{ loginCopy.title }}</h1>
      <form class="grid gap-2" @submit.prevent="continueWithToken">
        <label class="grid gap-[7px] text-sm font-semibold text-[#66635d]" for="identifier">{{ loginCopy.identifier }}
          <input id="identifier" v-model="identifier" class="min-h-[42px] w-full rounded-lg border border-[#ddd1c2] bg-[#fffdfa] px-3.5 text-[14px] text-[#262522] placeholder:text-[#8f8b84] outline-offset-2 focus:border-sentinel-accent focus:ring-3 focus:ring-sentinel-accent/15 focus:outline-none" type="text" autocomplete="username" :placeholder="loginCopy.identifierPlaceholder" required autofocus />
        </label>
        <label class="grid gap-[7px] text-sm font-semibold text-[#66635d]" for="password">{{ loginCopy.password }}</label>
        <div class="relative">
          <input id="password" v-model="password" class="min-h-[42px] w-full rounded-lg border border-[#ddd1c2] bg-[#fffdfa] py-0 pr-[76px] pl-3.5 text-[14px] text-[#262522] placeholder:text-[#8f8b84] outline-offset-2 focus:border-sentinel-accent focus:ring-3 focus:ring-sentinel-accent/15 focus:outline-none" :type="showPassword ? 'text' : 'password'" autocomplete="current-password" :placeholder="loginCopy.passwordPlaceholder" required />
          <button class="absolute top-1/2 right-[7px] min-h-[34px] -translate-y-1/2 rounded-md border-0 bg-transparent px-2 text-xs font-bold text-[#4a4742]" type="button" :aria-label="showPassword ? loginCopy.hidePassword : loginCopy.showPassword" @click="showPassword = !showPassword">{{ showPassword ? loginCopy.hide : loginCopy.show }}</button>
        </div>
        <button class="mt-2 min-h-[42px] rounded-lg border border-sentinel-primary bg-sentinel-primary px-4 text-[14px] font-semibold text-white transition-colors hover:bg-[#3d3a35] disabled:cursor-wait disabled:opacity-65" :disabled="loading">{{ loginCopy.submit }}</button>
      </form>
      <SocialButtons intent="sign-in" :next="safeNextPath(route.query.next) ?? undefined" />
      <div class="mt-6 flex items-center justify-between gap-4 border-t border-[#e6dccf] pt-5 max-sm:flex-col max-sm:items-stretch">
        <span class="text-sm text-[#63636b]">{{ loginCopy.noAccount }}</span>
        <RouterLink to="/kayit" class="inline-flex min-h-[42px] items-center justify-center rounded-lg border border-[#1c1b19] px-5 text-[14px] font-semibold text-[#1c1b19] no-underline transition-colors hover:bg-[#f1e9de]">{{ loginCopy.signup }}</RouterLink>
      </div>
      <RouterLink to="/" class="mt-5 inline-block text-sm font-semibold text-[#3d3a35] no-underline hover:text-[#1c1b19]">{{ loginCopy.back }}</RouterLink>
    </section>
  </main>
</template>
