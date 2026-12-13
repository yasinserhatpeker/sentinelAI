<script setup lang="ts">
import { defineCopy, intlLocale, locale } from "../i18n";

// "words", not "copy" or "text": this page already uses both names for clipboard copying.
const words = defineCopy({
  tr: {
    modes: [
      { id: "direct" as ConnectionMode, label: "Doğrudan", hint: "Servisiniz OpenTelemetry kütüphanesiyle ölçüm üretiyorsa ek program gerekmez. Bu satırları servisin ortam değişkenlerine ekleyip servisi yeniden başlatın. Servis adını kendi adınızla değiştirin." },
      { id: "compose" as ConnectionMode, label: "Docker Compose", hint: "Projenize küçük bir aktarıcı servis ekler. Servisleriniz ölçümlerini ona, o da Sentinel'e gönderir. Servislerinizde OTEL_EXPORTER_OTLP_ENDPOINT=http://sentinel-collector:4318 olsun." },
      { id: "collector" as ConnectionMode, label: "Mevcut Collector", hint: "Zaten bir OpenTelemetry Collector çalıştırıyorsanız bu parçaları ayarına ve mevcut pipeline'larınıza ekleyin." },
    ],
    envVars: "Ortam değişkenleri", collectorEnv: "Collector ortamı", collectorConfig: "Collector ayarı",
    waiting: "İlk ölçüm bekleniyor…",
    connected: (names: string[]) => `${names.join(", ")} bağlandı. Ölçümler birkaç dakika içinde panelde görünür.`,
    expired: "10 dakika içinde ölçüm gelmedi. Anahtarı ve adresi kontrol edip yeniden deneyin.",
    idle: "Ayarları uyguladıktan sonra kontrolü başlatın. Sayfa yeni servisleri kendiliğinden fark eder.",
    connectedToast: (names: string[]) => `${names.join(", ")} bağlandı.`,
    sayEmpty: "Servislerinizi bağlayın. İlk ölçüm geldiği anda izleme başlar.",
    sayWatching: (count: number) => `${count} servis izleniyor.`,
    unused: "Henüz kullanılmadı",
    createFailed: "Anahtar oluşturulamadı. Biraz sonra tekrar deneyin.",
    revoked: (name: string) => `${name} iptal edildi.`, unnamed: "Adsız anahtar",
    revokeFailed: "Anahtar iptal edilemedi. Biraz sonra tekrar deneyin.",
    copyFailed: "Kopyalanamadı. Metni seçip elle kopyalayın.",
    intro: "Anahtar, ölçümlerin hangi projeye ait olduğunu belirler.",
    stepsTitle: "Bağlantı adımları", step1: "Anahtar oluşturun",
    step1Note: "Anahtar bir kez gösterilir. Bu sayfada kaldığınız sürece 2. adımdaki satıra kendiliğinden yazılır.",
    ready: "Yeni anahtarınız hazır.", readyNote: "Şimdi kopyalayın, bu anahtar bir daha gösterilmez.",
    copied: "Kopyalandı", copy: "Kopyala", hide: "Kopyaladım, gizle",
    keyName: "Anahtar adı", keyPlaceholder: "Örneğin üretim servisleri", creating: "Oluşturuluyor", create: "Anahtar oluştur",
    ownerOnly: "Anahtarları proje sahibi ya da yöneticisi oluşturabilir.",
    step2: "Servislerinizi bağlayın", modeLabel: "Bağlantı yolu", step3: "Bağlantıyı kontrol edin",
    stopCheck: "Kontrolü durdur", check: "Bağlantıyı kontrol et", recheck: "Yeniden kontrol et", toOverview: "Genel duruma git",
    advanced: "Gelişmiş", envTitle: "Ortam adı", releasesTitle: "Sürüm yayınlarını bildirin",
    releasesNote: "Yayın adımınızın sonuna bu isteği ekleyin. Bir olay başlamadan kısa süre önce yeni sürüm çıktıysa olay sayfasında görürsünüz. Servis ve sürüm adını kendi değerlerinizle değiştirin.",
    watching: (usage: string) => `${usage} izleniyor`,
    noLimit: "Servis sayısında sınır yok. Planlar yalnızca proje sayısında ayrılır.",
    noServices: "Henüz ölçüm gelmedi. İlk servisiniz bağlandığında burada görünür.",
    upgrade: "Daha fazla proje için Premium'a yükseltin",
    keys: "Anahtarlar", active: (count: number) => `${count} etkin`, keysFailed: "Anahtarlar yüklenemedi.",
    lastUsed: (when: string) => `Son kullanım ${when}`, revokedLabel: "İptal edildi", revoke: "İptal et", noKeys: "Henüz anahtar yok.",
    projectFailed: "Proje bilgisi yüklenemedi. Sayfayı yenileyin.",
    revokeTitle: "Anahtar iptal edilsin mi?", revokeConfirm: "Evet, iptal et",
    revokeBody: "Bu anahtarı kullanan servisler ölçüm gönderemez. Bu işlem geri alınamaz.",
  },
  en: {
    modes: [
      { id: "direct" as ConnectionMode, label: "Direct", hint: "If your service already produces measurements with an OpenTelemetry library, you don't need anything else. Add these lines to the service's environment variables and restart it. Replace the service name with your own." },
      { id: "compose" as ConnectionMode, label: "Docker Compose", hint: "Adds a small forwarding service to your project. Your services send measurements to it, and it sends them on to Sentinel. Set OTEL_EXPORTER_OTLP_ENDPOINT=http://sentinel-collector:4318 on your services." },
      { id: "collector" as ConnectionMode, label: "Existing Collector", hint: "If you already run an OpenTelemetry Collector, add these parts to its config and to your existing pipelines." },
    ],
    envVars: "Environment variables", collectorEnv: "Collector environment", collectorConfig: "Collector config",
    waiting: "Waiting for the first measurement…",
    connected: (names: string[]) => `${names.join(", ")} connected. Measurements show up on the dashboard within a few minutes.`,
    expired: "No measurements arrived within 10 minutes. Check the key and the address, then try again.",
    idle: "Start the check after you apply the settings. The page notices new services on its own.",
    connectedToast: (names: string[]) => `${names.join(", ")} connected.`,
    sayEmpty: "Connect your services. Watching starts as soon as the first measurement arrives.",
    sayWatching: (count: number) => (count === 1 ? "1 service is being watched." : `${count} services are being watched.`),
    unused: "Not used yet",
    createFailed: "Couldn't create the key. Try again in a moment.",
    revoked: (name: string) => `${name} revoked.`, unnamed: "Unnamed key",
    revokeFailed: "Couldn't revoke the key. Try again in a moment.",
    copyFailed: "Couldn't copy. Select the text and copy it by hand.",
    intro: "The key tells Sentinel which project the measurements belong to.",
    stepsTitle: "Connection steps", step1: "Create a key",
    step1Note: "The key is shown once. While you stay on this page, it's filled into the line in step 2 for you.",
    ready: "Your new key is ready.", readyNote: "Copy it now, it won't be shown again.",
    copied: "Copied", copy: "Copy", hide: "I've copied it, hide",
    keyName: "Key name", keyPlaceholder: "For example, production services", creating: "Creating", create: "Create key",
    ownerOnly: "Only a project owner or admin can create keys.",
    step2: "Connect your services", modeLabel: "Connection method", step3: "Check the connection",
    stopCheck: "Stop checking", check: "Check connection", recheck: "Check again", toOverview: "Go to overview",
    advanced: "Advanced", envTitle: "Environment name", releasesTitle: "Report releases",
    releasesNote: "Add this request to the end of your release step. If a new version went out shortly before an incident, you'll see it on the incident page. Replace the service and version with your own values.",
    watching: (usage: string) => `Watching ${usage}`,
    noLimit: "There's no limit on services. Plans differ only by the number of projects.",
    noServices: "No measurements yet. Your first service shows up here once it's connected.",
    upgrade: "Upgrade to Premium for more projects",
    keys: "Keys", active: (count: number) => `${count} active`, keysFailed: "Couldn't load the keys.",
    lastUsed: (when: string) => `Last used ${when}`, revokedLabel: "Revoked", revoke: "Revoke", noKeys: "No keys yet.",
    projectFailed: "Couldn't load the project. Refresh the page.",
    revokeTitle: "Revoke this key", revokeConfirm: "Yes, revoke it",
    revokeBody: "Services using this key won't be able to send measurements. This can't be undone.",
  },
});
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";

