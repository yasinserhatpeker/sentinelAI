<script setup lang="ts">
import BrandMark from "../components/shared/BrandMark.vue";
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { setPublicMetadata, usePublicPreferences } from "../composables/public-preferences";
import { dashboardHome, safeNextPath } from "../router/access";
import { useSessionStore } from "../stores/session";
import { useToastStore } from "../stores/toast";
import { ssoMessage } from "../sso/labels";
import { TelemetryApiError } from "../telemetry/types";

// Moved verbatim from App.vue; since then the card gained sign-up, Google and GitHub entries (2026-12-13).
const route = useRoute();
const router = useRouter();
const session = useSessionStore();
const { locale } = usePublicPreferences();
watch(locale, (value) => setPublicMetadata("login", value), { immediate: true });
const loginCopy = computed(() => locale.value === "tr" ? {
  title: "Giriş", noAccount: "Hesabınız yok mu?", signup: "Ücretsiz kayıt ol", google: "Google ile giriş yap", googleSoon: "Google ile giriş yakında açılacak.", github: "GitHub ile giriş yap", githubSoon: "GitHub ile giriş yakında açılacak.", identifier: "Kullanıcı adı veya e-posta", identifierPlaceholder: "Kullanıcı adınızı veya e-posta adresinizi girin", password: "Parola", passwordPlaceholder: "Parolanızı girin", show: "Göster", hide: "Gizle", submit: "Giriş yap", error: "Giriş yapılamadı. Bilgilerinizi kontrol edip tekrar deneyin.", invalid: "Kullanıcı adı veya parola hatalı.", back: "Ana sayfaya dön", showPassword: "Parolayı göster", hidePassword: "Parolayı gizle",
  or: "ya da",
} : {
  title: "Sign in", noAccount: "No account yet?", signup: "Sign up free", google: "Sign in with Google", googleSoon: "Sign-in with Google is coming soon.", github: "Sign in with GitHub", githubSoon: "Sign-in with GitHub is coming soon.", identifier: "Username or email", identifierPlaceholder: "Enter your username or email address", password: "Password", passwordPlaceholder: "Enter your password", show: "Show", hide: "Hide", submit: "Sign in", error: "Sign in failed. Check your details and try again.", invalid: "Username or password is incorrect.", back: "Back to home", showPassword: "Show password", hidePassword: "Hide password",
  or: "or",
});
const identifier = ref(""); const password = ref(""); const showPassword = ref(false);
const loading = ref(false);
const toasts = useToastStore();
// Google and GitHub sign-in are not wired yet; their buttons only say so.
function soon(message: string) { toasts.info(message); }
let errorToast = 0;

// Company sign-in (spec oidc-single-sign-on) has no entry on this card for now; a browser that
// comes back from the provider with ?sso_error=<code> still hears why.
onMounted(() => {
  const code = route.query.sso_error;
  if (typeof code === "string" && code) {
    errorToast = toasts.error(ssoMessage(code));
    void router.replace({ query: { ...route.query, sso_error: undefined } });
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
      <div class="mt-5 flex items-center gap-3 text-xs font-semibold tracking-wide text-[#8f8b84] uppercase" aria-hidden="true"><span class="h-px flex-1 bg-[#e6dccf]"></span>{{ loginCopy.or }}<span class="h-px flex-1 bg-[#e6dccf]"></span></div>
      <button type="button" class="mt-4 flex min-h-[42px] w-full items-center justify-center gap-2.5 rounded-lg border border-[#ddd1c2] bg-[#fffdfa] px-4 text-[14px] font-semibold text-[#1c1b19] transition-colors hover:border-sentinel-accent" @click="soon(loginCopy.googleSoon)">
        <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg>
        {{ loginCopy.google }}
      </button>
      <button type="button" class="mt-3 flex min-h-[42px] w-full items-center justify-center gap-2.5 rounded-lg border border-[#ddd1c2] bg-[#fffdfa] px-4 text-[14px] font-semibold text-[#1c1b19] transition-colors hover:border-sentinel-accent" @click="soon(loginCopy.githubSoon)">
        <svg width="18" height="18" viewBox="0 0 16 16" fill="#1c1b19" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>
        {{ loginCopy.github }}
      </button>
      <div class="mt-6 flex items-center justify-between gap-4 border-t border-[#e6dccf] pt-5 max-sm:flex-col max-sm:items-stretch">
        <span class="text-sm text-[#63636b]">{{ loginCopy.noAccount }}</span>
        <RouterLink to="/kayit" class="inline-flex min-h-[42px] items-center justify-center rounded-lg border border-[#1c1b19] px-5 text-[14px] font-semibold text-[#1c1b19] no-underline transition-colors hover:bg-[#f1e9de]">{{ loginCopy.signup }}</RouterLink>
      </div>
      <RouterLink to="/" class="mt-5 inline-block text-sm font-semibold text-[#3d3a35] no-underline hover:text-[#1c1b19]">{{ loginCopy.back }}</RouterLink>
    </section>
  </main>
</template>
