import { defineCopy } from "../i18n";
import type { OverviewService } from "../telemetry/types";
import { formatMinutes, incidentClock } from "./duration";
import type { IncidentSummary } from "./types";

/**
 * The one sentence at the top of Genel durum (spec dashboard-at-a-glance, item 15). It answers
 * "is anything wrong right now?" from data the page already has. The first matching state wins:
 * an ongoing incident, a service back to normal with its incident still open, a slow service
 * without an incident yet, a running experiment, chart data that could not be refreshed,
 * otherwise all normal.
 */

export type GlanceTone = "amber" | "blue" | "red" | "green";
export interface StatusLine { tone: GlanceTone; text: string; to: string | null }

export interface StatusLineInput {
  /** Overview request state; anything other than ready or partial shows no line. */
  overviewStatus: string;
  services: OverviewService[];
  openIncidents: number | null;
  lead: IncidentSummary | null;
  faults: Array<{ service: string }>;
  seriesError: boolean;
  now: number;
}

const copy = defineCopy({
  tr: {
    one: (service: string, duration: string) => `${service} servisinde bir olay sürüyor, ${duration} oldu.`,
    many: (count: number, service: string, duration: string) => `${count} olay sürüyor. Öne çıkanı ${service} servisinde, ${duration} oldu.`,
    recovering: (names: string) => `${names} normale döndü, olayı hâlâ açık.`,
    slow: (names: string) => `${names} her zamankinden farklı çalışıyor. Henüz olay açılmadı.`,
    fault: (names: string) => `${names} üzerinde bir deney sürüyor.`,
    stale: "Grafik verisi yenilenemedi. Sayılar biraz eski olabilir.",
    normal: (count: number) => `Her şey normal. ${count} servis her zamanki gibi çalışıyor.`,
  },
  en: {
    one: (service: string, duration: string) => `An incident is ongoing on ${service}, for ${duration} so far.`,
    many: (count: number, service: string, duration: string) => `${count} incidents are ongoing. The most pressing is on ${service}, for ${duration} so far.`,
    recovering: (names: string) => `${names} is back to normal, but its incident is still open.`,
    slow: (names: string) => `${names} is behaving differently from usual. No incident has opened yet.`,
    fault: (names: string) => `An experiment is running on ${names}.`,
    stale: "Couldn't refresh the chart data. The numbers may be a little old.",
    normal: (count: number) => `Everything is normal. ${count} services are running as usual.`,
  },
});

const names = (list: string[]) => [...new Set(list)].join(", ");

export function statusLine(input: StatusLineInput): StatusLine | null {
  if ((input.overviewStatus !== "ready" && input.overviewStatus !== "partial") || !input.services.length) return null;
  const lead = input.lead && input.lead.status !== "resolved" ? input.lead : null;
  if (lead) {
    const duration = formatMinutes(incidentClock(lead, input.now).minutes);
    const count = Math.max(1, input.openIncidents ?? 1);
    const text = count > 1 ? copy().many(count, lead.root_service, duration) : copy().one(lead.root_service, duration);
    return { tone: lead.severity === "critical" ? "red" : "amber", text, to: `/olaylar/${lead.id}` };
  }
  const recovering = input.services.filter((item) => item.status === "recovering").map((item) => item.service);
  if (recovering.length) return { tone: "blue", text: copy().recovering(names(recovering)), to: "/olaylar" };
  const slow = input.services.filter((item) => item.status === "degraded").map((item) => item.service);
  if (slow.length) return { tone: "amber", text: copy().slow(names(slow)), to: slow.length === 1 ? `/servisler/${encodeURIComponent(slow[0])}` : "/servisler" };
  if (input.faults.length) return { tone: "amber", text: copy().fault(names(input.faults.map((item) => item.service))), to: "/deneyler" };
  if (input.seriesError) return { tone: "amber", text: copy().stale, to: null };
  return { tone: "green", text: copy().normal(input.services.length), to: null };
}