import ConfirmDialog from "../components/dashboard/ConfirmDialog.vue";
import { useSessionStore } from "../stores/session";
import { useToastStore } from "../stores/toast";
import { useWorkspaceStore } from "../stores/workspace";
import { createConnectionCheck, type CheckState } from "../workspace/connection-check";
import { collectorSnippet, composeConfigSnippet, composeServiceSnippet, type ConnectionMode, DEFAULT_ENVIRONMENT, deploymentSnippet, directSnippet, keyLine, planLabels, UPGRADE_PATH, usageLabel } from "../workspace/plan";
import { createIngestionKey, getIngestionKeys, revokeIngestionKey } from "../workspace/service";
import type { IngestionKey } from "../workspace/types";
import { CONNECTED_FLAG, DEMO_TOUR_FLAG, needsSetup, setFlag } from "../onboarding/first-run";
import { CHOICE_ORDER, PING_POLL_MS, PING_WAIT_MS, pingCommand, setupGuide as guide, setupStage, SLOW_AFTER_MS } from "../onboarding/setup-guide";
import { useSetupProgressStore } from "../stores/setup-progress";
import { useTourStore } from "../stores/tour";

const session = useSessionStore();
const workspace = useWorkspaceStore();
const toasts = useToastStore();
const keys = ref<IngestionKey[]>([]);
const keysFailed = ref(false);
const label = ref("");
const creating = ref(false);
const issued = ref<{ prefix: string; token: string } | null>(null);
const copied = ref("");
const mode = ref<ConnectionMode>("direct");
const checkState = ref<CheckState>("idle");
const arrived = ref<string[]>([]);
const revoking = ref<IngestionKey | null>(null);

const current = computed(() => workspace.current);
const origin = window.location.origin;
const modes = computed<{ id: ConnectionMode; label: string; hint: string }[]>(() => words().modes);
// The fresh secret lives only in this component; it is never stored or logged.
const secret = computed(() => issued.value?.token ?? null);
const blocks = computed<{ id: string; title: string; body: string }[]>(() => {
  if (mode.value === "direct") return [{ id: "direct", title: words().envVars, body: directSnippet(origin, secret.value) }];
  if (mode.value === "compose") {
    return [
      { id: "env", title: ".env", body: keyLine(secret.value, "dotenv") },
      { id: "compose", title: "docker-compose.yml", body: composeServiceSnippet() },
      { id: "compose-config", title: "sentinel-collector.yaml", body: composeConfigSnippet(origin) },
    ];
  }
  return [
    { id: "collector-env", title: words().collectorEnv, body: keyLine(secret.value) },
    { id: "collector", title: words().collectorConfig, body: collectorSnippet(origin) },
  ];
});
const modeHint = computed(() => modes.value.find((item) => item.id === mode.value)?.hint ?? "");
const checkText = computed(() => {
  if (checkState.value === "waiting") return words().waiting;
  if (checkState.value === "connected") return words().connected(arrived.value);
  if (checkState.value === "expired") return words().expired;
  return words().idle;
});
const check = createConnectionCheck({
  refresh: () => workspace.refresh(),
  services: () => workspace.current?.services ?? [],
  onNew: (names) => {
    arrived.value = names;
    toasts.success(words().connectedToast(names));
  },
  onState: (state) => { checkState.value = state; },
});
function startCheck() { arrived.value = []; check.start(); }
const deploySnippet = computed(() => deploymentSnippet(window.location.origin));
const activeKeys = computed(() => keys.value.filter((key) => key.active));
const say = computed(() => {
  if (!current.value) return "";
  if (!current.value.service_count) return words().sayEmpty;
  return words().sayWatching(current.value.service_count);
});

