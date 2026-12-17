<script setup lang="ts">
import BrandMark from "../shared/BrandMark.vue";
import SocialButtons from "./SocialButtons.vue";
import { computed, reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { useSessionStore } from "../../stores/session";
import { useToastStore } from "../../stores/toast";
import { generatePassword, meetsPasswordRule, passwordStrength, STRENGTH_LEVELS } from "../../workspace/password";
import { signupMessage } from "../../workspace/plan";
import { hasPendingInvitation } from "../../workspace/invitation";

const props = defineProps<{ locale: "tr" | "en"; theme: "light" | "dark" }>();
defineEmits<{ "change-locale": [locale: "tr" | "en"]; "toggle-theme": [] }>();
const copy = {
  tr: {
    back: "Ana sayfaya dön", login: "Giriş yap",
    formTitle: "Hesap oluşturun",
    name: "Ad soyad", email: "E-posta", password: "Parola",
    generate: "Parola oluştur", copy: "Kopyala", copied: "Parola kopyalandı.", copyFailed: "Parola kopyalanamadı. Alandan seçip kopyalayın.",
    strength: "Parola gücü", levels: { weak: "Zayıf", fair: "Orta", good: "İyi", strong: "Güçlü" },
    show: "Göster", hide: "Gizle", submit: "Ücretsiz hesap oluştur", submitting: "Hesap oluşturuluyor",
    haveAccount: "Zaten hesabınız var mı?",
  },
  en: {
    back: "Back to home", login: "Sign in",
    formTitle: "Create your account",
    name: "Full name", email: "Email", password: "Password",
    generate: "Generate", copy: "Copy", copied: "Password copied.", copyFailed: "We couldn't copy the password. Select it in the field and copy it.",
    strength: "Password strength", levels: { weak: "Weak", fair: "Fair", good: "Good", strong: "Strong" },
    show: "Show", hide: "Hide", submit: "Create free account", submitting: "Creating account",
    haveAccount: "Already have an account?",
  },
} as const;
const t = computed(() => copy[props.locale]);
const router = useRouter();
const session = useSessionStore();
const form = reactive({ name: "", email: "", password: "" });
const showPassword = ref(false);
const loading = ref(false);
const errorCode = ref("");

const generated = ref("");
const strength = computed(() => passwordStrength(form.password, [form.name, form.email]));
const strengthLevel = computed(() => STRENGTH_LEVELS.indexOf(strength.value) + 1);
const strengthFill = { weak: "bg-[#b42318]", fair: "bg-[#b06a1c]", good: "bg-[#4c8a5f]", strong: "bg-[#176f52]" } as const;

function generate() {
  generated.value = generatePassword();
  form.password = generated.value;
  showPassword.value = true;
  if (errorCode.value === "signup_password_weak") errorCode.value = "";
}

async function copyPassword() {
  try {
    await navigator.clipboard.writeText(form.password);
    toasts.success(t.value.copied);
  } catch {
    toasts.error(t.value.copyFailed);
  }
}

async function submit() {
  errorCode.value = "";
  // Every request counts towards the hourly sign-up limit, so a password outside the rule is not sent.
  if (!meetsPasswordRule(form.password)) {
    errorCode.value = "signup_password_weak";
    return;
  }
  loading.value = true;
  try {
    await session.signUp({ name: form.name, email: form.email, password: form.password, workspace_name: form.name });
    await router.replace(hasPendingInvitation() ? "/katil" : "/kurulum");
  } catch (error) {
    errorCode.value = error instanceof Error ? error.message : "request_failed";
  } finally {
    loading.value = false;
  }
}
// Same warm card on the dark lit scene as the sign-in page (LoginView).
const toasts = useToastStore();
const inputClass = "min-h-[42px] w-full min-w-0 rounded-lg border border-[#ddd1c2] bg-[#fffdfa] px-3.5 text-[14px] font-normal text-[#262522] placeholder:text-[#8f8b84] focus:border-sentinel-accent focus:outline-none focus:ring-3 focus:ring-sentinel-accent/15";
const labelClass = "grid gap-[7px] text-sm font-semibold text-[#66635d]";
const textButtonClass = "rounded border-0 bg-transparent py-1 text-xs font-bold text-[#4a4742] transition-colors hover:text-[#1c1b19]";
</script>

<template>
  <main class="login-scene grid min-h-screen place-items-center overflow-hidden p-6 font-sans antialiased">
    <section class="login-card relative w-full max-w-[380px] rounded-[18px] border border-[#efe6da] bg-[#f8f3ec] px-8 pt-7 pb-6 shadow-[0_24px_70px_rgba(8,18,31,.3)] max-sm:px-5 max-sm:py-6" aria-labelledby="signup-title">
      <RouterLink to="/" class="flex items-center justify-center gap-3 text-[23px] leading-none text-heading" aria-label="SentinelAI ana sayfa"><BrandMark :size="25" /><span class="wordmark">SentinelAI</span></RouterLink>
      <h1 id="signup-title" class="mt-5 mb-4 text-[22px] font-medium tracking-[-.045em] text-[#3a3733]">{{ t.formTitle }}</h1>
      <form class="grid gap-2.5" @submit.prevent="submit">
        <label :class="labelClass">{{ t.name }}<input v-model.trim="form.name" required autocomplete="name" maxlength="96" :class="inputClass" /></label>
        <label :class="labelClass">{{ t.email }}<input v-model.trim="form.email" required type="email" autocomplete="email" maxlength="254" placeholder="name@example.com" :class="inputClass" /></label>
        <div :class="labelClass">
          <div class="flex items-center justify-between gap-3">
            <label for="signup-password">{{ t.password }}</label>
            <div class="flex gap-3">
              <button v-if="generated && form.password === generated" type="button" :class="textButtonClass" @click="copyPassword">{{ t.copy }}</button>
              <button type="button" :class="textButtonClass" @click="generate">{{ t.generate }}</button>
            </div>
          </div>
          <div class="relative">
            <input id="signup-password" v-model="form.password" required maxlength="128" :type="showPassword ? 'text' : 'password'" autocomplete="new-password" :class="[inputClass, 'pr-[76px]']" />
            <button type="button" class="absolute top-1/2 right-[7px] min-h-[34px] -translate-y-1/2 rounded-md border-0 bg-transparent px-2 text-xs font-bold text-[#4a4742]" :aria-pressed="showPassword" @click="showPassword = !showPassword">{{ showPassword ? t.hide : t.show }}</button>
          </div>
          <div v-if="form.password" class="flex items-center gap-3">
            <div class="grid flex-1 grid-cols-4 gap-1" role="meter" :aria-label="t.strength" aria-valuemin="0" aria-valuemax="4" :aria-valuenow="strengthLevel" :aria-valuetext="t.levels[strength]">
              <span v-for="segment in 4" :key="segment" class="h-1 rounded-full" :class="segment <= strengthLevel ? strengthFill[strength] : 'bg-[#ddd1c2]'"></span>
            </div>
            <span class="min-w-10 text-right text-xs font-semibold text-[#4a4742]" aria-live="polite">{{ t.levels[strength] }}</span>
          </div>
        </div>
        <button type="submit" class="mt-2 min-h-[42px] rounded-lg border border-sentinel-primary bg-sentinel-primary px-4 text-[14px] font-semibold text-white transition-colors hover:bg-[#3d3a35] disabled:cursor-wait disabled:opacity-65" :disabled="loading">{{ loading ? t.submitting : t.submit }}</button>
        <p v-if="errorCode" class="m-0 text-sm text-[#b42318]" role="alert">{{ signupMessage(errorCode, locale) }}</p>
      </form>
      <SocialButtons intent="sign-up" />
      <div class="mt-4 flex items-center justify-between gap-4 border-t border-[#e6dccf] pt-4 ">
        <span class="text-sm text-[#63636b]">{{ t.haveAccount }}</span>
        <RouterLink to="/login" class="inline-flex min-h-[42px] items-center justify-center rounded-lg border border-[#1c1b19] px-5 text-[14px] font-semibold text-[#1c1b19] no-underline transition-colors hover:bg-[#f1e9de]">{{ t.login }}</RouterLink>
      </div>
      <RouterLink to="/" class="mt-3 inline-block text-sm font-semibold text-[#3d3a35] no-underline hover:text-[#1c1b19]">{{ t.back }}</RouterLink>
    </section>
  </main>
</template>
