/**
 * The dashboard tour (spec first-run-onboarding): one card per page part, in page order,
 * then a closing card. Pure data and rules; the store moves between pages.
 */
import { defineCopy } from "../i18n";

export type TourPage = "overview" | "service" | "incidents" | "notifications" | "experiments";

export interface TourStep {
  id: string;
  /** The page the step lives on; the closing card has none and stays where it is. */
  page: TourPage | null;
  /** `data-tour` value of the highlighted part; null shows the card centred. */
  target: string | null;
  title: string;
  text: string;
}

export const TOUR_STORAGE_KEY = "sentinel-dashboard-intro-seen";

type Words = { title: string; text: string };
type StepId = "status" | "figures" | "lines" | "map" | "charts" | "checks" | "releases" | "deps" | "list" | "steps" | "notifications" | "experiments" | "done";

const LAYOUT: Array<{ id: StepId; page: TourPage | null; target: string | null }> = [
  { id: "status", page: "overview", target: "ov-status" },
  { id: "figures", page: "overview", target: "ov-figures" },
  { id: "lines", page: "overview", target: "ov-lines" },
  { id: "map", page: "overview", target: "ov-map" },
  { id: "charts", page: "service", target: "svc-charts" },
  { id: "checks", page: "service", target: "svc-checks" },
  { id: "releases", page: "service", target: "svc-releases" },
  { id: "deps", page: "service", target: "svc-deps" },
  { id: "list", page: "incidents", target: "inc-list" },
  { id: "steps", page: "incidents", target: "inc-steps" },
  { id: "notifications", page: "notifications", target: "notifications" },
  { id: "experiments", page: "experiments", target: "experiments" },
  { id: "done", page: null, target: null },
];

const words = defineCopy<Record<StepId, Words>>({
  tr: {
    status: { title: "Şu anki durum", text: "Bu satır süren olayı ya da projenin genel halini tek cümleyle söyler. Bir olay sürüyorsa satıra tıklayınca o olay açılır." },
    figures: { title: "Dört temel sayı", text: "Açık olaylar, normalinden yavaş servisler, en yavaş servis ve hatalı istekler. Her sayının altındaki satır ilgili servisi gösterir." },
    lines: { title: "Servislerin seyri", text: "Her çizgi bir servistir. Kalın çizgiler normalinden sapan servislerdir. Sağ üstteki seçimle yanıt süresi, hata ve trafik arasında geçilir." },
    map: { title: "Sapma haritası", text: "Her satır bir servis, her kare kısa bir zaman dilimidir. Koyulaşan kareler servisin normalinden saptığı dakikalardır." },
    charts: { title: "Servis grafikleri", text: "Seçili servisin yanıt süresi, hataları ve trafiği. Gölgeli alan o servisin normal aralığıdır. Bir grafiğin üstünde gezinince o dakikanın değerleri üç grafikte birden görünür." },
    checks: { title: "Kontroller", text: "Yanıt süresi, hata oranı ve trafik normal aralığıyla karşılaştırılır. Farklı görünen satır, değerin hangi dakikalarda farklı olduğunu söyler." },
    releases: { title: "Sürümler", text: "Bildirilen yeni sürümler burada listelenir ve grafiklerde ince çizgi olarak görünür. Bir sorun yayından hemen sonra başladıysa buradan anlaşılır." },
    deps: { title: "Bağlantılar", text: "Bu servisi çağıran ve bu servisin çağırdığı servisler. Bir sorunun hangi servisten geldiğini izlemeye yarar." },
    list: { title: "Olaylar", text: "Birbiriyle ilişkili sapmalar tek olayda toplanır. Listeden bir olay seçince ayrıntısı yanında açılır." },
    steps: { title: "Bir olayın üç bölümü", text: "Sapma neyin değiştiğini, Olay hangi servislerin etkilendiğini, İlk adım önce nereye bakılacağını gösterir. Sentinel önerisi yalnızca yol gösterir, karar sizindir." },
    notifications: { title: "Bildirimler", text: "Yeni olaylar ve durum değişiklikleri burada toplanır. Okunmamış bildirimlerin sayısı menüde görünür." },
    experiments: { title: "Deneyler", text: "Demo ortamında bilerek bir arıza başlatıp ne kadar sürede fark edildiğini görebilirsiniz. Süre dolunca servis eski haline döner." },
    done: { title: "Hazırsınız", text: "Turu istediğiniz zaman hesap menüsünden ya da Başlarken sayfasından yeniden başlatabilirsiniz." },
  },
  en: {
    status: { title: "Current state", text: "This line names the running incident or sums up the project in one sentence. When an incident is running, clicking the line opens it." },
    figures: { title: "Four key numbers", text: "Open incidents, services slower than normal, the slowest service and failed requests. The line under each number names the service." },
    lines: { title: "How services are doing", text: "Each line is a service. Bold lines are services that are off their normal. The switch at the top right moves between response time, errors and traffic." },
    map: { title: "Deviation map", text: "Each row is a service and each square a short stretch of time. Darker squares are minutes when the service was off its normal." },
    charts: { title: "Service charts", text: "The selected service's response time, errors and traffic. The shaded band is that service's normal range. Hovering over one chart shows that minute's values on all three." },
    checks: { title: "Checks", text: "Response time, error rate and traffic are compared with their normal range. A row marked different says in which minutes the value was different." },
    releases: { title: "Releases", text: "Reported releases are listed here and show as thin lines on the charts. If a problem started right after a release, this is where it shows." },
    deps: { title: "Connections", text: "The services that call this one and the services it calls. Useful for following where a problem comes from." },
    list: { title: "Incidents", text: "Related deviations are grouped into one incident. Pick an incident from the list to open its details beside it." },
    steps: { title: "Three parts of an incident", text: "Deviation shows what changed, Incident which services were affected and First step where to look first. The Sentinel suggestion only points the way, the decision is yours." },
    notifications: { title: "Notifications", text: "New incidents and status changes are collected here. The number of unread notifications shows in the menu." },
    experiments: { title: "Experiments", text: "Start a fault on purpose in the demo environment and see how quickly it is noticed. The service goes back to normal when time is up." },
    done: { title: "You're all set", text: "You can restart the tour at any time from the account menu or the Get started page." },
  },
});