function dateLabel(value: string | null): string {
  if (!value) return words().unused;
  return new Date(value).toLocaleString(intlLocale(), { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
}

async function loadKeys() {
  try {
    keys.value = (await session.withFreshAccess((token) => getIngestionKeys(token))).results;
    keysFailed.value = false;
  } catch {
    keysFailed.value = true;
  }
}

async function createKey() {
  creating.value = true;
  try {
    const result = await session.withFreshAccess((token) => createIngestionKey(token, label.value.trim()));
    issued.value = { prefix: result.key.prefix, token: result.token };
    label.value = "";
    reopened.value = null;
    await loadKeys();
  } catch {
    toasts.error(words().createFailed);
  } finally {
    creating.value = false;
  }
}

async function revokeConfirmed() {
  const key = revoking.value;
  revoking.value = null;
  if (!key) return;
  try {
    await session.withFreshAccess((token) => revokeIngestionKey(token, key.id));
    if (issued.value?.prefix === key.prefix) issued.value = null;
    toasts.success(words().revoked(key.label || words().unnamed));
    await loadKeys();
  } catch {
    toasts.error(words().revokeFailed);
  }
}

async function copy(kind: string, text: string) {
  // Copying is the moment the person goes to apply a block. When the clipboard is blocked
  // they copy it by hand, so watching starts either way.
  if (kind === "ping" && pingState.value !== "waiting") startPing();
  else if (kind !== "token" && kind !== "deploy" && kind !== "ping") {
    copiedBlock.value = true;
    if (checkState.value !== "waiting") startCheck();
  }
  try {
    await navigator.clipboard.writeText(text);
    copied.value = kind;
    window.setTimeout(() => { if (copied.value === kind) copied.value = ""; }, 2000);
  } catch {
    copied.value = "";
    toasts.error(words().copyFailed);
  }
}

// Guided setup (spec first-run-onboarding): an empty project walks through one step at a time.
// It stays guided for this visit after the first service connects, so the success panel shows.
const router = useRouter();
const tour = useTourStore();
const progress = useSetupProgressStore();
const flags = () => (typeof window === "undefined" ? null : window.sessionStorage);
const guided = ref(false);
watch(current, (value) => { if (needsSetup(value)) guided.value = true; }, { immediate: true });
const CHOICE_KEY = "sentinel-setup-choice";
const savedChoice = (() => { try { return flags()?.getItem(CHOICE_KEY) as ConnectionMode | null; } catch { return null; } })();
const choice = ref<ConnectionMode | null>(savedChoice && CHOICE_ORDER.includes(savedChoice) ? savedChoice : null);
watch(choice, (value) => {
  if (value) mode.value = value;
  try { if (value) flags()?.setItem(CHOICE_KEY, value); else flags()?.removeItem(CHOICE_KEY); } catch { /* The choice is asked again next time. */ }
}, { immediate: true });
const copiedBlock = ref(false);
const stage = computed(() => setupStage({
  hasKey: Boolean(issued.value) || activeKeys.value.length > 0,
  chosen: choice.value !== null,
  copied: copiedBlock.value,
  checking: checkState.value !== "idle",
}));
// "Değiştir" reopens a finished step; moving on closes it again. While the check waits, the
// connection settings stay open, so they can still be copied by hand.
const reopened = ref<1 | 2 | null>(null);
const openStep = computed(() => reopened.value ?? (stage.value === 3 ? 2 : stage.value));
watch(stage, (value) => { reopened.value = null; if (guided.value) progress.set(value); }, { immediate: true });
const keyLabel = computed(() => activeKeys.value[0]?.label || words().unnamed);
const connected = computed(() => guided.value && (checkState.value === "connected" || (current.value?.service_count ?? 0) > 0));
watch(connected, (value) => { if (value) setFlag(flags(), CONNECTED_FLAG); });
const canOpenDemo = computed(() => !current.value?.is_demo && workspace.available.some((item) => item.slug === "demo"));

function openDemo() {
  setFlag(flags(), DEMO_TOUR_FLAG);
  workspace.select("demo", "/genel-durum");
}
async function meetDashboard() {
  await router.push("/genel-durum");
  tour.start();
}
async function toOverview() {
  await router.push("/genel-durum");
  tour.maybeStart("overview");
}

// The test send: copying the line starts watching the key's last use.
type PingState = "idle" | "waiting" | "ok" | "expired";
const pingState = ref<PingState>("idle");
const ping = computed(() => (issued.value ? pingCommand(origin, issued.value.token) : ""));
let pingTimer: number | undefined;
let pingStarted = 0;
function stopPing() { window.clearTimeout(pingTimer); pingTimer = undefined; }
function startPing() {
  stopPing();
  pingState.value = "waiting";
  pingStarted = Date.now();
  const prefix = issued.value?.prefix;
  const tick = async () => {
    await loadKeys();
    if (keys.value.some((key) => key.prefix === prefix && key.last_used_at)) { pingState.value = "ok"; return; }
    if (Date.now() - pingStarted >= PING_WAIT_MS) { pingState.value = "expired"; return; }
    pingTimer = window.setTimeout(tick, PING_POLL_MS);
  };
  pingTimer = window.setTimeout(tick, PING_POLL_MS);
}
watch(() => issued.value?.prefix, () => { stopPing(); pingState.value = "idle"; });

// The no-data list: three minutes into the check, and again when it gives up.
const slow = ref(false);
let slowTimer: number | undefined;
watch(checkState, (state) => {
  window.clearTimeout(slowTimer);
  if (state === "waiting") { slow.value = false; slowTimer = window.setTimeout(() => { slow.value = true; }, SLOW_AFTER_MS); }
  if (state === "connected") slow.value = false;
});
const showChecklist = computed(() => slow.value || checkState.value === "expired");

onBeforeUnmount(() => { check.stop(); stopPing(); window.clearTimeout(slowTimer); });
onMounted(() => {
  void workspace.refresh();
  void loadKeys();
});
</script>

<template>
  <template v-if="current && guided">
    <section v-if="canOpenDemo && !connected" class="setup-demo" aria-labelledby="demo-title">
      <div>
        <h2 id="demo-title">{{ guide().demoTitle }}</h2>
        <p>{{ guide().demoText }}</p>
      </div>
      <button type="button" class="dash-btn dash-btn--secondary" @click="openDemo">{{ guide().demoAction }}</button>
    </section>

    <section v-if="connected" class="setup-card setup-success" aria-labelledby="success-title">
      <span class="setup-success-mark"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 5 5 9-10" /></svg></span>
      <h2 id="success-title" role="status">{{ guide().successTitle(arrived.length ? arrived : current.services.map((item) => item.service)) }}</h2>
      <p>{{ guide().successText }}</p>
      <div class="setup-success-actions">
        <button type="button" class="dash-btn" @click="meetDashboard">{{ guide().tourAction }} <span class="dash-arrow" aria-hidden="true">→</span></button>
        <button type="button" class="dash-btn dash-btn--quiet" @click="toOverview">{{ guide().overviewAction }}</button>
      </div>
    </section>

    <section v-else class="setup-card setup-guided" aria-labelledby="guided-title">
      <h2 id="guided-title" class="setup-say">{{ say }}</h2>
      <ol class="setup-progress" :aria-label="guide().progress">
        <li v-for="(name, index) in guide().stages" :key="name" :class="{ 'is-done': index + 1 < stage, 'is-current': index + 1 === stage }" :aria-current="index + 1 === stage ? 'step' : undefined">
          <span class="setup-progress-dot" aria-hidden="true">{{ index + 1 }}</span>{{ name }}
        </li>
      </ol>

      <div class="setup-gstep" :class="{ 'is-open': openStep === 1 }">
        <div v-if="openStep !== 1" class="setup-folded">
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 5 5 9-10" /></svg>
          <span>{{ guide().keyDone(keyLabel) }}</span>
          <button v-if="workspace.canManageKeys" type="button" class="dash-link" @click="reopened = 1">{{ guide().change }}</button>
        </div>
        <template v-else>
          <h3>{{ words().step1 }}</h3>
          <p class="setup-note">{{ words().step1Note }}</p>
          <form v-if="workspace.canManageKeys" class="setup-create" @submit.prevent="createKey">
            <label for="guided-key-label">{{ words().keyName }}</label>
            <div>
              <input id="guided-key-label" v-model="label" maxlength="64" :placeholder="words().keyPlaceholder" autocomplete="off" />
              <button type="submit" class="dash-btn" :disabled="creating">{{ creating ? words().creating : words().create }}</button>
            </div>
          </form>
          <p v-else class="setup-empty">{{ guide().readOnly }}</p>
        </template>
        <div v-if="issued" class="setup-issued" role="status">
          <p><strong>{{ words().ready }}</strong> {{ words().readyNote }}</p>
          <div class="setup-token">
            <code>{{ issued.token }}</code>
            <button type="button" class="dash-btn dash-btn--quiet" @click="copy('token', issued.token)">{{ copied === "token" ? words().copied : words().copy }}</button>
          </div>
          <div class="setup-test">
            <h4>{{ guide().testTitle }}</h4>
            <p class="setup-note">{{ guide().testText }}</p>
            <div class="setup-snippet">
              <pre><code>{{ ping }}</code></pre>
              <button type="button" class="dash-btn dash-btn--quiet" @click="copy('ping', ping)">{{ copied === "ping" ? words().copied : words().copy }}</button>
            </div>
            <p v-if="pingState !== 'idle'" class="setup-check" :data-state="pingState === 'ok' ? 'connected' : pingState" role="status" aria-live="polite">
              <span v-if="pingState === 'waiting'" class="setup-pulse" aria-hidden="true"></span>
              <template v-else-if="pingState === 'ok'"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 5 5 9-10" /></svg></template>
              {{ pingState === "waiting" ? guide().testWaiting : pingState === "ok" ? guide().testOk : guide().testExpired }}
              <button v-if="pingState === 'expired'" type="button" class="dash-link" @click="startPing">{{ guide().testAgain }}</button>
            </p>
          </div>
        </div>
      </div>

      <div class="setup-gstep" :class="{ 'is-open': openStep === 2, 'is-later': stage < 2 }">
        <h3 v-if="stage < 2">{{ words().step2 }}</h3>
        <div v-else-if="openStep !== 2" class="setup-folded">
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 5 5 9-10" /></svg>
          <span>{{ choice ? guide().choices[choice].label : words().step2 }}</span>
          <button type="button" class="dash-link" @click="reopened = 2">{{ guide().change }}</button>
        </div>
        <template v-else>
          <h3>{{ words().step2 }}</h3>
          <fieldset v-if="!choice" class="setup-choices">
            <legend>{{ guide().choiceTitle }}</legend>
            <label v-for="id in CHOICE_ORDER" :key="id" class="setup-choice">
              <input v-model="choice" type="radio" name="setup-choice" :value="id" />
              <strong>{{ guide().choices[id].label }}</strong>
              <span>{{ guide().choices[id].who }}</span>
            </label>
          </fieldset>
          <template v-else>
            <p class="setup-chosen"><strong>{{ guide().choices[choice].label }}</strong> <button type="button" class="dash-link" @click="choice = null">{{ guide().otherWay }}</button></p>
            <p class="setup-note">{{ modeHint }}</p>
            <div v-for="block in blocks" :key="block.id" class="setup-block">
              <p class="setup-file">{{ block.title }}</p>
              <div class="setup-snippet">
                <pre><code>{{ block.body }}</code></pre>
                <button type="button" class="dash-btn dash-btn--quiet" @click="copy(block.id, block.body)">{{ copied === block.id ? words().copied : words().copy }}</button>
              </div>
            </div>
          </template>
        </template>
      </div>

      <div class="setup-gstep" :class="{ 'is-open': stage === 3, 'is-later': stage < 3 }">
        <h3>{{ words().step3 }}</h3>
        <template v-if="stage === 3">
          <p class="setup-check" :data-state="checkState" role="status" aria-live="polite">
            <span v-if="checkState === 'waiting'" class="setup-pulse" aria-hidden="true"></span>
            {{ checkText }}
          </p>
          <div class="setup-check-actions">
            <button v-if="checkState === 'waiting'" type="button" class="dash-btn dash-btn--quiet" @click="check.stop()">{{ words().stopCheck }}</button>
            <button v-else type="button" class="dash-btn" @click="startCheck">{{ checkState === "idle" ? words().check : words().recheck }}</button>
          </div>
          <div v-if="showChecklist" class="setup-checklist">
            <h4>{{ guide().checklistTitle }}</h4>
            <ol>
              <li v-for="item in guide().checklist" :key="item">{{ item }}</li>
            </ol>
          </div>
        </template>
      </div>
    </section>
  </template>

  <section v-if="current && !guided" class="setup-intro" aria-labelledby="setup-title">
    <div class="setup-intro-text">
      <h2 id="setup-title" class="setup-say">{{ say }}</h2>
      <p class="dash-note">{{ words().intro }}</p>
    </div>
  </section>

  <section v-if="current && !guided" class="setup-card setup-steps" aria-labelledby="steps-title">
    <div class="dash-section-head"><h2 id="steps-title">{{ words().stepsTitle }}</h2></div>
    <ol class="setup-flow">
      <li>
        <h3>{{ words().step1 }}</h3>
        <p class="setup-note">{{ words().step1Note }}</p>
          <div v-if="issued" class="setup-issued" role="status">
            <p><strong>{{ words().ready }}</strong> {{ words().readyNote }}</p>
            <div class="setup-token">
              <code>{{ issued.token }}</code>
              <button type="button" class="dash-btn dash-btn--quiet" @click="copy('token', issued.token)">{{ copied === "token" ? words().copied : words().copy }}</button>
            </div>
            <button type="button" class="dash-link setup-dismiss" @click="issued = null">{{ words().hide }}</button>
          </div>
          <form v-if="workspace.canManageKeys" class="setup-create" @submit.prevent="createKey">
            <label for="key-label">{{ words().keyName }}</label>
            <div>
              <input id="key-label" v-model="label" maxlength="64" :placeholder="words().keyPlaceholder" autocomplete="off" />
              <button type="submit" class="dash-btn" :disabled="creating">{{ creating ? words().creating : words().create }}</button>
            </div>
          </form>
          <p v-else class="setup-empty">{{ words().ownerOnly }}</p>
      </li>
      <li>
        <h3>{{ words().step2 }}</h3>
        <div class="setup-modes" role="radiogroup" :aria-label="words().modeLabel">
          <label v-for="item in modes" :key="item.id" class="setup-mode" :class="{ 'setup-mode--on': mode === item.id }">
            <input v-model="mode" type="radio" name="connection-mode" :value="item.id" />
            <span>{{ item.label }}</span>
          </label>
        </div>
        <p class="setup-note">{{ modeHint }}</p>
        <div v-for="block in blocks" :key="block.id" class="setup-block">
          <p class="setup-file">{{ block.title }}</p>
          <div class="setup-snippet">
            <pre><code>{{ block.body }}</code></pre>
            <button type="button" class="dash-btn dash-btn--quiet" @click="copy(block.id, block.body)">{{ copied === block.id ? words().copied : words().copy }}</button>
          </div>
        </div>
      </li>
      <li>
        <h3>{{ words().step3 }}</h3>
        <p class="setup-check" :data-state="checkState" role="status" aria-live="polite">
          <span v-if="checkState === 'waiting'" class="setup-pulse" aria-hidden="true"></span>
          <svg v-else-if="checkState === 'connected'" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 5 5 9-10" /></svg>
          {{ checkText }}
        </p>
        <div class="setup-check-actions">
          <button v-if="checkState === 'waiting'" type="button" class="dash-btn dash-btn--quiet" @click="check.stop()">{{ words().stopCheck }}</button>
          <button v-else type="button" class="dash-btn" @click="startCheck">{{ checkState === "idle" ? words().check : words().recheck }}</button>
          <RouterLink v-if="checkState === 'connected'" class="dash-link" to="/genel-durum">{{ words().toOverview }} <span class="dash-arrow" aria-hidden="true">→</span></RouterLink>
        </div>
      </li>
    </ol>

    <details class="setup-advanced">
      <summary>{{ words().advanced }}</summary>
      <div class="setup-advanced-body">
        <h3 class="setup-subhead">{{ words().envTitle }}</h3>
        <p v-if="locale === 'tr'" class="setup-note">Ayarlar ölçümleri <code>{{ DEFAULT_ENVIRONMENT }}</code> ortamı olarak gönderir. Test ortamınızı ayrı görmek için <code>deployment.environment.name</code> değerini örneğin <code>staging</code> yapın. Küçük harf, rakam ve tire kullanın.</p>
        <p v-else class="setup-note">The settings send measurements as the <code>{{ DEFAULT_ENVIRONMENT }}</code> environment. To see a test environment separately, set <code>deployment.environment.name</code> to something like <code>staging</code>. Use lowercase letters, numbers and hyphens.</p>
        <h3 class="setup-subhead">{{ words().releasesTitle }}</h3>
        <p class="setup-note">{{ words().releasesNote }}</p>
        <div class="setup-snippet">
          <pre><code>{{ deploySnippet }}</code></pre>
          <button type="button" class="dash-btn dash-btn--quiet" @click="copy('deploy', deploySnippet)">{{ copied === "deploy" ? words().copied : words().copy }}</button>
        </div>
      </div>
    </details>
  </section>

  <component :is="guided ? 'details' : 'div'" v-if="current" :class="guided ? 'setup-card setup-more' : 'setup-rest'">
    <template v-if="guided">
      <summary>{{ guide().more }}</summary>
      <div class="setup-advanced-body">
        <h3 class="setup-subhead">{{ words().envTitle }}</h3>
        <p v-if="locale === 'tr'" class="setup-note">Ayarlar ölçümleri <code>{{ DEFAULT_ENVIRONMENT }}</code> ortamı olarak gönderir. Test ortamınızı ayrı görmek için <code>deployment.environment.name</code> değerini örneğin <code>staging</code> yapın. Küçük harf, rakam ve tire kullanın.</p>
        <p v-else class="setup-note">The settings send measurements as the <code>{{ DEFAULT_ENVIRONMENT }}</code> environment. To see a test environment separately, set <code>deployment.environment.name</code> to something like <code>staging</code>. Use lowercase letters, numbers and hyphens.</p>
        <h3 class="setup-subhead">{{ words().releasesTitle }}</h3>
        <p class="setup-note">{{ words().releasesNote }}</p>
        <div class="setup-snippet">
          <pre><code>{{ deploySnippet }}</code></pre>
          <button type="button" class="dash-btn dash-btn--quiet" @click="copy('deploy', deploySnippet)">{{ copied === "deploy" ? words().copied : words().copy }}</button>
        </div>
      </div>
    </template>
  <div class="setup-grid">
    <section class="setup-card" aria-labelledby="plan-title">
      <div class="dash-section-head">
        <h2 id="plan-title">Plan</h2>
        <span class="setup-plan" :data-plan="current.plan">{{ planLabels[current.plan] }}</span>
      </div>
      <p class="setup-usage">{{ words().watching(usageLabel(current)) }}</p>
      <p class="setup-note">{{ words().noLimit }}</p>
      <ul v-if="current.services.length" class="setup-services">
        <li v-for="item in current.services" :key="`${item.environment}/${item.service}`">
          <strong>{{ item.service }}</strong>
        </li>
      </ul>
      <p v-else class="setup-empty">{{ words().noServices }}</p>
      <RouterLink v-if="current.plan === 'free' && !workspace.isSuperuser" class="dash-link" :to="UPGRADE_PATH">{{ words().upgrade }} <span class="dash-arrow" aria-hidden="true">→</span></RouterLink>
    </section>

    <section class="setup-card" aria-labelledby="keys-title">
      <div class="dash-section-head"><h2 id="keys-title">{{ words().keys }}</h2><span class="setup-count">{{ words().active(activeKeys.length) }}</span></div>
      <p v-if="keysFailed" class="setup-error" role="alert">{{ words().keysFailed }}</p>
      <ul v-else-if="keys.length" class="setup-keys">
        <li v-for="key in keys" :key="key.id" :class="{ 'setup-key--revoked': !key.active }">
          <div>
            <strong>{{ key.label || words().unnamed }}</strong>
            <span><code>snt_{{ key.prefix }}_…</code> · {{ key.active ? words().lastUsed(dateLabel(key.last_used_at)) : words().revokedLabel }}</span>
          </div>
          <button v-if="key.active && workspace.canManageKeys" type="button" class="dash-btn dash-btn--quiet" @click="revoking = key">{{ words().revoke }}</button>
        </li>
      </ul>
      <p v-else class="setup-empty">{{ words().noKeys }}</p>
    </section>
  </div>
  </component>


  <p v-if="!current && workspace.failed" class="setup-error" role="alert">{{ words().projectFailed }}</p>

  <ConfirmDialog :open="Boolean(revoking)" :title="words().revokeTitle" :confirm-label="words().revokeConfirm" @confirm="revokeConfirmed" @cancel="revoking = null">
    {{ words().revokeBody }}
  </ConfirmDialog>
</template>

<style scoped>
.setup-intro { display: flex; flex-wrap: wrap; align-items: center; gap: 24px; padding: 20px; border: 1px solid var(--color-line); border-radius: var(--radius-lg); background: var(--color-card); }
.setup-intro-text { display: flex; flex: 1 1 380px; flex-direction: column; gap: 10px; min-width: 0; }
.setup-say { margin: 0; color: var(--color-heading); font-size: var(--text-lg); font-weight: 600; line-height: 1.35; }
.setup-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); gap: 20px; align-items: start; }
.setup-card { display: flex; flex-direction: column; gap: 16px; padding: 22px 24px; border: 1px solid var(--color-line); border-radius: var(--radius-lg); background: var(--color-card); }
.setup-plan { padding: 4px 12px; border-radius: 999px; background: var(--color-surface-alt); color: var(--color-heading); font-size: var(--text-sm); font-weight: 600; }
.setup-plan[data-plan="premium"], .setup-plan[data-plan="enterprise"] { background: var(--color-primary); color: var(--color-on-primary); }
.setup-usage { margin: 0; color: var(--color-muted); font-size: var(--text-base); }
.setup-usage strong { color: var(--color-heading); font-size: var(--text-xl); font-weight: 600; letter-spacing: -.02em; }
.setup-services, .setup-keys { display: grid; gap: 0; margin: 0; padding: 0; border-top: 1px solid var(--color-line); list-style: none; }
.setup-services li { display: flex; justify-content: space-between; gap: 12px; padding: 10px 2px; border-bottom: 1px solid var(--color-line); font-size: var(--text-base); }
.setup-services strong { color: var(--color-heading); font-weight: 600; }
.setup-services span { color: var(--color-muted); }
.setup-keys li { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 2px; border-bottom: 1px solid var(--color-line); }
.setup-keys li > div { display: grid; gap: 3px; min-width: 0; }
.setup-keys strong { color: var(--color-heading); font-size: var(--text-base); font-weight: 600; }
.setup-keys span { color: var(--color-muted); font-size: var(--text-sm); }
.setup-key--revoked strong, .setup-key--revoked span { opacity: .6; }
.setup-keys .dash-btn, .setup-token .dash-btn, .setup-snippet .dash-btn { min-height: 38px; padding: 0 14px; flex: none; }
.setup-count { color: var(--color-muted); font-size: var(--text-sm); }
.setup-create { display: grid; gap: 8px; }
.setup-create label { color: var(--color-heading); font-size: var(--text-base); font-weight: 600; }
.setup-create > div { display: flex; flex-wrap: wrap; gap: 10px; }
.setup-create input { flex: 1 1 200px; min-height: 46px; min-width: 0; padding: 0 12px; border: 1px solid var(--color-control-line); border-radius: var(--radius-lg); background: var(--color-control); color: var(--color-ink); font: inherit; font-size: var(--text-base); }
.setup-create input:focus { border-color: var(--color-primary); outline: 3px solid color-mix(in srgb, var(--color-primary) 25%, transparent); }
.setup-issued { display: grid; gap: 10px; padding: 14px; border: 1px solid var(--color-primary); border-radius: var(--radius-lg); background: var(--color-surface-alt); }
.setup-issued p { margin: 0; color: var(--color-ink); font-size: var(--text-base); line-height: 1.5; }
.setup-token { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.setup-token code { flex: 1; min-width: 0; overflow-wrap: anywhere; word-break: break-all; padding: 10px 12px; border-radius: var(--radius-md); background: var(--color-card); color: var(--color-heading); font-size: var(--text-sm); }
.setup-dismiss { justify-self: start; padding: 0; border: 0; background: none; cursor: pointer; }
.setup-empty { margin: 0; color: var(--color-muted); font-size: var(--text-base); line-height: 1.5; }
.setup-error { margin: 0; color: var(--color-danger); font-size: var(--text-base); }
.setup-flow { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0; min-width: 0; margin: 0; padding: 0; counter-reset: step; list-style: none; }
.setup-flow > li > * { min-width: 0; }
.setup-flow .setup-note { overflow-wrap: anywhere; }
.setup-flow > li { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; align-content: start; position: relative; min-width: 0; padding: 0 0 26px 48px; counter-increment: step; font-size: var(--text-base); line-height: 1.5; color: var(--color-ink); }
.setup-flow > li::before { content: counter(step); position: absolute; top: 0; left: 0; display: grid; width: 30px; height: 30px; place-items: center; border: 2px solid var(--color-primary); border-radius: 50%; background: var(--color-card); color: var(--color-heading); font-weight: 600; }
.setup-flow > li:not(:last-child)::after { content: ""; position: absolute; top: 34px; bottom: 4px; left: 14px; width: 2px; background: var(--color-line); }
.setup-flow h3 { margin: 4px 0 0; color: var(--color-heading); font-size: var(--text-md); font-weight: 600; }
.setup-steps strong { color: var(--color-heading); font-weight: 600; }
.setup-modes { display: inline-flex; flex-wrap: wrap; gap: 4px; justify-self: start; padding: 4px; border: 1px solid var(--color-line); border-radius: var(--radius-lg); background: var(--color-surface-alt); }
.setup-mode { position: relative; display: inline-flex; min-height: 38px; align-items: center; padding: 0 14px; border-radius: var(--radius-md); color: var(--color-muted); font-size: var(--text-base); font-weight: 600; cursor: pointer; }
.setup-mode input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
.setup-mode--on { background: var(--color-card); color: var(--color-heading); box-shadow: 0 1px 3px rgba(22, 36, 53, .12); }
.setup-mode:has(input:focus-visible) { outline: 3px solid var(--color-focus); outline-offset: 2px; }
.setup-block { display: grid; gap: 6px; min-width: 0; }
.setup-file { margin: 0; color: var(--color-muted); font-family: var(--font-mono, ui-monospace, monospace); font-size: var(--text-xs); font-weight: 600; }
.setup-check { display: flex; align-items: center; gap: 10px; margin: 0; padding: 12px 14px; border-radius: var(--radius-lg); background: var(--color-surface-alt); color: var(--color-ink); }
.setup-check[data-state="connected"] { background: var(--color-toast-success-bg); color: var(--color-toast-success-ink); }
.setup-check svg { flex: none; }
.setup-pulse { flex: none; width: 10px; height: 10px; border-radius: 50%; background: var(--color-primary); animation: setup-pulse 1.4s ease-in-out infinite; }
@keyframes setup-pulse { 0%, 100% { opacity: .35; transform: scale(.85); } 50% { opacity: 1; transform: scale(1.1); } }
@media (prefers-reduced-motion: reduce) { .setup-pulse { animation: none; } }
.setup-check-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 14px; }
.setup-advanced { min-width: 0; padding-top: 14px; border-top: 1px solid var(--color-line); }
.setup-advanced .setup-note { overflow-wrap: anywhere; }
.setup-advanced summary { color: var(--color-heading); font-size: var(--text-base); font-weight: 600; cursor: pointer; transition: color 170ms ease; }
@media (hover: hover) { .setup-advanced summary:hover { color: var(--color-link); } }
.setup-advanced-body { display: grid; grid-template-columns: minmax(0, 1fr); gap: 10px; min-width: 0; margin-top: 12px; }
.setup-steps code, .setup-keys code { font-size: var(--text-xs); }
/* Long commands scroll inside the block instead of widening the page. */
.setup-steps { min-width: 0; }
.setup-snippet { position: relative; min-width: 0; max-width: 100%; }
.setup-subhead { margin: 8px 0 0; color: var(--color-heading); font-size: var(--text-md); font-weight: 600; }
.setup-note { margin: 0; font-size: var(--text-base); line-height: 1.6; }
.setup-snippet pre { margin: 0; overflow-x: auto; white-space: pre; overflow-wrap: normal; padding: 18px 120px 18px 20px; border-radius: var(--radius-lg); background: var(--color-scene); color: var(--color-band-ink); font-size: var(--text-sm); line-height: 1.6; }
.setup-snippet .dash-btn { position: absolute; top: 10px; right: 10px; }
/* Guided setup for an empty project (spec first-run-onboarding). */
.setup-rest { display: contents; }
.setup-demo { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px 24px; padding: 18px 22px; border: 1px solid var(--color-line); border-radius: var(--radius-lg); background: var(--color-surface-alt); }
.setup-demo h2 { margin: 0; color: var(--color-heading); font-size: var(--text-md); font-weight: 600; }
.setup-demo p { margin: 4px 0 0; color: var(--color-muted); font-size: var(--text-base); line-height: 1.5; }
.setup-guided { gap: 0; }
.setup-guided > .setup-say { margin-bottom: 16px; }
.setup-progress { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin: 0 0 8px; padding: 0; list-style: none; }
.setup-progress li { display: flex; align-items: center; gap: 8px; padding-top: 10px; border-top: 3px solid var(--color-line); color: var(--color-muted); font-size: var(--text-sm); font-weight: 600; }
.setup-progress li.is-done { border-top-color: var(--color-primary); color: var(--color-heading); }
.setup-progress li.is-current { border-top-color: var(--color-primary); color: var(--color-heading); }
.setup-progress-dot { display: inline-grid; width: 22px; height: 22px; place-items: center; border: 1.5px solid currentColor; border-radius: 50%; font-size: var(--text-xs); }
.setup-progress li.is-done .setup-progress-dot, .setup-progress li.is-current .setup-progress-dot { border-color: var(--color-primary); background: var(--color-primary); color: var(--color-on-primary); }
.setup-gstep { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; min-width: 0; padding: 18px 0; border-top: 1px solid var(--color-line); }
.setup-gstep:last-child { padding-bottom: 0; }
.setup-gstep h3 { margin: 0; color: var(--color-heading); font-size: var(--text-md); font-weight: 600; }
.setup-gstep.is-later h3 { color: var(--color-muted); font-weight: 500; }
.setup-gstep h4 { margin: 0; color: var(--color-heading); font-size: var(--text-base); font-weight: 600; }
.setup-folded { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; color: var(--color-heading); font-size: var(--text-base); }
.setup-folded svg { color: var(--color-toast-success-ink); }
.setup-folded .dash-link, .setup-chosen .dash-link, .setup-check .dash-link { padding: 0; border: 0; background: none; font: inherit; font-weight: 600; cursor: pointer; }
.setup-test { display: grid; gap: 8px; min-width: 0; padding-top: 12px; border-top: 1px solid var(--color-line); }
.setup-choices { display: grid; gap: 10px; min-width: 0; margin: 0; padding: 0; border: 0; }
.setup-choices legend { margin-bottom: 10px; padding: 0; color: var(--color-heading); font-size: var(--text-base); font-weight: 600; }
.setup-choice { position: relative; display: grid; gap: 4px; padding: 14px 16px; border: 1px solid var(--color-control-line); border-radius: var(--radius-lg); background: var(--color-card); cursor: pointer; transition: border-color 160ms ease, background-color 160ms ease; }
.setup-choice input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
.setup-choice strong { color: var(--color-heading); font-size: var(--text-base); font-weight: 600; }
.setup-choice span { color: var(--color-muted); font-size: var(--text-sm); }
@media (hover: hover) { .setup-choice:hover { border-color: var(--color-primary); } }
.setup-choice:has(input:focus-visible) { outline: 3px solid var(--color-focus); outline-offset: 2px; }
.setup-chosen { display: flex; flex-wrap: wrap; align-items: baseline; gap: 12px; margin: 0; color: var(--color-heading); font-size: var(--text-base); }
.setup-checklist { display: grid; gap: 8px; padding: 14px 16px; border: 1px solid var(--color-line); border-radius: var(--radius-lg); }
.setup-checklist ol { display: grid; gap: 6px; margin: 0; padding-left: 20px; color: var(--color-ink); font-size: var(--text-base); line-height: 1.5; }
.setup-success { align-items: flex-start; }
.setup-success h2 { margin: 0; color: var(--color-heading); font-size: var(--text-lg); font-weight: 600; }
.setup-success p { margin: 0; color: var(--color-muted); font-size: var(--text-base); }
.setup-success-mark { display: grid; width: 40px; height: 40px; place-items: center; border-radius: 50%; background: var(--color-toast-success-bg); color: var(--color-toast-success-ink); }
.setup-success-actions { display: flex; flex-wrap: wrap; gap: 10px; }
.setup-more { gap: 16px; }
.setup-more > summary { color: var(--color-heading); font-size: var(--text-base); font-weight: 600; cursor: pointer; }
@media (hover: hover) { .setup-more > summary:hover { color: var(--color-link); } }
.setup-more .setup-grid .setup-card { padding: 18px 0 0; border: 0; border-top: 1px solid var(--color-line); border-radius: 0; }
@media (max-width: 900px) {
  .setup-grid { grid-template-columns: 1fr; }
  .setup-flow > li { padding-left: 40px; }
  .setup-snippet pre { padding: 58px 16px 16px; }
}
</style>
