/** Guided setup for an empty project (spec first-run-onboarding): copy and pure rules. */
import { defineCopy } from "../i18n";
import type { ConnectionMode } from "../workspace/plan";

export type SetupStage = 1 | 2 | 3;

/** Key → connection → check. A step counts as reached once the one before it is done. */
export function setupStage(state: { hasKey: boolean; chosen: boolean; copied: boolean; checking: boolean }): SetupStage {
  if (!state.hasKey) return 1;
  if (!state.chosen || !(state.copied || state.checking)) return 2;
  return 3;
}

/** The test send: one request with the key, nothing stored (`POST /api/otlp/v1/ping`). */
export function pingCommand(origin: string, secret: string): string {
  return `curl -sS -X POST -H "Authorization: Bearer ${secret}" ${origin}/api/otlp/v1/ping`;
}

export const PING_POLL_MS = 3000;
export const PING_WAIT_MS = 2 * 60 * 1000;
/** When the no-data list appears while the connection check is still waiting. */
export const SLOW_AFTER_MS = 3 * 60 * 1000;

export const CHOICE_ORDER: ConnectionMode[] = ["compose", "direct", "collector"];

export const setupGuide = defineCopy({
  tr: {
    progress: "Kurulum adımları",
    stages: ["Anahtar", "Bağlantı", "Kontrol"],
    change: "Değiştir",
    keyDone: (label: string) => `${label} anahtarı hazır.`,
    demoTitle: "Önce örnek veriyle gezin",
    demoText: "Demo projede servisler, olaylar ve grafikler hazır. Tur her ekranı bu verilerle tanıtır.",
    demoAction: "Demo projeyi aç",
    choiceTitle: "Servisleriniz nasıl çalışıyor?",
    choices: {
      compose: { label: "Docker Compose kullanıyorum", who: "Servisler aynı compose dosyasında çalışıyor." },
      direct: { label: "Uygulamam zaten OpenTelemetry kullanıyor", who: "Servis ölçümlerini OpenTelemetry kütüphanesiyle üretiyor." },
      collector: { label: "Bir OpenTelemetry Collector'ım var", who: "Ölçümler zaten bir Collector üzerinden geçiyor." },
    } as Record<ConnectionMode, { label: string; who: string }>,
    otherWay: "Başka bir yol seçin",
    testTitle: "Anahtarı deneyin",
    testText: "Bu satırı servislerin çalıştığı makinede çalıştırın. Ölçüm kaydedilmez.",
    testWaiting: "Deneme isteği bekleniyor…",
    testOk: "Anahtar ve adres doğru.",
    testExpired: "Deneme isteği 2 dakika içinde gelmedi. Anahtarın eksiksiz kopyalandığından ve bu adrese makineden ulaşılabildiğinden emin olun.",
    testAgain: "Yeniden dene",
    checklistTitle: "Ölçüm gelmiyorsa",
    checklist: [
      "Servisi ayarları ekledikten sonra yeniden başlatın.",
      "Anahtarın bu sayfada oluşturulan ve iptal edilmemiş anahtar olduğundan emin olun. Deneme satırı bunu doğrular.",
      "Servisin çalıştığı makineden Sentinel adresine ulaşılabildiğini kontrol edin. Deneme satırı bunu da doğrular.",
      "Ortam adının ayarlardakiyle aynı olduğunu kontrol edin.",
    ],
    successTitle: (names: string[]) => (names.length ? `${names.join(", ")} bağlandı.` : "İlk servisiniz bağlandı."),
    successText: "Ölçümler birkaç dakika içinde grafiklerde görünür.",
    tourAction: "Paneli tanıyın",
    overviewAction: "Genel duruma git",
    more: "Diğer ayarlar",
    readOnly: "Anahtarı proje sahibi ya da yöneticisi oluşturur.",
  },
  en: {
    progress: "Setup steps",
    stages: ["Key", "Connection", "Check"],
    change: "Change",
    keyDone: (label: string) => `The ${label} key is ready.`,
    demoTitle: "Explore with sample data first",
    demoText: "The demo project has services, incidents and charts ready. The tour introduces each screen with that data.",
    demoAction: "Open the demo project",
    choiceTitle: "How do your services run?",
    choices: {
      compose: { label: "I use Docker Compose", who: "The services run from the same compose file." },
      direct: { label: "My app already uses OpenTelemetry", who: "The service produces its measurements with an OpenTelemetry library." },
      collector: { label: "I have an OpenTelemetry Collector", who: "Measurements already pass through a Collector." },
    } as Record<ConnectionMode, { label: string; who: string }>,
    otherWay: "Choose another way",
    testTitle: "Try the key",
    testText: "Run this line on the machine where the services run. No measurement is stored.",
    testWaiting: "Waiting for the test request…",
    testOk: "The key and the address are correct.",
    testExpired: "The test request didn't arrive within 2 minutes. Make sure the key was copied in full and this address can be reached from the machine.",
    testAgain: "Try again",
    checklistTitle: "If no measurements arrive",
    checklist: [
      "Restart the service after adding the settings.",
      "Make sure the key is the one created on this page and not revoked. The test line confirms this.",
      "Check that the Sentinel address can be reached from the machine the service runs on. The test line confirms this too.",
      "Check that the environment name matches the settings.",
    ],
    successTitle: (names: string[]) => (names.length ? `${names.join(", ")} connected.` : "Your first service is connected."),
    successText: "Measurements show up on the charts within a few minutes.",
    tourAction: "Get to know the dashboard",
    overviewAction: "Go to overview",
    more: "Other settings",
    readOnly: "A project owner or admin creates the key.",
  },
});