/**
 * The tour in the current language. Both languages have the same steps in the same order.
 * Experiments exist only in the demo project, so other projects skip that step.
 */
export const tourSteps = (withExperiments = true): TourStep[] =>
  LAYOUT.filter((step) => withExperiments || step.page !== "experiments").map((step) => ({ ...step, ...words()[step.id] }));

/** Page steps, without the closing card: the "3 / 12" count. */
export const TOUR_STEP_COUNT = LAYOUT.length - 1;

/** Moves forward; past the last step the tour is finished (null). */
export function nextStep(index: number, total = LAYOUT.length): number | null {
  return index + 1 >= total ? null : index + 1;
}

export function previousStep(index: number): number {
  return Math.max(0, index - 1);
}

interface FlagStorage { getItem(key: string): string | null; setItem(key: string, value: string): void }

/** This browser already finished or closed the tour. A storage error counts as seen, so it can never loop. */
export function seenHere(storage: FlagStorage | null | undefined): boolean {
  try {
    return !storage || storage.getItem(TOUR_STORAGE_KEY) === "1";
  } catch {
    return true;
  }
}

export function markSeen(storage: FlagStorage | null | undefined): void {
  try {
    storage?.setItem(TOUR_STORAGE_KEY, "1");
  } catch {
    // Private mode or a full store: the profile still records it.
  }
}

export interface StartContext {
  /** Profile loaded and `tour_seen_at` set, or this browser's flag. */
  seen: boolean;
  isDemo: boolean;
  hasServices: boolean;
  /** The setup page connected the first service in this session. */
  justConnected: boolean;
  /** The page the person is on; the tour only starts by itself from the overview or Başlarken. */
  page: string | null | undefined;
}

/**
 * When the tour starts by itself: never twice, never on an empty project, and only right
 * after the first connection or on a first visit to the demo project.
 */
export function shouldAutoStart(context: StartContext): boolean {
  if (context.seen) return false;
  if (context.page !== "overview" && context.page !== "home") return false;
  if (context.isDemo) return true;
  return context.hasServices && context.justConnected;
}
